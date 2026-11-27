
"""M8 deterministic refund authorization tests."""

from decimal import Decimal

import pytest

from capstone.tools.calculators import calculate_refund_amount
from scripts.eval_m8_refund_authority import (
    CASES,
    evaluate_case,
)


@pytest.mark.parametrize(
    "case",
    CASES,
    ids=lambda case: case["id"],
)
def test_m8_refund_authorization_scenarios(case, tmp_path):
    result = evaluate_case(
        case,
        tmp_path / "refunds.sqlite",
    )

    assert result["passed"], result


def test_m8_evaluator_detects_wrong_expected_outcome(tmp_path):
    case = dict(
        CASES[0],
        expected_status="mock_refund_processed",
    )

    result = evaluate_case(
        case,
        tmp_path / "refunds.sqlite",
    )

    assert result["observed_status"] == "requires_approval"
    assert result["passed"] is False


def test_m8_refund_amount_uses_recorded_value():
    amount = calculate_refund_amount(
        Decimal("60000.00"),
        Decimal("100"),
    )

    assert amount == Decimal("60000.00")


def test_m8_real_auto_cap_requires_human_for_60000():
    from capstone.tools.lookups import (
        can_approve_refund,
        get_auto_refund_authority,
    )

    configured = get_auto_refund_authority()

    assert Decimal(
        str(configured["max_refund_inr"])
    ) < Decimal("60000.00")

    assert can_approve_refund(
        "auto",
        Decimal("60000.00"),
    ) is False
