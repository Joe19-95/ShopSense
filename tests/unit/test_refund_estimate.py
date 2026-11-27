from unittest.mock import Mock

from capstone.tools.actions import estimate_damaged_refund


def test_refund_estimate_uses_recorded_order_value_and_policy(monkeypatch):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
            "order_value_inr": "19.99",
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_refund_rule",
        lambda reason_code: {"refund_pct": "50"},
    )

    result = estimate_damaged_refund("ORD-123", "CUST-OWNER")

    assert result["status"] == "estimate_calculated"
    assert result["order_ref"] == "ORD-123"
    assert result["provisional_amount_inr"] == "10.00"
    assert result["currency"] == "INR"


def test_refund_estimate_blocks_customer_who_does_not_own_order(monkeypatch):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
            "order_value_inr": "19.99",
        },
    )
    get_refund_rule = Mock()
    monkeypatch.setattr(
        "capstone.tools.actions.get_refund_rule", get_refund_rule
    )

    result = estimate_damaged_refund("ORD-123", "CUST-OTHER")

    assert result["status"] == "not_authorized"
    assert "provisional_amount_inr" not in result
    get_refund_rule.assert_not_called()