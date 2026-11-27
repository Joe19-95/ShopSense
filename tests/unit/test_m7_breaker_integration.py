import asyncio

from capstone.mcp import client
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitState,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_m7_repeated_failed_requests_open_breaker(
    monkeypatch,
):
    calls = []
    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=2,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    async def fake_sleep(seconds):
        return None

    async def always_timeout(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        calls.append(name)

        raise TimeoutError(
            "simulated order-system timeout"
        )

    monkeypatch.setattr(
        retries.asyncio,
        "sleep",
        fake_sleep,
    )

    monkeypatch.setattr(
        client,
        "_call_tool",
        always_timeout,
    )

    monkeypatch.setattr(
        client,
        "_ORDER_BREAKER",
        breaker,
    )

    # Request 1:
    # three retries are exhausted.
    first = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert first["used_fallback"] is True
    assert len(calls) == 3

    assert breaker.state == CircuitState.CLOSED

    # Request 2:
    # another exhausted request reaches the threshold.
    second = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert second["used_fallback"] is True
    assert len(calls) == 6

    assert breaker.state == CircuitState.OPEN

    # Request 3:
    # breaker is OPEN.
    # The real dependency must NOT be called.
    third = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert third["used_fallback"] is True

    # Still six calls:
    # no new MCP attempts happened.
    assert len(calls) == 6


def test_m7_half_open_success_closes_real_order_breaker(
    monkeypatch,
):
    calls = []
    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    async def fake_sleep(seconds):
        return None

    async def always_timeout(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        calls.append("failure")

        raise TimeoutError("temporary failure")

    monkeypatch.setattr(
        retries.asyncio,
        "sleep",
        fake_sleep,
    )

    monkeypatch.setattr(
        client,
        "_call_tool",
        always_timeout,
    )

    monkeypatch.setattr(
        client,
        "_ORDER_BREAKER",
        breaker,
    )

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert result["used_fallback"] is True
    assert breaker.state == CircuitState.OPEN

    # Recovery period passes.
    clock.advance(10)

    async def recovered_order_system(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        calls.append("success")

        return {
            "status": "found",
            "order_ref": "ORDER-A",
        }

    monkeypatch.setattr(
        client,
        "_call_tool",
        recovered_order_system,
    )

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert result["status"] == "found"

    assert breaker.state == CircuitState.CLOSED
