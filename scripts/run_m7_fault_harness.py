import asyncio
import json
import random
from collections import deque
from pathlib import Path

from capstone.mcp import client
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import CircuitBreaker


SEED = 42
RUN_COUNT = 30
OUTPUT_PATH = Path(
    "data/shopsense/eval/m7_fault_results.json"
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def build_seeded_workload():
    rng = random.Random(SEED)

    workload = {}

    for index in range(RUN_COUNT):
        roll = rng.random()

        if roll < 0.20:
            attempts = [False, False, False]

        elif roll < 0.45:
            attempts = [False, True, True]

        else:
            attempts = [True, True, True]

        workload[f"ORDER-{index:03d}"] = attempts

    # Guarantee one reproducible outage burst so the
    # circuit breaker is exercised.
    burst_start = rng.randrange(5, RUN_COUNT - 5)

    for index in range(
        burst_start,
        burst_start + 3,
    ):
        workload[f"ORDER-{index:03d}"] = [
            False,
            False,
            False,
        ]

    return workload, burst_start


async def run_baseline(workload):
    outcomes = []

    for order_ref, attempts in workload.items():
        first_attempt_succeeds = attempts[0]

        if first_attempt_succeeds:
            outcomes.append("dependency_success")
        else:
            outcomes.append("unhandled_failure")

    return outcomes


async def run_hardened(workload):
    queues = {
        order_ref: deque(attempts)
        for order_ref, attempts in workload.items()
    }

    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout_seconds=5.0,
        clock=clock,
    )

    client._ORDER_BREAKER = breaker

    async def no_sleep(seconds):
        return None

    retries.asyncio.sleep = no_sleep

    dependency_calls = 0
    outcomes = []

    async def seeded_order_system(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        nonlocal dependency_calls

        dependency_calls += 1

        order_ref = arguments["order_ref"]

        attempts = queues[order_ref]

        succeeds = (
            attempts.popleft()
            if attempts
            else True
        )

        if not succeeds:
            raise TimeoutError(
                "seeded order-system timeout"
            )

        return {
            "status": "found",
            "order_ref": order_ref,
        }

    client._call_tool = seeded_order_system

    for order_ref in workload:
        result = await client.get_order_over_mcp(
            order_ref,
            "CUSTOMER-M7-EVAL",
        )

        if result.get("status") == "found":
            outcomes.append("dependency_success")

        elif result.get("used_fallback") is True:
            outcomes.append("fallback")

        else:
            outcomes.append("unexpected")

        # Simulate time moving between customer requests.
        clock.advance(3.0)

    return outcomes, dependency_calls


def summarize(outcomes):
    total = len(outcomes)

    counts = {
        outcome: outcomes.count(outcome)
        for outcome in sorted(set(outcomes))
    }

    return {
        "total_requests": total,
        "counts": counts,
        "dependency_success_rate": round(
            counts.get("dependency_success", 0)
            / total,
            4,
        ),
        "fallback_rate": round(
            counts.get("fallback", 0)
            / total,
            4,
        ),
        "unhandled_failure_rate": round(
            counts.get("unhandled_failure", 0)
            / total,
            4,
        ),
        "safe_handled_rate": round(
            (
                counts.get("dependency_success", 0)
                + counts.get("fallback", 0)
            )
            / total,
            4,
        ),
    }


async def main():
    workload, burst_start = build_seeded_workload()

    baseline = await run_baseline(workload)

    hardened, dependency_calls = await run_hardened(
        workload
    )

    report = {
        "seed": SEED,
        "run_count": RUN_COUNT,
        "forced_outage_burst_start": burst_start,
        "fallback_counted_as_dependency_success": False,
        "baseline": summarize(baseline),
        "hardened": summarize(hardened),
        "hardened_dependency_calls": dependency_calls,
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print()
    print("Saved:", OUTPUT_PATH)


if __name__ == "__main__":
    asyncio.run(main())
