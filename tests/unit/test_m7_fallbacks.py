import asyncio
from datetime import date

from capstone.mcp import client
from capstone.reliability import retries
from capstone.workflows.graph import build_refund_graph


def test_m7_order_lookup_uses_fallback_after_retries(
    monkeypatch,
):
    attempts = []

    async def fake_sleep(seconds):
        return None

    async def always_timeout(
        name,
        arguments,
        authenticated_customer_ref,
        **kwargs,
    ):
        attempts.append(name)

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

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-A",
            "CUSTOMER-A",
        )
    )

    assert len(attempts) == 3

    assert result == {
        "status": "service_unavailable",
        "used_fallback": True,
        "fallback_reason": "order_system_unavailable",
    }


def test_m7_order_fallback_routes_to_manual_review(
    monkeypatch,
    tmp_path,
):
    async def unavailable_order_system(
        order_ref,
        authenticated_customer_ref,
    ):
        return {
            "status": "service_unavailable",
            "used_fallback": True,
            "fallback_reason": "order_system_unavailable",
        }

    monkeypatch.setattr(
        client,
        "get_order_over_mcp",
        unavailable_order_system,
    )

    workflow = build_refund_graph(
        refund_db_path=tmp_path / "refunds.sqlite3",
        use_mcp_orders=True,
    )

    result = asyncio.run(
        workflow.ainvoke(
            {
                "review_reasons": [],
                "request_id": "REQ-FALLBACK",
                "order_ref": "ORDER-A",
                "authenticated_customer_ref": "CUSTOMER-A",
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config={
                "configurable": {
                    "thread_id": "THREAD-FALLBACK",
                }
            },
        )
    )

    assert result["order_lookup_status"] == "service_unavailable"
    assert result["used_fallback"] is True
    assert result["next_step"] == "manual_review"

    assert (
        "order_system_unavailable"
        in result["review_reasons"]
    )

    assert "assessment" not in result
    assert "refund_result" not in result
