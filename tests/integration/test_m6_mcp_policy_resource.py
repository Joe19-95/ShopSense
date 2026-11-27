import asyncio
from datetime import date

from capstone.mcp.resources import GROCERY_POLICY_URI
from capstone.workflows import graph as refund_graph


def test_m6_approval_receives_grocery_policy_over_mcp(monkeypatch, tmp_path):
    monkeypatch.setattr(
        refund_graph,
        "assess_damaged_refund",
        lambda **_: {
            "order_ref": "ORDER-A",
            "status": "requires_approval",
            "provisional_amount_inr": "2001.00",
        },
    )
    db_path = tmp_path / "refunds.sqlite"
    workflow = refund_graph.build_refund_graph(
        refund_db_path=db_path, use_mcp_policy=True
    )
    result = asyncio.run(
        workflow.ainvoke(
            {
                "request_id": "m6-policy",
                "order_ref": "ORDER-A",
                "authenticated_customer_ref": "CUSTOMER-A",
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config={"configurable": {"thread_id": "m6-policy"}},
        )
    )
    pending, = result["__interrupt__"]
    policy = pending.value["mcp_policy"]
    assert pending.value["amount_inr"] == "2001.00"
    assert policy["uri"] == GROCERY_POLICY_URI
    assert "4.1 Any claim" in policy["text"]
    assert "5.2 If an item delivered is damaged" in policy["text"]
    assert "## 6." not in policy["text"]
    assert not db_path.exists()
