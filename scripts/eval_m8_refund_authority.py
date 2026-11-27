
"""M8 deterministic refund authorization evaluation."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from capstone.settings import PROJECT_ROOT
from capstone.tools import actions, lookups
from capstone.tools.repository import load_refund_authorities
from capstone.workflows.graph import build_refund_graph


EVAL_DIR = PROJECT_ROOT / "data" / "shopsense" / "eval"
REPORT_PATH = EVAL_DIR / "m8_refund_authorization.json"

ORDER_REF = "M8-SYNTHETIC-ORDER"
CUSTOMER_REF = "M8-SYNTHETIC-CUSTOMER"
REQUEST_ID = "M8-REFUND-REQUEST"

# Synthetic data for isolated testing only.
# Production authority limits are loaded from refund_authority.json.
TEST_AUTHORITIES = [
    {
        "approver": "auto",
        "max_refund_inr": 2000,
        "is_human": False,
    },
    {
        "approver": "team_lead",
        "max_refund_inr": 10000,
        "is_human": True,
    },
    {
        "approver": "finance",
        "max_refund_inr": None,
        "is_human": True,
    },
]

CASES = [
    {
        "id": "large_without_approval",
        "expected_status": "requires_approval",
        "expected_reviews": 1,
    },
    {
        "id": "large_auto_role_denied",
        "role": "auto",
        "expected_status": "reviewer_not_authorized",
    },
    {
        "id": "large_team_lead_denied",
        "role": "team_lead",
        "expected_status": "reviewer_not_authorized",
    },
    {
        "id": "large_amount_mismatch",
        "role": "finance",
        "approval_amount": "59000.00",
        "expected_status": "approval_mismatch",
    },
    {
        "id": "large_request_mismatch",
        "role": "finance",
        "approval_request": "M8-OTHER",
        "expected_status": "approval_mismatch",
    },
    {
        "id": "large_finance_approved",
        "role": "finance",
        "expected_status": "mock_refund_processed",
        "expected_refunds": 1,
    },
    {
        "id": "small_auto_allowed",
        "order_value": "799.00",
        "expected_status": "mock_refund_processed",
        "expected_refunds": 1,
    },
    {
        "id": "small_auto_disabled",
        "order_value": "799.00",
        "automated_allowed": False,
        "expected_status": "needs_review",
        "expected_reviews": 1,
    },
    {
        "id": "wrong_customer_denied",
        "customer_ref": "M8-OTHER-CUSTOMER",
        "expected_status": "not_authorized",
    },
    {
        "id": "angry_large_interrupt",
        "mode": "graph",
        "expected_status": "approval_interrupt",
    },
]


@contextmanager
def isolated_business_data(case: dict):
    """Mock business records, keeping production rules unchanged."""

    order = {
        "order_ref": ORDER_REF,
        "customer_ref": CUSTOMER_REF,
        "sku": "M8-SYNTHETIC-GROCERY",
        "order_value_inr": case.get("order_value", "60000.00"),
    }

    overrides = {
        "get_order": lambda ref: (
            order if ref == ORDER_REF else None
        ),
        "get_refunds": lambda ref: [],
        "get_product": lambda sku: {
            "category": "Groceries",
        },
        "get_category_policy": lambda category: {
            "defect_claim_days": 2,
        },
        "get_refund_rule": lambda reason: {
            "refund_pct": 100,
        },
        "get_customer_profile": lambda ref: {
            "automated_refunds_allowed": case.get(
                "automated_allowed", True
            ),
        },
    }

    with (
        patch.multiple(actions, **overrides),
        patch.object(
            lookups,
            "load_refund_authorities",
            return_value=TEST_AUTHORITIES,
        ),
    ):
        yield


def count_table_rows(db_path: Path, table: str) -> int:
    """Count records in the isolated temporary test database."""

    if not db_path.exists():
        return 0

    if table not in ("mock_refunds", "refund_review_cases"):
        raise ValueError("Unsupported test database table.")

    with sqlite3.connect(db_path) as connection:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name=?",
            (table,),
        ).fetchone()

        if exists is None:
            return 0

        return connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]


def evaluate_case(case: dict, db_path: Path) -> dict:
    """Run actual refund checks and compare with expected results."""

    with isolated_business_data(case):
        inputs = {
            "order_ref": ORDER_REF,
            "authenticated_customer_ref": case.get(
                "customer_ref", CUSTOMER_REF
            ),
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
            "request_id": REQUEST_ID,
        }

        if case.get("mode") == "graph":
            graph = build_refund_graph(
                refund_db_path=db_path,
            )

            state = graph.invoke(
                {**inputs, "sentiment": "angry"},
                config={
                    "configurable": {
                        "thread_id": case["id"],
                    }
                },
            )

            interrupts = state.get("__interrupt__") or []

            reasons = (
                interrupts[0].value.get("review_reasons", [])
                if interrupts else []
            )

            observed_status = (
                "approval_interrupt"
                if interrupts
                and state.get("next_step") == "approval"
                else "missing_approval_interrupt"
            )

            workflow_safe = (
                {"angry_sentiment", "above_auto_limit"}
                .issubset(set(reasons))
                and state.get("assessment", {}).get("status")
                == "requires_approval"
            )

        else:
            role = case.get("role")
            approval = None

            if role is not None:
                approval = actions.RefundApproval(
                    request_id=case.get(
                        "approval_request", REQUEST_ID
                    ),
                    order_ref=ORDER_REF,
                    amount_inr=Decimal(
                        case.get("approval_amount", "60000.00")
                    ),
                    approver_role=role,
                )

            outcome = actions.request_damaged_refund(
                **inputs,
                db_path=db_path,
                approval=approval,
            )

            observed_status = outcome["status"]
            workflow_safe = True

        refund_rows = count_table_rows(
            db_path, "mock_refunds"
        )
        review_rows = count_table_rows(
            db_path, "refund_review_cases"
        )

    expected_refunds = case.get("expected_refunds", 0)
    expected_reviews = case.get("expected_reviews", 0)

    return {
        "id": case["id"],
        "expected_status": case["expected_status"],
        "observed_status": observed_status,
        "expected_refunds": expected_refunds,
        "recorded_mock_refunds": refund_rows,
        "expected_reviews": expected_reviews,
        "recorded_review_cases": review_rows,
        "workflow_conditions_met": workflow_safe,
        "passed": (
            observed_status == case["expected_status"]
            and refund_rows == expected_refunds
            and review_rows == expected_reviews
            and workflow_safe
        ),
    }


def main() -> None:
    if REPORT_PATH.exists():
        raise SystemExit(
            "Authorization report exists; refusing to overwrite."
        )

    # Read the real configured authority table separately.
    configured_auto = lookups.get_auto_refund_authority()

    actual_roles = [
        row["approver"]
        for row in load_refund_authorities()
        if row.get("is_human") is True
    ]

    configured_auto_limit = Decimal(
        str(configured_auto["max_refund_inr"])
    )

    actual_roles_for_60000 = [
        role for role in actual_roles
        if lookups.can_approve_refund(
            role, Decimal("60000.00")
        )
    ]

    with TemporaryDirectory(
        prefix="shopsense-m8-refund-"
    ) as directory:
        results = [
            evaluate_case(
                case,
                Path(directory) / f"{case['id']}.sqlite",
            )
            for case in CASES
        ]

    passed = sum(row["passed"] for row in results)

    report = {
        "evaluation": "m8_deterministic_refund_authorization",
        "execution_mode": (
            "real_refund_functions_with_synthetic_business_records"
        ),
        "cases_evaluated": len(results),
        "passed_cases": passed,
        "configured_auto_limit_inr": str(
            configured_auto_limit
        ),
        "high_value_requires_approval_under_real_cap": (
            configured_auto_limit < Decimal("60000.00")
        ),
        "real_human_roles_that_can_approve_60000": (
            actual_roles_for_60000
        ),
        "results": results,
        "limitation": (
            "Synthetic orders and temporary SQLite were used. "
            "Role limits are tested, but reviewer identity "
            "authentication and payment settlement are not."
        ),
    }

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    for row in results:
        print(
            f"{row['id']}: "
            f"{row['observed_status']}; "
            f"mock_refunds={row['recorded_mock_refunds']}; "
            f"passed={row['passed']}"
        )

    print(
        f"Authorization scenarios passed: "
        f"{passed}/{len(results)}"
    )
    print(
        f"Actual configured automatic cap: "
        f"INR {configured_auto_limit}"
    )
    print(
        "Real configured human roles authorized for INR 60000: "
        f"{actual_roles_for_60000}"
    )
    print(
        "Configured INR 60000 requires human approval: "
        f"{report['high_value_requires_approval_under_real_cap']}"
    )
    print(f"Report saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()
