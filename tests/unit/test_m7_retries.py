import asyncio

from capstone.mcp import client
from capstone.reliability import retries


def test_m7_transient_order_failure_retries_then_succeeds(
    monkeypatch,
):
    attempts = []

    async def fake_sleep(seconds):
        return None

    async def fake_call_tool(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        attempts.append(name)

        if len(attempts) < 3:
            raise TimeoutError(
                "temporary order-system timeout"
            )

        return {
            "status": "found",
            "order_ref": "ORDER-A",
        }

    monkeypatch.setattr(
        retries.asyncio,
        "sleep",
        fake_sleep,
    )

    monkeypatch.setattr(
        client,
        "_call_tool",
        fake_call_tool,
    )

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert result["status"] == "found"
    assert len(attempts) == 3


def test_m7_order_not_found_is_not_retried(
    monkeypatch,
):
    attempts = []

    async def fake_call_tool(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        attempts.append(name)

        return {
            "status": "not_found",
            "order_ref": "ORDER-X",
        }

    monkeypatch.setattr(
        client,
        "_call_tool",
        fake_call_tool,
    )

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-X",
            "CUSTOMER-A",
        )
    )

    assert result["status"] == "not_found"

    # Business result: only one call.
    assert len(attempts) == 1
