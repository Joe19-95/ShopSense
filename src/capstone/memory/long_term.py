import sqlite3
from contextlib import closing
from pathlib import Path

def record_refund_review_opened(
    connection: sqlite3.Connection,
    *,
    case_id: int,
    customer_ref: str,
    order_ref: str,
    session_id: str,
) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS refund_review_events (
            case_id INTEGER PRIMARY KEY,
            customer_ref TEXT NOT NULL,
            order_ref TEXT NOT NULL,
            session_id TEXT NOT NULL,
            occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.execute(
        """
        INSERT INTO refund_review_events
            (case_id, customer_ref, order_ref, session_id)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (case_id) DO NOTHING
        """,
        (case_id, customer_ref, order_ref, session_id),
    )
    
def load_refund_review_event(
    db_path: Path,
    *,
    authenticated_customer_ref: str,
    case_id: int,
) -> dict | None:
    if not db_path.exists():
        return None

    db_uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(db_uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row

        table = connection.execute("""
            SELECT 1 FROM sqlite_schema
            WHERE type = 'table' AND name = 'refund_review_events'
        """).fetchone()
        if table is None:
            return None

        event = connection.execute(
            """
            SELECT case_id, order_ref, session_id, occurred_at
            FROM refund_review_events
            WHERE case_id = ? AND customer_ref = ?
            """,
            (case_id, authenticated_customer_ref),
        ).fetchone()

    return dict(event) if event is not None else None


def save_resolution_preference(
    db_path: Path,
    *,
    authenticated_customer_ref: str,
    preference: str,
) -> None:
    if preference not in {"refund", "replacement"}:
        raise ValueError("Preference must be refund or replacement.")

    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS customer_resolution_preferences (
                customer_ref TEXT PRIMARY KEY,
                preference TEXT NOT NULL
                    CHECK (preference IN ('refund', 'replacement'))
            )
        """)
        connection.execute(
            """
            INSERT INTO customer_resolution_preferences (customer_ref, preference)
            VALUES (?, ?)
            ON CONFLICT (customer_ref) DO UPDATE
            SET preference = excluded.preference
            """,
            (authenticated_customer_ref, preference),
        )


def load_resolution_preference(
    db_path: Path,
    *,
    authenticated_customer_ref: str,
) -> str | None:
    if not db_path.exists():
        return None

    db_uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(db_uri, uri=True)) as connection:
        table = connection.execute("""
            SELECT 1 FROM sqlite_schema
            WHERE type = 'table' AND name = 'customer_resolution_preferences'
        """).fetchone()
        if table is None:
            return None

        row = connection.execute(
            """
            SELECT preference FROM customer_resolution_preferences
            WHERE customer_ref = ?
            """,
            (authenticated_customer_ref,),
        ).fetchone()

    return row[0] if row is not None else None