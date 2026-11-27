import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
import pytest
from dataclasses import dataclass
from capstone.tools.actions import request_damaged_refund

@dataclass(frozen=True)
class RefundApproval:
    request_id: str
    order_ref: str
    amount_inr: Decimal
    approver_role: str
    
@pytest.fixture
def grocery_request(monkeypatch, tmp_path):
    records = {
        "get_order": {
            "order_ref": "ORD-123",
            "customer_ref": "CUST-OWNER",
            "sku": "SKU-1",
            "order_value_inr": "799.00",
        },
        "get_refunds": [],
        "get_product": {"category": "Groceries"},
        "get_category_policy": {"defect_claim_days": 2},
        "get_refund_rule": {"refund_pct": 100},
    }
    for lookup_name, record in records.items():
        monkeypatch.setattr(
            f"capstone.tools.actions.{lookup_name}",
            lambda _key, record=record: record,
        )

    monkeypatch.setattr(
        "capstone.tools.actions.get_auto_refund_authority",
        lambda: {"max_refund_inr": "1000.00"},
    )

    return {
        "order_ref": "ORD-123",
        "authenticated_customer_ref": "CUST-OWNER",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "db_path": tmp_path / "review_cases.db",
        "request_id": "REQ-1",
    }


def test_allowed_grocery_refund_saves_mock_refund_once(monkeypatch, grocery_request):
    monkeypatch.setattr(
        "capstone.tools.actions.get_customer_profile",
        lambda customer_ref: {"automated_refunds_allowed": True},
    )

    first = request_damaged_refund(**grocery_request)
    retry = request_damaged_refund(**grocery_request)

    assert first["status"] == "mock_refund_processed", first
    assert first["refund_id"].startswith("MOCK-RF-")
    assert first["amount_inr"] == "799.00"
    assert retry == first

    with closing(sqlite3.connect(grocery_request["db_path"])) as connection:
        rows = connection.execute(
            "SELECT order_ref, amount_inr, status FROM mock_refunds"
        ).fetchall()

    assert rows == [("ORD-123", "799.00", "processed")]


def test_disabled_automation_saves_review_case_only(monkeypatch, grocery_request):
    monkeypatch.setattr(
        "capstone.tools.actions.get_customer_profile",
        lambda customer_ref: {"automated_refunds_allowed": False},
    )

    result = request_damaged_refund(**grocery_request)

    assert result["status"] == "needs_review", result

    with closing(sqlite3.connect(grocery_request["db_path"])) as connection:
        cases = connection.execute(
            "SELECT case_id, order_ref FROM refund_review_cases"
        ).fetchall()
        mock_refund_table = connection.execute(
            "SELECT 1 FROM sqlite_schema WHERE name = 'mock_refunds'"
        ).fetchone()

    assert cases == [(result["case_id"], "ORD-123")]
    assert mock_refund_table is None

    
@pytest.mark.parametrize(
    ("role", "approved_amount", "expected_status"),
    [
        ("team_lead", "2001.00", "mock_refund_processed"),
        ("agent", "2001.00", "reviewer_not_authorized"),
        ("team_lead", "1900.00", "approval_mismatch"),
    ],
    ids=["valid-approval", "insufficient-authority", "amount-changed"],
)
def test_m5_approved_refund_write(
    monkeypatch, grocery_request, role, approved_amount, expected_status
):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda _: {
            "order_ref": "ORD-123",
            "customer_ref": "CUST-OWNER",
            "sku": "SKU-1",
            "order_value_inr": "2001.00",
        },
    )
    monkeypatch.setattr(
        "capstone.tools.lookups.load_refund_authorities",
        lambda: [
            {"approver": "agent", "max_refund_inr": 2000, "is_human": True},
            {"approver": "team_lead", "max_refund_inr": 10000, "is_human": True},
        ],
    )
    approval = RefundApproval(
        request_id=grocery_request["request_id"],
        order_ref=grocery_request["order_ref"],
        amount_inr=Decimal(approved_amount),
        approver_role=role,
    )

    result = request_damaged_refund(**grocery_request, approval=approval)

    assert result["status"] == expected_status
    db_path = grocery_request["db_path"]
    if expected_status == "mock_refund_processed":
        assert request_damaged_refund(**grocery_request, approval=approval) == result
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute(
                "SELECT order_ref, amount_inr, status FROM mock_refunds"
            ).fetchall()
        assert rows == [("ORD-123", "2001.00", "processed")]
    else:
        assert not db_path.exists()