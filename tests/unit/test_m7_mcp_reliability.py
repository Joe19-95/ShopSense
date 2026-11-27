import asyncio
from types import SimpleNamespace

import pytest

from capstone.mcp import client, reliability
from capstone.reliability import retries


@pytest.fixture(autouse=True)
def reset_breakers(monkeypatch):
    monkeypatch.setattr(reliability, "_BREAKERS", {})

    async def no_sleep(delay):
        pass

    monkeypatch.setattr(retries.asyncio, "sleep", no_sleep)


def test_shipment_lookup_recovers(monkeypatch):
    calls = []

    async def transport(*args, **kwargs):
        calls.append(1)

        if len(calls) < 3:
            raise TimeoutError("Temporary timeout")

        return {"status": "found"}

    monkeypatch.setattr(client, "_call_tool", transport)

    result = asyncio.run(
        client.get_shipments_over_mcp(
            "ORDER-A",
            authenticated_customer_ref="CUSTOMER-A",
        )
    )

    assert result["status"] == "found"
    assert len(calls) == 3


def test_refund_timeout_is_not_retried(monkeypatch):
    calls = []

    async def transport(*args, **kwargs):
        calls.append(1)
        raise TimeoutError("Refund outcome unknown")

    monkeypatch.setattr(client, "_call_tool", transport)

    request = SimpleNamespace(
        authenticated_customer_ref="CUSTOMER-A",
        model_dump_json=lambda: "{}",
    )

    with pytest.raises(
        reliability.MCPDependencyUnavailable
    ) as error:
        asyncio.run(client.execute_refund_over_mcp(request))

    assert error.value.used_fallback is True
    assert len(calls) == 1


@pytest.mark.parametrize(
    "operation", ["resource", "prompt"]
)
def test_policy_read_retries_are_bounded(monkeypatch, operation):
    calls = []

    def unavailable(*args, **kwargs):
        calls.append(1)
        raise TimeoutError("Temporary MCP failure")

    monkeypatch.setattr(client, "_open_session", unavailable)

    with pytest.raises(
        reliability.MCPDependencyUnavailable
    ):
        if operation == "resource":
            asyncio.run(
                client.read_grocery_policy_over_mcp(
                    authenticated_customer_ref="CUSTOMER-A",
                )
            )
        else:
            asyncio.run(
                client.get_policy_prompt_over_mcp(
                    authenticated_customer_ref="CUSTOMER-A",
                    stage="initial",
                )
            )

    assert len(calls) == 3


def test_non_transient_mcp_error_is_not_retried(monkeypatch):
    calls = []

    async def transport(*args, **kwargs):
        calls.append(1)
        raise ValueError("Invalid arguments")

    monkeypatch.setattr(client, "_call_tool", transport)

    with pytest.raises(ValueError):
        asyncio.run(
            client.get_shipments_over_mcp(
                "ORDER-A",
                authenticated_customer_ref="CUSTOMER-A",
            )
        )

    assert len(calls) == 1
