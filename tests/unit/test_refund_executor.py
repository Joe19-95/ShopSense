from capstone.tools.executor import RefundRequestContext, execute_tool
from datetime import date
import pytest
def test_refund_tool_requires_application_context():
    result = execute_tool(
        name="request_damaged_refund",
        arguments_json='{"order_ref": "ORD-123"}',
    )
    print(result)
    assert result["ok"] is False
    assert result["error"]["code"] == "refund_context_required"


@pytest.mark.parametrize("session_id", [None, "chat-a"])
def test_refund_tool_passes_matching_application_context(
    monkeypatch, tmp_path, session_id
):
    context = RefundRequestContext(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-7",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
        request_id="REQ-1",
        db_path=tmp_path / "review_cases.db",
        session_id=session_id,
    )

    def fake_request_damaged_refund(**kwargs):
        assert kwargs == {
            "order_ref": "ORD-123",
            "authenticated_customer_ref": "CUST-7",
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
            "request_id": "REQ-1",
            "db_path": context.db_path,
            "session_id": session_id,
        }
        return {"status": "needs_review", "case_id": 7}

    monkeypatch.setattr(
        "capstone.tools.executor.request_damaged_refund",
        fake_request_damaged_refund,
    )

    result = execute_tool(
        name="request_damaged_refund",
        arguments_json='{"order_ref": "ORD-123"}',
        refund_context=context,
    )

    assert result == {
        "ok": True,
        "data": {"status": "needs_review", "case_id": 7},
    }