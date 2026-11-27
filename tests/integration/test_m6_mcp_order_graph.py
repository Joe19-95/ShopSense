import asyncio
from datetime import date
from uuid import uuid4

import pytest

from capstone.tools.repository import load_orders
from capstone.workflows import graph as refund_graph


@pytest.mark.parametrize("is_owner", [True, False])
def test_m6_graph_calls_mcp_before_refund_assessment(monkeypatch, tmp_path, is_owner):
    order = load_orders()[0]
    ref = order["order_ref"]
    customer = order["customer_ref"] if is_owner else f"SMOKE-OTHER-{uuid4()}"
    assessments = []

    def assess(**kwargs):
        assessments.append(kwargs["order_ref"])
        return {
            "status": "requires_approval",
            "order_ref": ref,
            "provisional_amount_inr": "2001.00",
        }

    monkeypatch.setattr(refund_graph, "assess_damaged_refund", assess)
    db_path = tmp_path / "refunds.sqlite"
    workflow = refund_graph.build_refund_graph(
        refund_db_path=db_path,
        use_mcp_orders=True,
    )
    result = asyncio.run(
        workflow.ainvoke(
            {
                "request_id": "m6-mcp-smoke",
                "order_ref": ref,
                "authenticated_customer_ref": customer,
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config={"configurable": {"thread_id": "m6-mcp-smoke"}},
        )
    )

    if is_owner:
        assert result["order_lookup_status"] == "found"
        assert assessments == [ref]
        pending, = result["__interrupt__"]
        assert pending.value["amount_inr"] == "2001.00"
    else:
        assert result["order_lookup_status"] == "order_not_found"
        assert not assessments
        assert not result.get("__interrupt__")

    assert not db_path.exists()
