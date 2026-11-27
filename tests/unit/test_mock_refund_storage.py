import sqlite3
from contextlib import closing

import pytest

from capstone.tools.review_cases import (
    MockRefundAlreadyRecordedError,
    save_mock_refund,
)


def test_mock_refund_retry_returns_original_id_and_amount(tmp_path):
    db_path = tmp_path / "review_cases.db"
    request = {
        "request_id": "REQ-1",
        "customer_ref": "CUST-OWNER",
        "order_ref": "ORD-123",
    }

    refund_id, amount = save_mock_refund(db_path, **request, amount_inr="799.00")
    retry = save_mock_refund(db_path, **request, amount_inr="500.00")

    assert amount == "799.00"
    assert retry == (refund_id, "799.00")

    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT refund_id, order_ref, amount_inr, status FROM mock_refunds"
        ).fetchall()

    assert rows == [(refund_id, "ORD-123", "799.00", "processed")]


@pytest.mark.parametrize(
    ("request_id", "order_ref", "expected_error"),
    [
        ("REQ-2", "ORD-123", MockRefundAlreadyRecordedError),
        ("REQ-1", "ORD-456", ValueError),
    ],
    ids=["different-request-same-order", "same-request-different-order"],
)
def test_mock_refund_rejects_conflicting_requests(
    tmp_path, request_id, order_ref, expected_error
):
    db_path = tmp_path / "review_cases.db"
    save_mock_refund(
        db_path,
        request_id="REQ-1",
        customer_ref="CUST-OWNER",
        order_ref="ORD-123",
        amount_inr="799.00",
    )

    with pytest.raises(expected_error):
        save_mock_refund(
            db_path,
            request_id=request_id,
            customer_ref="CUST-OWNER",
            order_ref=order_ref,
            amount_inr="799.00",
        )