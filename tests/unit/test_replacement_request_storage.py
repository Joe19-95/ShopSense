import sqlite3
from contextlib import closing

import pytest

from capstone.tools.review_cases import (
    ReplacementRequestAlreadyOpenError,
    save_replacement_request,
)


def test_replacement_retry_reuses_requested_case(tmp_path):
    db_path = tmp_path / "review_cases.db"
    request = {
        "request_id": "REQ-1",
        "customer_ref": "CUST-OWNER",
        "order_ref": "ORD-123",
    }

    first_case_id = save_replacement_request(db_path, **request)
    retry_case_id = save_replacement_request(db_path, **request)

    assert retry_case_id == first_case_id

    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT case_id, order_ref, status FROM replacement_requests"
        ).fetchall()

    assert rows == [(first_case_id, "ORD-123", "requested")]


@pytest.mark.parametrize(
    ("request_id", "order_ref", "expected_error"),
    [
        ("REQ-2", "ORD-123", ReplacementRequestAlreadyOpenError),
        ("REQ-1", "ORD-456", ValueError),
    ],
    ids=["different-request-same-order", "same-request-different-order"],
)
def test_replacement_storage_rejects_conflicting_requests(
    tmp_path, request_id, order_ref, expected_error
):
    db_path = tmp_path / "review_cases.db"
    save_replacement_request(
        db_path,
        request_id="REQ-1",
        customer_ref="CUST-OWNER",
        order_ref="ORD-123",
    )

    with pytest.raises(expected_error):
        save_replacement_request(
            db_path,
            request_id=request_id,
            customer_ref="CUST-OWNER",
            order_ref=order_ref,
        )