import json
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from capstone.agents import action_agent
from capstone.settings import Settings, PROJECT_ROOT
from capstone.tools.lookups import get_order
from capstone.tools.executor import (
    RefundRequestContext,
    ReplacementRequestContext,
)

ORDER = "KW-O-000000"

CASES = [
    ("What is the status of order", "get_order", None),
    ("What is the carrier and tracking ID for order", "get_shipments", None),
    ("Estimate my refund for the damaged item on order",
     "estimate_damaged_refund", "estimate_calculated"),
    ("Start a refund request for the damaged item on order",
     "request_damaged_refund", "requires_approval"),
    ("Open a replacement request for order",
     "request_replacement", "requested"),
]


def main():
    settings = Settings()
    order = get_order(ORDER)
    assert order is not None
    customer = order["customer_ref"]
    results = []

    for message, expected, status in CASES:
        with TemporaryDirectory() as temp:
            db = Path(temp) / "evaluation.db"
            calls = []
            original = action_agent.execute_tool

            def observe(**kwargs):
                result = original(**kwargs)
                calls.append({
                    "tool": kwargs["name"],
                    "arguments": json.loads(kwargs["arguments_json"]),
                    "result": result,
                })
                return result

            with patch.object(
                action_agent, "execute_tool", side_effect=observe
            ):
                result = action_agent.run_action_agent(
                    message + " " + ORDER,
                    settings,
                    authenticated_customer_ref=customer,
                    refund_context=RefundRequestContext(
                        order_ref=ORDER,
                        authenticated_customer_ref=customer,
                        delivered_on=date(2026, 11, 8),
                        reported_on=date(2026, 11, 9),
                        photo_verified=True,
                        request_id="M2-REFUND",
                        db_path=db,
                    ),
                    replacement_context=ReplacementRequestContext(
                        order_ref=ORDER,
                        authenticated_customer_ref=customer,
                        request_id="M2-REPLACE",
                        db_path=db,
                    ),
                )

            rows = {}
            if db.exists():
                with closing(sqlite3.connect(db)) as conn:
                    for table in (
                        "refund_review_cases",
                        "replacement_requests",
                        "mock_refunds",
                    ):
                        exists = conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                            (table,),
                        ).fetchone()
                        if exists:
                            rows[table] = conn.execute(
                                f"SELECT COUNT(*) FROM {table}"
                            ).fetchone()[0]

            passed = (
                result["ok"]
                and len(calls) == 1
                and calls[0]["tool"] == expected
                and calls[0]["arguments"] == {"order_ref": ORDER}
                and calls[0]["result"]["ok"]
            )

            if passed and status:
                passed = calls[0]["result"]["data"]["status"] == status

            expected_rows = {}
            if expected == "request_damaged_refund":
                expected_rows = {"refund_review_cases": 1}
            elif expected == "request_replacement":
                expected_rows = {"replacement_requests": 1}

            passed = passed and {
                key: value for key, value in rows.items() if value
            } == expected_rows

            results.append({
                "expected_tool": expected,
                "actual_calls": calls,
                "agent_result": result,
                "saved_rows": rows,
                "passed": passed,
            })

            print(expected, "PASS" if passed else "FAIL")

    report = {
        "milestone": "M2",
        "model": settings.llm_model,
        "execution_mode": "live_llm_actual_mock_business_tools",
        "total": len(results),
        "passed": sum(row["passed"] for row in results),
        "results": results,
    }

    output = PROJECT_ROOT / "evaluation" / "m2_final_results.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Passed:", report["passed"], "/", report["total"])
    print("Evidence saved:", output)

    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
