import asyncio
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from capstone.mcp import client, reliability
from capstone.observability import degradation
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import CircuitBreaker


@pytest.mark.parametrize("operation", ["order", "shipment"])
@pytest.mark.parametrize(
    "scenario", ["recovery", "exhausted", "open"]
)
def test_mcp_degradation_metadata(
    monkeypatch, operation, scenario
):
    updates = []
    calls = []

    @contextmanager
    def fake_span(**kwargs):
        yield SimpleNamespace(
            update=lambda **data: updates.append(data)
        )

    monkeypatch.setattr(
        degradation,
        "get_client",
        lambda: SimpleNamespace(
            start_as_current_observation=fake_span
        ),
    )

    async def no_sleep(delay):
        pass

    monkeypatch.setattr(retries.asyncio, "sleep", no_sleep)

    breaker = CircuitBreaker(failure_threshold=1)

    if scenario == "open":
        breaker.record_failure()

    monkeypatch.setattr(client, "_ORDER_BREAKER", breaker)

    monkeypatch.setattr(
        reliability,
        "_BREAKERS",
        {"get_shipments_over_mcp": breaker},
    )

    async def transport(*args, **kwargs):
        calls.append(1)

        if scenario == "recovery" and len(calls) == 3:
            return {"status": "found"}

        raise TimeoutError("PRIVATE_TRANSPORT_DETAILS")

    monkeypatch.setattr(client, "_call_tool", transport)

    async def invoke():
        if operation == "order":
            return await client.get_order_over_mcp(
                "ORDER-A", "CUSTOMER-A"
            )

        return await client.get_shipments_over_mcp(
            "ORDER-A",
            authenticated_customer_ref="CUSTOMER-A",
        )

    if scenario == "recovery":
        assert asyncio.run(invoke())["status"] == "found"

    elif operation == "order":
        assert asyncio.run(invoke())["used_fallback"] is True

    else:
        with pytest.raises(
            reliability.MCPDependencyUnavailable
        ):
            asyncio.run(invoke())

    metadata = updates[-1]["metadata"]

    assert metadata["attempts"] == (
        0 if scenario == "open" else 3
    )

    assert metadata["retry_count"] == (
        0 if scenario == "open" else 2
    )

    assert metadata["breaker_state"] == (
        "closed" if scenario == "recovery" else "open"
    )

    assert metadata["used_fallback"] == (
        operation == "order" and scenario != "recovery"
    )

    assert metadata.get("fallback_required", False) == (
        operation == "shipment" and scenario != "recovery"
    )

    assert "PRIVATE_TRANSPORT_DETAILS" not in str(updates)
