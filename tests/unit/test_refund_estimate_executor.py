from unittest.mock import Mock

from capstone.tools.executor import execute_tool


def test_estimate_requires_sign_in(monkeypatch):
    estimate_action = Mock()
    monkeypatch.setattr(
        "capstone.tools.executor.estimate_damaged_refund", estimate_action
    )

    result = execute_tool("estimate_damaged_refund", '{"order_ref": "ORD-123"}')

    assert result["ok"] is False
    assert result["error"]["code"] == "authentication_required"
    estimate_action.assert_not_called()


def test_estimate_forwards_signed_in_customer(monkeypatch):
    estimate = {
        "status": "estimate_calculated",
        "order_ref": "ORD-123",
        "provisional_amount_inr": "10.00",
        "currency": "INR",
    }
    estimate_action = Mock(return_value=estimate)
    monkeypatch.setattr(
        "capstone.tools.executor.estimate_damaged_refund", estimate_action
    )

    result = execute_tool(
        "estimate_damaged_refund",
        '{"order_ref": "ORD-123"}',
        authenticated_customer_ref="CUST-OWNER",
    )

    estimate_action.assert_called_once_with(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
    )
    assert result == {"ok": True, "data": estimate}