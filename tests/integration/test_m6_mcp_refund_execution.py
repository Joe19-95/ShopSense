from pathlib import Path
import sys
import subprocess
import os
import asyncio
import json
import shutil
import sqlite3
from contextlib import closing
from datetime import date

import pytest
from langgraph.types import Command

from capstone.mcp import client
from capstone.tools import repository
from capstone.workflows.graph import ReviewerContext, build_refund_graph


@pytest.fixture
def mock_refund_data(monkeypatch, tmp_path):
    source = client.PROJECT_ROOT / "src"
    shutil.copytree(source, tmp_path / "src", ignore=shutil.ignore_patterns("__pycache__"))
    tables = tmp_path / "data" / "shopsense" / "mock_api"
    tables.mkdir(parents=True)
    data = {
        "orders": [{
            "order_ref": "ORDER-A", "customer_ref": "CUSTOMER-A",
            "sku": "SKU-A", "order_value_inr": "2001.00",
        }],
        "refunds": [],
        "products": [{"sku": "SKU-A", "category": "Groceries"}],
        "category_policies": [{"category": "Groceries", "defect_claim_days": 2}],
        "refund_rules": [{"reason_code": "damaged", "refund_pct": 100}],
        "refund_authority": [
            {"approver": "auto", "is_human": False, "max_refund_inr": 2000},
            {"approver": "agent", "is_human": True, "max_refund_inr": 2000},
            {"approver": "team_lead", "is_human": True, "max_refund_inr": 5000},
        ],
    }
    for name, rows in data.items():
        (tables / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")
    monkeypatch.setattr(client, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(repository, "PROJECT_ROOT", tmp_path)
    return tmp_path / "refunds.sqlite"


@pytest.mark.parametrize(
    ("decision", "role", "expected_status"),
    [
        ("approve", "team_lead", "mock_refund_processed"),
        ("approve", "agent", "reviewer_not_authorized"),
        ("approve", None, "reviewer_context_required"),
        ("reject", "team_lead", None),
    ],
)
def test_m6_refund_execution_over_mcp(mock_refund_data, decision, role, expected_status):
    db_path = mock_refund_data
    workflow = build_refund_graph(
        refund_db_path=db_path, use_mcp_orders=True, use_mcp_refunds=True
    )
    config = {"configurable": {"thread_id": "m6-refund-mcp"}}
    ticket = {
        "order_ref": "ORDER-A",
        "authenticated_customer_ref": "CUSTOMER-A",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "request_id": "REQ-A",
    }

    async def run():
        paused = await workflow.ainvoke(ticket, config=config)
        pending, = paused["__interrupt__"]
        assert pending.value["amount_inr"] == "2001.00"
        assert not db_path.exists()
        context = ReviewerContext(approver_role=role) if role else None
        done = await workflow.ainvoke(Command(resume=decision), config=config, context=context)
        assert done.get("refund_result", {}).get("status") == expected_status

    asyncio.run(run())
    if expected_status == "mock_refund_processed":
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute(
                "SELECT request_id, order_ref, amount_inr, status FROM mock_refunds"
            ).fetchall()
        assert rows == [("REQ-A", "ORDER-A", "2001.00", "processed")]
    else:
        assert not db_path.exists()


RESTART_WORKER = r"""
import asyncio
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from capstone.mcp.resources import GROCERY_POLICY_URI
from capstone.schemas.intake import SupportTicket
from capstone.settings import Settings
from capstone.workflows.graph import ReviewerContext, build_refund_graph


def must_not_rerun(*args, **kwargs):
    raise AssertionError("Resume should continue from the saved approval pause.")


async def main():
    stage, checkpoint_path, refund_path = sys.argv[1:]
    config = {"configurable": {"thread_id": "m6-restart-2001"}}
    if stage == "pause":
        answer_policy = lambda question: {
            "citations": [{"source": "category-groceries.md", "section": "4"}]
        }
    else:
        answer_policy = must_not_rerun

    async with AsyncSqliteSaver.from_conn_string(checkpoint_path) as saver:
        workflow = build_refund_graph(
            saver,
            intake_settings=Settings(llm_model="test/model", llm_api_key="test"),
            refund_db_path=Path(refund_path),
            policy_answerer=answer_policy,
            use_mcp_orders=True,
            use_mcp_refunds=True,
            use_mcp_policy=True,
        )

        if stage == "pause":
            ticket = SupportTicket(
                issue_type="refund_request", order_id="ORDER-A",
                sentiment="calm", urgency="medium",
            )
            with patch("capstone.agents.intake_agent.classify_ticket", return_value=ticket):
                paused = await workflow.ainvoke(
                    {
                        "message": "I need a refund for damaged groceries in ORDER-A.",
                        "request_id": "REQ-A",
                        "order_ref": "ORDER-A",
                        "authenticated_customer_ref": "CUSTOMER-A",
                        "delivered_on": date(2026, 11, 8),
                        "reported_on": date(2026, 11, 9),
                        "photo_verified": True,
                    },
                    config=config,
                )
            pending, = paused["__interrupt__"]
            assert paused["triage_status"] == "ready"
            assert paused["order_lookup_status"] == "found"
            assert paused["policy_review_route"] == "human_review"
            assert pending.value["amount_inr"] == "2001.00"
            assert pending.value["mcp_policy"]["uri"] == GROCERY_POLICY_URI
            assert "5.2 If an item delivered is damaged" in pending.value["mcp_policy"]["text"]
            return

        with patch("capstone.agents.intake_agent.classify_ticket", side_effect=must_not_rerun):
            done = await workflow.ainvoke(
                Command(resume=stage),
                config=config,
                context=ReviewerContext(approver_role="team_lead"),
            )

        assert not done.get("__interrupt__")
        assert done["approval_decision"] == stage
        if stage == "approve":
            assert done["refund_result"]["status"] == "mock_refund_processed"
        else:
            assert "refund_result" not in done


asyncio.run(main())
"""


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_m6_refund_resumes_across_processes(mock_refund_data, decision):
    refund_path = mock_refund_data
    root = refund_path.parent
    relative_policy = Path("data/shopsense/corpus/markdown/category-groceries.md")
    target = root / relative_policy
    target.parent.mkdir(parents=True)
    shutil.copyfile(Path(__file__).resolve().parents[2] / relative_policy, target)

    checkpoint = root / "checkpoints.sqlite"
    worker_env = dict(os.environ, PYTHONPATH=str(root / "src"))

    def run_worker(stage):
        result = subprocess.run(
            [sys.executable, "-c", RESTART_WORKER, stage, str(checkpoint), str(refund_path)],
            cwd=root,
            env=worker_env,
            capture_output=True,
            timeout=90,
        )
        assert result.returncode == 0, (result.stdout + result.stderr).decode(
            errors="replace"
        )

    run_worker("pause")
    assert checkpoint.is_file()
    assert not refund_path.exists()

    run_worker(decision)
    if decision == "reject":
        assert not refund_path.exists()
        return

    with closing(sqlite3.connect(refund_path)) as connection:
        rows = connection.execute(
            "SELECT request_id, order_ref, amount_inr, status FROM mock_refunds"
        ).fetchall()
    assert rows == [("REQ-A", "ORDER-A", "2001.00", "processed")]
