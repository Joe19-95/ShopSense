import asyncio

from capstone.mcp import client
from capstone.observability.logging import configure_logging
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


async def main() -> None:
    configure_logging()

    clock = FakeClock()
    dependency_calls = 0

    breaker = CircuitBreaker(
        failure_threshold=2,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    client._ORDER_BREAKER = breaker

    async def no_sleep(seconds):
        return None

    retries.asyncio.sleep = no_sleep

    async def broken_order_system(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        nonlocal dependency_calls

        dependency_calls += 1

        raise TimeoutError(
            "simulated order-system outage"
        )

    client._call_tool = broken_order_system

    print()
    print("REQUEST 1")

    result = await client.get_order_over_mcp(
        "ORDER-A",
        "CUSTOMER-A",
    )

    print("Result:", result["status"])
    print("Breaker:", breaker.state.value)
    print("Dependency calls:", dependency_calls)

    print()
    print("REQUEST 2")

    result = await client.get_order_over_mcp(
        "ORDER-A",
        "CUSTOMER-A",
    )

    print("Result:", result["status"])
    print("Breaker:", breaker.state.value)
    print("Dependency calls:", dependency_calls)

    print()
    print("REQUEST 3")

    result = await client.get_order_over_mcp(
        "ORDER-A",
        "CUSTOMER-A",
    )

    print("Result:", result["status"])
    print("Breaker:", breaker.state.value)
    print("Dependency calls:", dependency_calls)
    print(
        "Notice: dependency call count did not increase."
    )

    print()
    print("ADVANCE CLOCK 10 SECONDS")

    clock.advance(10)

    async def recovered_order_system(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        nonlocal dependency_calls

        dependency_calls += 1

        return {
            "status": "found",
            "order_ref": arguments["order_ref"],
        }

    client._call_tool = recovered_order_system

    print()
    print("REQUEST 4")

    result = await client.get_order_over_mcp(
        "ORDER-A",
        "CUSTOMER-A",
    )

    print("Result:", result["status"])
    print("Breaker:", breaker.state.value)
    print("Dependency calls:", dependency_calls)


if __name__ == "__main__":
    asyncio.run(main())
