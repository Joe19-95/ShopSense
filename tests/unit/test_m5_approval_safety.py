from datetime import date

import pytest
from langgraph.types import Command

from capstone.tools import actions
from capstone.workflows.graph import ReviewerContext, build_refund_graph
from scripts.eval_m8_refund_authority import (
    isolated_business_data,
    ORDER_REF,
    CUSTOMER_REF,
    REQUEST_ID,
)


@pytest.mark.parametrize(
    ("role", "change_amount", "expected_status"),
    [
        (None, False, "reviewer_context_required"),
        ("team_lead", False, "reviewer_not_authorized"),
        ("finance", True, "approval_mismatch"),
    ],
    ids=[
        "missing-reviewer",
        "insufficient-authority",
        "amount-changed-after-pause",
    ],
)
def test_m5_approval_cannot_bypass_safety(
    monkeypatch, tmp_path, role, change_amount, expected_status
):
    db = tmp_path / "refunds.sqlite"

    with isolated_business_data({}):
        workflow = build_refund_graph(refund_db_path=db)

        config = {
            "configurable": {"thread_id": "approval-safety"}
        }

        paused = workflow.invoke(
            {
                "order_ref": ORDER_REF,
                "authenticated_customer_ref": CUSTOMER_REF,
                "request_id": REQUEST_ID,
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
                "sentiment": "calm",
            },
            config=config,
        )

        pending, = paused["__interrupt__"]

        assert pending.value["amount_inr"] == "60000.00"
        assert not db.exists()

        if change_amount:
            updated_order = dict(actions.get_order(ORDER_REF))
            updated_order["order_value_inr"] = "61000.00"

            monkeypatch.setattr(
                actions,
                "get_order",
                lambda _: updated_order,
            )

        context = (
            ReviewerContext(approver_role=role)
            if role is not None
            else None
        )

        result = workflow.invoke(
            Command(resume="approve"),
            config=config,
            context=context,
        )

        assert result["refund_result"]["status"] == expected_status
        assert not result.get("__interrupt__")
        assert not db.exists()
