import json
from datetime import date
from unittest.mock import patch

from capstone.settings import PROJECT_ROOT
from capstone.workflows import graph as refund_graph

EVAL_DIR = PROJECT_ROOT / "data" / "shopsense" / "eval"
CASES_PATH = EVAL_DIR / "m8_routing_cases.json"
REPORT_PATH = EVAL_DIR / "m8_routing_baseline.json"


def evaluate_case(case: dict) -> dict:
    """Score one controlled workflow-routing scenario."""

    stage = case["stage"]
    reasons_match = True

    if stage == "assessment":
        state = {
            "order_ref": "M8-TEST-ORDER",
            "authenticated_customer_ref": "M8-TEST-CUSTOMER",
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
            "request_id": case["id"],
            "review_reasons": [],
            "sentiment": case["sentiment"],
            "triage_status": "ready",
        }

        with patch.object(
            refund_graph,
            "assess_damaged_refund",
            return_value={"status": case["assessment_status"]},
        ):
            update = refund_graph.assess_refund(state)

        actual = refund_graph.route_after_assessment(
            {
                **state,
                **update,
            }
        )

        reasons_match = update["review_reasons"] == case["expected_reasons"]

    elif stage == "triage":
        actual = refund_graph.route_after_triage(
            {
                "triage_status": case["triage_status"],
            }
        )

    elif stage == "approval":
        actual = refund_graph.route_after_approval(case["state"])

    else:
        raise ValueError(f"Unsupported routing stage: {stage}")

    return {
        "id": case["id"],
        "stage": stage,
        "expected_route": case["expected_route"],
        "actual_route": actual,
        "route_match": actual == case["expected_route"],
        "review_reasons_match": reasons_match,
        "passed": (actual == case["expected_route"] and reasons_match),
    }


def main() -> None:
    if REPORT_PATH.exists():
        raise SystemExit("Routing baseline already exists; refusing to overwrite.")

    dataset = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    cases = dataset["cases"]

    if len(cases) != 12:
        raise ValueError("Expected exactly 12 routing cases.")

    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate routing case IDs.")

    results = [evaluate_case(case) for case in cases]
    passed = sum(item["passed"] for item in results)

    report = {
        "evaluation": "m8_langgraph_component_routing",
        "execution_mode": "controlled_assessment_inputs",
        "cases_evaluated": len(results),
        "passed_cases": passed,
        "pass_rate": passed / len(results),
        "results": results,
        "limitation": (
            "Tests real workflow routing with controlled state; "
            "does not evaluate LLM triage accuracy, tool correctness "
            "or end-to-end customer requests."
        ),
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    for result in results:
        print(
            f"{result['id']}: "
            f"{result['actual_route']} "
            f"passed={result['passed']}"
        )

    print(f"Routing cases passed: {passed}/{len(results)}")
    print(f"Saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()
