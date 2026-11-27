import sqlite3
from contextlib import closing

from capstone.tools.review_cases import save_refund_review_case


def test_retry_reuses_refund_review_case(tmp_path):
    db_path = tmp_path / "review_cases.db"
    request = {
        "request_id": "REQ-1",
        "customer_ref": "CUSTOMER-A",
        "order_ref": "ORDER-42",
    }

    first_case_id = save_refund_review_case(db_path, **request)
    retry_case_id = save_refund_review_case(db_path, **request)

    assert retry_case_id == first_case_id

    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT case_id FROM refund_review_cases"
        ).fetchall()

    assert rows == [(first_case_id,)]