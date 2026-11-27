import json
import sqlite3

from contextlib import closing
from datetime import date
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from qdrant_client import QdrantClient

from capstone.settings import Settings
from capstone.rag.answer import answer_policy_question
from capstone.rag.index import POLICY_COLLECTION
from capstone.memory.long_term import save_resolution_preference
from capstone.workflows.graph import (
    ReviewerContext,
    build_refund_graph,
)

from scripts.eval_m8_refund_authority import (
    isolated_business_data,
    ORDER_REF,
    CUSTOMER_REF,
    REQUEST_ID,
)


def run_scenario(root, decision, settings, policy_answerer):
    root.mkdir()

    checkpoint = root / "checkpoints.sqlite"
    refunds = root / "refunds.sqlite"
    memory = root / "memory.sqlite"

    save_resolution_preference(
        memory,
        authenticated_customer_ref=CUSTOMER_REF,
        preference="replacement",
    )

    config = {
        "configurable": {
            "thread_id": f"m5-demo-{decision}"
        }
    }

    options = {
        "refund_db_path": refunds,
        "customer_memory_db_path": memory,
        "intake_settings": settings,
        "policy_answerer": policy_answerer,
    }

    with isolated_business_data({"order_value": "2001.00"}):
        with SqliteSaver.from_conn_string(str(checkpoint)) as saver:
            workflow = build_refund_graph(saver, **options)

            paused = workflow.invoke(
                {
                    "message": (
                        "I am absolutely furious! I demand a refund "
                        f"for the damaged groceries in order {ORDER_REF}."
                    ),
                    "order_ref": ORDER_REF,
                    "authenticated_customer_ref": CUSTOMER_REF,
                    "request_id": REQUEST_ID,
                    "delivered_on": date(2026, 11, 8),
                    "reported_on": date(2026, 11, 9),
                    "photo_verified": True,
                },
                config=config,
            )

            if not paused.get("__interrupt__"):
                print("Unexpected workflow state:")
                print(json.dumps(paused, indent=2, default=str))
                raise RuntimeError("Workflow did not reach approval.")

            pending, = paused["__interrupt__"]

            print("Scenario:", decision)
            print("Approval prompt:")
            print(json.dumps(pending.value, indent=2))

            assert paused["triage_status"] == "ready"
            assert paused["sentiment"] == "angry"
            assert paused["next_step"] == "approval"
            assert pending.value["amount_inr"] == "2001.00"
            assert "above_auto_limit" in pending.value["review_reasons"]
            assert "angry_sentiment" in pending.value["review_reasons"]
            assert pending.value["customer_resolution_preference"] == "replacement"
            assert pending.value["policy_citations"]
            assert not refunds.exists()

            print("PASS: Paused with memory and policy evidence")

        assert checkpoint.is_file()

        with SqliteSaver.from_conn_string(str(checkpoint)) as saver:
            workflow = build_refund_graph(saver, **options)

            result = workflow.invoke(
                Command(resume=decision),
                config=config,
                context=ReviewerContext(approver_role="team_lead"),
            )

            assert result["approval_decision"] == decision
            assert not result.get("__interrupt__")

            if decision == "approve":
                assert result["refund_result"]["status"] == "mock_refund_processed"

                with closing(sqlite3.connect(refunds)) as connection:
                    rows = connection.execute(
                        "SELECT order_ref, amount_inr, status FROM mock_refunds"
                    ).fetchall()

                assert rows == [(ORDER_REF, "2001.00", "processed")]
                print("PASS: Exactly one mock refund recorded")

            else:
                assert not refunds.exists()
                assert "refund_result" not in result
                print("PASS: Rejected without executing refund")


def main():
    settings = Settings()
    index = Path(gettempdir()) / "shopsense-m4-qdrant-demo"

    if not index.exists():
        raise SystemExit("Run python scripts/build_index.py first.")

    with TemporaryDirectory(prefix="shopsense-m5-") as directory:
        with closing(QdrantClient(path=str(index))) as client:

            assert client.collection_exists(POLICY_COLLECTION)

            policy_answerer = partial(
                answer_policy_question,
                client=client,
                settings=settings,
            )

            for decision in ("approve", "reject"):
                run_scenario(
                    Path(directory) / decision,
                    decision,
                    settings,
                    policy_answerer,
                )

    print("M5 integrated live demo: 2/2 passed")


if __name__ == "__main__":
    main()
