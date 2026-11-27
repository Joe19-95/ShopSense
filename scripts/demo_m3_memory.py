import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from capstone.agents.action_agent import run_action_agent
from capstone.memory.session import SessionMemory
from capstone.memory.long_term import (
    load_refund_review_event,
    load_resolution_preference,
)
from capstone.tools.review_cases import save_refund_review_case
from capstone.settings import Settings

OWNER = "KW-C-00246"
OTHER = "KW-C-00247"


def verify_restart(db, case_id):
    event = load_refund_review_event(
        db, authenticated_customer_ref=OWNER, case_id=case_id
    )
    assert event is not None
    assert event["occurred_at"]
    assert event["session_id"] == "original-session"

    assert load_resolution_preference(
        db, authenticated_customer_ref=OWNER
    ) == "replacement"

    assert load_refund_review_event(
        db, authenticated_customer_ref=OTHER, case_id=case_id
    ) is None

    assert load_resolution_preference(
        db, authenticated_customer_ref=OTHER
    ) is None

    print("Process restart: PASS")
    print("Customer isolation: PASS")


def main():
    settings = Settings()

    with TemporaryDirectory() as temp:
        db = Path(temp) / "memory.db"

        case_id = save_refund_review_case(
            db,
            request_id="M3-DEMO",
            customer_ref=OWNER,
            order_ref="KW-O-000000",
            session_id="original-session",
        )

        event = load_refund_review_event(
            db, authenticated_customer_ref=OWNER, case_id=case_id
        )
        print("Stored event:", event)

        def ask(message):
            result = run_action_agent(
                message,
                settings=settings,
                session_memory=SessionMemory(),
                authenticated_customer_ref=OWNER,
                refund_review_db_path=db,
                customer_memory_db_path=db,
            )
            assert result["ok"], result
            print(result["answer"])

        ask(f"When was refund review case {case_id} opened?")
        ask("Remember that I prefer replacements over refunds for future issues.")

        assert load_resolution_preference(
            db, authenticated_customer_ref=OWNER
        ) == "replacement"

        ask("If both options are eligible, which should I consider first?")

        subprocess.run(
            [sys.executable, __file__, "--verify", str(db), str(case_id)],
            check=True,
        )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--verify":
        verify_restart(Path(sys.argv[2]), int(sys.argv[3]))
    else:
        main()
