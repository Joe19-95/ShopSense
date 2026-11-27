from datetime import date, timedelta
from unittest.mock import patch
import pytest
from capstone.tools.actions import assess_damaged_refund, request_damaged_refund


def test_electronics_requires_review_before_calculation():
    delivered_on = date(2025, 9, 26)

    with (
        patch(
            "capstone.tools.actions.get_order",
            return_value={
                "order_ref": "ORDER-A",
                "customer_ref": "CUSTOMER-A",
                "sku": "SKU-A",
                "order_value_inr": 1500,
            },
        ),
        patch(
            "capstone.tools.actions.get_refunds",
            return_value=[],
        ),
        patch(
            "capstone.tools.actions.get_product",
            return_value={
                "sku": "SKU-A",
                "category": "Electronics",
            },
        ),
        patch(
            "capstone.tools.actions.get_category_policy",
            return_value={
                "category": "Electronics",
                "defect_claim_days": 15,
            },
        ),
        patch(
            "capstone.tools.actions.get_refund_rule",
            return_value={
                "reason_code": "damaged",
                "refund_pct": 100,
            },
        ),
        patch("capstone.tools.actions.calculate_refund_amount") as mock_calculate,
        patch("capstone.tools.actions.get_auto_refund_authority") as mock_authority,
    ):
        delivered_on = date(2025, 9, 26)
        result = assess_damaged_refund(
            order_ref="ORDER-A",
            authenticated_customer_ref="CUSTOMER-A",
            delivered_on=delivered_on,
            reported_on=delivered_on + timedelta(days=1),
            photo_verified=True,
        )

    assert result["status"] == "needs_review"
    assert result["category"] == "Electronics"
    mock_calculate.assert_not_called()
    mock_authority.assert_not_called()


@pytest.mark.parametrize(
    ("profile", "expected_status", "expected_message"),
    [
        ({"automated_refunds_allowed": True}, "within_auto_limit", None),
        (
            {"automated_refunds_allowed": False},
            "needs_review",
            "Automated refunds are disabled for this customer.",
        ),
        (
            None,
            "needs_review",
            "Automated refund permission could not be verified.",
        ),
    ],
    ids=["allowed", "disabled", "missing-profile"],
)
def test_grocery_refund_respects_automation_permission(
    monkeypatch, profile, expected_status, expected_message
):
    delivered_on = date(2025, 9, 26)

    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": "ORDER-A",
            "customer_ref": "CUSTOMER-A",
            "sku": "SKU-A",
            "order_value_inr": 1499,
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_refunds",
        lambda order_ref: [],
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_product",
        lambda sku: {"sku": "SKU-A", "category": "Groceries"},
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_category_policy",
        lambda category: {"category": "Groceries", "defect_claim_days": 2},
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_refund_rule",
        lambda reason_code: {
            "reason_code": "damaged",
            "refund_pct": 100,
            "restocking_fee_applies": False,
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_auto_refund_authority",
        lambda: {
            "approver": "auto",
            "max_refund_inr": 2000,
            "is_human": False,
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_customer_profile",
        lambda customer_ref: profile,
    )

    result = assess_damaged_refund(
        order_ref="ORDER-A",
        authenticated_customer_ref="CUSTOMER-A",
        delivered_on=delivered_on,
        reported_on=delivered_on + timedelta(days=1),
        photo_verified=True,
    )

    assert result["status"] == expected_status
    if expected_message is not None:
        assert result["message"] == expected_message
    assert result["provisional_amount_inr"] == "1499.00"
    assert result["order_ref"] == "ORDER-A"
    assert result["currency"] == "INR"


def test_electronics_review_request_reuses_case_id(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUSTOMER-A",
            "sku": "SKU-A",
        },
    )
    monkeypatch.setattr("capstone.tools.actions.get_refunds", lambda _: [])
    monkeypatch.setattr(
        "capstone.tools.actions.get_product",
        lambda _: {"category": "Electronics"},
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_category_policy",
        lambda _: {"defect_claim_days": 15},
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_refund_rule",
        lambda _: {"refund_pct": 100},
    )

    request = {
        "order_ref": "ORDER-A",
        "authenticated_customer_ref": "CUSTOMER-A",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "db_path": tmp_path / "review_cases.db",
        "request_id": "REQ-ELECTRONICS-1",
    }

    first = request_damaged_refund(**request)
    retry = request_damaged_refund(**request)

    assert first["status"] == "needs_review"
    assert isinstance(first["case_id"], int)
    assert retry == first