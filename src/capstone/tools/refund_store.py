import sqlite3
from pathlib import Path

from capstone.settings import PROJECT_ROOT


MOCK_REFUND_DB = (
    PROJECT_ROOT / "runtime" / "mock_api" / "refunds.sqlite3"
)


def initialize_refund_store() -> Path:
    MOCK_REFUND_DB.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(MOCK_REFUND_DB)

    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS mock_refunds (
                    idempotency_key TEXT PRIMARY KEY,
                    refund_id TEXT NOT NULL UNIQUE,
                    order_ref TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    result_json TEXT NOT NULL
                )
                """
            )
    finally:
        connection.close()

    return MOCK_REFUND_DB