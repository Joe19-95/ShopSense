import subprocess
import sys
import time

REFUND_PROCESS = """
from datetime import date
import sys
from pathlib import Path
from threading import Event
from unittest.mock import patch

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from capstone.tools import actions
from capstone.workflows.graph import build_refund_graph

stage, db_path = sys.argv[1:]
config = {"configurable": {"thread_id": "refund-restart-1"}}

with SqliteSaver.from_conn_string(db_path) as checkpointer:
    graph = build_refund_graph(
        checkpointer,
        refund_db_path=Path(db_path).with_name("refunds.sqlite"),
    )

    if stage in {"pause", "pause_and_wait"}:
        order = {
            "order_ref": "ORDER-A",
            "customer_ref": "CUSTOMER-A",
            "sku": "SKU-A",
            "order_value_inr": "2001.00",
        }
        with patch.multiple(
            actions,
            get_order=lambda _: order,
            get_refunds=lambda _: [],
            get_product=lambda _: {"category": "Groceries"},
            get_category_policy=lambda _: {"defect_claim_days": 2},
            get_refund_rule=lambda _: {"refund_pct": 100},
            get_auto_refund_authority=lambda: {"max_refund_inr": 2000},
        ):
            result = graph.invoke(
                {
                    "order_ref": "ORDER-A",
                    "authenticated_customer_ref": "CUSTOMER-A",
                    "delivered_on": date(2026, 11, 8),
                    "reported_on": date(2026, 11, 9),
                    "photo_verified": True,
                },
                config=config,
            )

        pending, = result["__interrupt__"]
        assert pending.value == {
            "order_ref": "ORDER-A",
            "amount_inr": "2001.00",
            "review_reasons": ["above_auto_limit"],
        }
        print("Paused ORDER-A for approval")
        if stage == "pause_and_wait":
            Path(db_path).with_suffix(".ready").touch()
            Event().wait()
    else:
        with patch(
            "capstone.workflows.graph.assess_damaged_refund",
            side_effect=AssertionError("Assessment should not rerun on resume"),
        ):
            result = graph.invoke(Command(resume="reject"), config=config)

        assert result["assessment"]["order_ref"] == "ORDER-A"
        assert result["approval_decision"] == "reject"
        assert not result.get("__interrupt__")
        print("Resumed ORDER-A and recorded rejection")
"""


def test_m5_refund_approval_resumes_in_fresh_python_process(tmp_path):
    db_path = tmp_path / "refund-checkpoints.sqlite"

    for stage, expected_output in (
        ("pause", "Paused ORDER-A for approval"),
        ("resume", "Resumed ORDER-A and recorded rejection"),
    ):
        result = subprocess.run(
            [sys.executable, "-c", REFUND_PROCESS, stage, str(db_path)],
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert expected_output in result.stdout
        
def test_m5_refund_approval_resumes_after_process_is_killed(tmp_path):
    db_path = tmp_path / "refund-checkpoints.sqlite"
    ready_path = db_path.with_suffix(".ready")

    with subprocess.Popen(
        [sys.executable, "-c", REFUND_PROCESS, "pause_and_wait", str(db_path)]
    ) as paused_process:
        try:
            deadline = time.monotonic() + 90
            while not ready_path.exists():
                assert paused_process.poll() is None, "Child exited before pausing"
                assert time.monotonic() < deadline, "Child did not pause in time"
                time.sleep(0.1)

            assert paused_process.poll() is None, "Child exited before the kill"
            paused_process.kill()
        finally:
            if paused_process.poll() is None:
                paused_process.kill()
            paused_process.wait(timeout=10)

    resumed = subprocess.run(
        [sys.executable, "-c", REFUND_PROCESS, "resume", str(db_path)],
        capture_output=True,
        text=True,
        timeout=90,
    )

    assert resumed.returncode == 0, resumed.stdout + resumed.stderr
    assert "Resumed ORDER-A and recorded rejection" in resumed.stdout