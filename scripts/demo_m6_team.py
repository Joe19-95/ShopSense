import asyncio
import json
import shutil
import sqlite3

from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest.mock import patch

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from qdrant_client import QdrantClient

from capstone.settings import PROJECT_ROOT, Settings
from capstone.mcp import client
from capstone.mcp.resources import GROCERY_POLICY_URI
from capstone.tools import repository
from capstone.memory.long_term import save_resolution_preference
from capstone.rag.answer import answer_policy_question
from capstone.rag.index import POLICY_COLLECTION
from capstone.workflows.graph import (
    ReviewerContext,
    build_refund_graph,
)


ORDER = "M8-SYNTHETIC-ORDER"
CUSTOMER = "CUSTOMER-A"


def prepare_business_data(root):
    shutil.copytree(
        PROJECT_ROOT / "src",
        root / "src",
        ignore=shutil.ignore_patterns("__pycache__"),
    )

    tables = root / "data/shopsense/mock_api"
    tables.mkdir(parents=True)

    data = {
        "orders": [{
            "order_ref": ORDER,
            "customer_ref": CUSTOMER,
            "sku": "SKU-A",
            "order_value_inr": "2001.00",
        }],
        "refunds": [],
        "products": [{
            "sku": "SKU-A",
            "category": "Groceries",
        }],
        "category_policies": [{
            "category": "Groceries",
            "defect_claim_days": 2,
        }],
        "refund_rules": [{
            "reason_code": "damaged",
            "refund_pct": 100,
        }],
        "refund_authority": [
            {
                "approver": "auto",
                "is_human": False,
                "max_refund_inr": 2000,
            },
            {
                "approver": "team_lead",
                "is_human": True,
                "max_refund_inr": 5000,
            },
        ],
        "shipments": [{
            "order_ref": ORDER,
            "tracking_id": "TRACK-M6",
            "last_scan": "delivered",
        }],
    }

    for name, rows in data.items():
        (tables / f"{name}.json").write_text(
            json.dumps(rows),
            encoding="utf-8",
        )

    relative = Path(
        "data/shopsense/corpus/markdown/category-groceries.md"
    )

    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PROJECT_ROOT / relative, target)


async def run_refund(root, decision, settings, index):
    root.mkdir()

    refunds = root / "refunds.sqlite"
    memory = root / "memory.sqlite"
    checkpoint = root / "checkpoints.sqlite"

    save_resolution_preference(
        memory,
        authenticated_customer_ref=CUSTOMER,
        preference="replacement",
    )

    questions = []

    def answer_policy(question):
        questions.append(question)

        # Open Qdrant inside the worker thread that uses it.
        with closing(QdrantClient(path=str(index))) as qdrant:
            return answer_policy_question(
                question,
                client=qdrant,
                settings=settings,
            )

    options = {
        "intake_settings": settings,
        "refund_db_path": refunds,
        "customer_memory_db_path": memory,
        "policy_answerer": answer_policy,
        "use_mcp_orders": True,
        "use_mcp_refunds": True,
        "use_mcp_policy": True,
        "use_mcp_prompts": True,
    }

    config = {
        "configurable": {
            "thread_id": f"m6-{decision}"
        }
    }

    print("Scenario:", decision)

    async with AsyncSqliteSaver.from_conn_string(
        str(checkpoint)
    ) as saver:
        graph = build_refund_graph(saver, **options)

        paused = await graph.ainvoke(
            {
                "message": (
                    "I am absolutely furious! I demand a refund "
                    f"for the damaged groceries in order {ORDER}."
                ),
                "order_ref": ORDER,
                "authenticated_customer_ref": CUSTOMER,
                "request_id": f"REQ-M6-{decision}",
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config=config,
        )

        if not paused.get("__interrupt__"):
            raise RuntimeError(
                json.dumps(paused, indent=2, default=str)
            )

        pending, = paused["__interrupt__"]
        approval = pending.value

        assert paused["triage_status"] == "ready"
        assert paused["order_lookup_status"] == "found"
        assert paused["policy_review_route"] == "human_review"
        assert approval["amount_inr"] == "2001.00"
        assert "above_auto_limit" in approval["review_reasons"]
        assert approval["customer_resolution_preference"] == "replacement"
        assert approval["policy_citations"]
        assert approval["mcp_policy"]["uri"] == GROCERY_POLICY_URI
        assert "5.2 If an item delivered is damaged" in approval["mcp_policy"]["text"]
        assert not refunds.exists()
        assert 1 <= len(questions) <= 2

        print("MCP order lookup:", paused["order_lookup_status"])
        print("MCP prompt questions:", questions)
        print("Policy citations:", approval["policy_citations"])
        print("Policy resource:", approval["mcp_policy"]["uri"])
        print("Customer preference:", approval["customer_resolution_preference"])
        print("Review reasons:", approval["review_reasons"])
        print("PASS: Paused safely before refund execution")

    assert checkpoint.is_file()

    previous_questions = list(questions)

    async with AsyncSqliteSaver.from_conn_string(
        str(checkpoint)
    ) as saver:
        graph = build_refund_graph(saver, **options)

        result = await graph.ainvoke(
            Command(resume=decision),
            config=config,
            context=ReviewerContext(approver_role="team_lead"),
        )

        assert not result.get("__interrupt__")
        assert result["approval_decision"] == decision
        assert questions == previous_questions

        if decision == "approve":
            assert result["refund_result"]["status"] == "mock_refund_processed"

            with closing(sqlite3.connect(refunds)) as connection:
                rows = connection.execute(
                    "SELECT order_ref, amount_inr, status FROM mock_refunds"
                ).fetchall()

            assert rows == [(ORDER, "2001.00", "processed")]

            print("PASS: Exactly one refund recorded through MCP")

        else:
            assert "refund_result" not in result
            assert not refunds.exists()

            print("PASS: Rejected without recording a refund")


async def main():
    settings = Settings()

    index = Path(gettempdir()) / "shopsense-m4-qdrant-demo"

    if not index.exists():
        raise SystemExit("Run python scripts/build_index.py first.")

    with closing(QdrantClient(path=str(index))) as qdrant:
        assert qdrant.collection_exists(POLICY_COLLECTION)

    with TemporaryDirectory(prefix="shopsense-m6-") as directory:
        root = Path(directory)
        prepare_business_data(root)

        # Redirect the mock business system to isolated demo data.
        # MCP calls themselves are not mocked.
        with patch.object(client, "PROJECT_ROOT", root):
            with patch.object(repository, "PROJECT_ROOT", root):

                for decision in ("approve", "reject"):
                    await run_refund(
                        root / decision,
                        decision,
                        settings,
                        index,
                    )

                shipment = await client.get_shipments_over_mcp(
                    ORDER,
                    authenticated_customer_ref=CUSTOMER,
                )

                assert shipment == {
                    "status": "ok",
                    "shipments": [{
                        "tracking_id": "TRACK-M6",
                        "last_scan": "delivered",
                    }],
                }

                print("PASS: Shipment lookup through MCP")
                print(shipment)

    print("M6 integrated live demo: 3/3 passed")


if __name__ == "__main__":
    asyncio.run(main())
