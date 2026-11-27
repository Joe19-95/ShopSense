import sqlite3
from contextlib import closing
from pathlib import Path
from capstone.memory.long_term import record_refund_review_opened

def save_refund_review_case(
    db_path: Path,
    *,
    request_id: str,
    customer_ref: str,
    order_ref: str,
    session_id: str | None = None,
) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS refund_review_cases (
                    case_id INTEGER PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    customer_ref TEXT NOT NULL,
                    order_ref TEXT NOT NULL,
                    UNIQUE (customer_ref, request_id)
                )
            """)
            insert_result = connection.execute(
                """
                INSERT INTO refund_review_cases (request_id, customer_ref, order_ref)
                VALUES (?, ?, ?)
                ON CONFLICT (customer_ref, request_id) DO NOTHING
                """,
                (request_id, customer_ref, order_ref),
            )
            case = connection.execute(
                """
                SELECT case_id, order_ref
                FROM refund_review_cases
                WHERE customer_ref = ? AND request_id = ?
                """,
                (customer_ref, request_id),
            ).fetchone()

            if case is None:
                raise RuntimeError("Could not retrieve the refund review case.")

            case_id, saved_order_ref = case
            if saved_order_ref != order_ref:
                raise ValueError("This request ID is already used for a different order.")

            if insert_result.rowcount == 1 and session_id is not None:
                record_refund_review_opened(
                    connection,
                    case_id=case_id,
                    customer_ref=customer_ref,
                    order_ref=order_ref,
                    session_id=session_id,
                )

    return case_id

class ReplacementRequestAlreadyOpenError(RuntimeError):
    """A replacement request already exists for this order."""


def save_replacement_request(
    db_path: Path,
    *,
    request_id: str,
    customer_ref: str,
    order_ref: str,
) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS replacement_requests (
                    case_id INTEGER PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    customer_ref TEXT NOT NULL,
                    order_ref TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL DEFAULT 'requested',
                    UNIQUE (customer_ref, request_id)
                )
            """)
            connection.execute(
                """
                INSERT INTO replacement_requests (request_id, customer_ref, order_ref)
                VALUES (?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (request_id, customer_ref, order_ref),
            )
            case = connection.execute(
                """
                SELECT case_id, order_ref
                FROM replacement_requests
                WHERE customer_ref = ? AND request_id = ?
                """,
                (customer_ref, request_id),
            ).fetchone()

            if case is None:
                raise ReplacementRequestAlreadyOpenError(
                    "This order already has an open replacement request."
                )

            case_id, saved_order_ref = case
            if saved_order_ref != order_ref:
                raise ValueError("This request ID is already used for a different order.")

    return case_id

def load_saved_replacement_requests(db_path: Path, order_ref: str) -> list[dict]:
    if not db_path.exists():
        return []

    db_uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(db_uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row

        table = connection.execute(
            """
            SELECT 1 FROM sqlite_schema
            WHERE type = 'table' AND name = 'replacement_requests'
            """
        ).fetchone()
        if table is None:
            return []

        rows = connection.execute(
            """
            SELECT case_id, order_ref, status
            FROM replacement_requests
            WHERE order_ref = ?
            ORDER BY case_id
            """,
            (order_ref,),
        ).fetchall()

    return [dict(row) for row in rows]

class MockRefundAlreadyRecordedError(RuntimeError):
    """A mock refund already exists for this order."""


def save_mock_refund(
    db_path: Path,
    *,
    request_id: str,
    customer_ref: str,
    order_ref: str,
    amount_inr: str,
) -> tuple[int, str]:
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS mock_refunds (
                    refund_id INTEGER PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    customer_ref TEXT NOT NULL,
                    order_ref TEXT NOT NULL UNIQUE,
                    amount_inr TEXT NOT NULL,
                    reason_code TEXT NOT NULL DEFAULT 'damaged',
                    status TEXT NOT NULL DEFAULT 'processed',
                    UNIQUE (customer_ref, request_id)
                )
            """)
            connection.execute(
                """
                INSERT INTO mock_refunds
                    (request_id, customer_ref, order_ref, amount_inr)
                VALUES (?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (request_id, customer_ref, order_ref, amount_inr),
            )
            refund = connection.execute(
                """
                SELECT refund_id, order_ref, amount_inr
                FROM mock_refunds
                WHERE customer_ref = ? AND request_id = ?
                """,
                (customer_ref, request_id),
            ).fetchone()

            if refund is None:
                raise MockRefundAlreadyRecordedError(
                    "A mock refund already exists for this order."
                )

            refund_id, saved_order_ref, saved_amount_inr = refund
            if saved_order_ref != order_ref:
                raise ValueError("This request ID is already used for a different order.")

    return refund_id, saved_amount_inr