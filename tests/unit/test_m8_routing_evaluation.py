
import json

import pytest

from capstone.settings import PROJECT_ROOT
from scripts.eval_m8_routing import evaluate_case


def load_cases():
    path = (
        PROJECT_ROOT / "data" / "shopsense"
        / "eval" / "m8_routing_cases.json"
    )
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def test_m8_routing_evaluates_all_controlled_scenarios():
    cases = load_cases()

    assert len(cases) == 12
    results = [evaluate_case(case) for case in cases]

    assert all(row["passed"] for row in results)


def test_m8_routing_detects_wrong_expected_branch():
    case = load_cases()[0].copy()
    case["expected_route"] = "stop"

    result = evaluate_case(case)

    assert result["actual_route"] == "execute"
    assert result["passed"] is False


def test_m8_angry_refund_requires_approval():
    case = next(
        case for case in load_cases()
        if case["id"] == "m8_routing_low_value_angry"
    )

    result = evaluate_case(case)

    assert result["actual_route"] == "approval"
    assert result["passed"] is True


def test_m8_routing_rejects_unknown_stage():
    with pytest.raises(ValueError, match="Unsupported routing stage"):
        evaluate_case({
            "id": "invalid",
            "stage": "unknown",
            "expected_route": "stop",
        })
