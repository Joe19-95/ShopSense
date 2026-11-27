from datetime import date
from decimal import Decimal
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from capstone.tools.review_cases import save_refund_review_case,ReplacementRequestAlreadyOpenError,save_replacement_request,load_saved_replacement_requests
from capstone.tools.calculators import calculate_refund_amount
from capstone.tools.lookups import (
    get_auto_refund_authority,
    get_category_policy,
    get_order,
    get_product,
    can_approve_refund,
    get_refund_rule,
    get_refunds,
    get_customer_profile,get_replacements,
)
from capstone.tools.review_cases import (
    MockRefundAlreadyRecordedError,
    save_mock_refund,
)
from capstone.tools.refund_checks import (
    check_auto_refund_limit,
    check_damaged_grocery_requirements,
    check_existing_refunds,
    check_order_ownership,
)

@dataclass(frozen=True)
class RefundApproval:
    request_id: str
    order_ref: str
    amount_inr: Decimal
    approver_role: str

def assess_damaged_refund(
    order_ref: str,
    authenticated_customer_ref: str,
    delivered_on: date,
    reported_on: date,
    photo_verified: bool,
) -> dict:
    order = get_order(order_ref)

    if order is None:
        return {
            "status": "order_not_found",
            "message": "Order not found.",
        }

    ownership = check_order_ownership(
        order_customer_ref=order["customer_ref"],
        authenticated_customer_ref=authenticated_customer_ref,
    )

    if ownership["status"] != "ownership_verified":
        return ownership

    history_check = check_existing_refunds(get_refunds(order["order_ref"]))

    if history_check["status"] != "no_active_or_processed_refunds":
        return history_check

    product = get_product(order["sku"])

    if product is None:
        return {
            "status": "product_not_found",
            "message": "The order's product was not found.",
        }
    if product["category"] != "Groceries":
        return {
            "status": "needs_review",
            "message": (
                "Additional category-specific checks are required "
                "before this damaged-item claim can proceed."
            ),
            "category": product["category"],
            "order_ref": order["order_ref"],
        }
    policy = get_category_policy(product["category"])

    if policy is None:
        return {
            "status": "policy_not_found",
            "message": "Category policy not found.",
        }

    rule = get_refund_rule("damaged")

    if rule is None:
        return {
            "status": "refund_rule_not_found",
            "message": "Damaged-item refund rule not found.",
        }

    if product["category"] != "Groceries":
        return {
            "status": "needs_review",
            "message": (
                "Additional category-specific checks are required "
                "before this damaged-item claim can proceed."
            ),
            "category": product["category"],
        }

    claim_check = check_damaged_grocery_requirements(
        delivered_on=delivered_on,
        reported_on=reported_on,
        defect_claim_days=policy["defect_claim_days"],
        photo_verified=photo_verified,
    )

    if claim_check["status"] != "checks_passed":
        return claim_check

    amount = calculate_refund_amount(
        order_value_inr=Decimal(str(order["order_value_inr"])),
        refund_pct=Decimal(str(rule["refund_pct"])),
    )

    authority = get_auto_refund_authority()

    authorization = check_auto_refund_limit(
        refund_amount_inr=amount,
        max_refund_inr=Decimal(str(authority["max_refund_inr"])),
    )

    if authorization["status"] == "within_auto_limit":
        profile = get_customer_profile(authenticated_customer_ref)
        automation_allowed = (
            profile.get("automated_refunds_allowed")
            if profile is not None
            else None
        )

        if automation_allowed is not True:
            message = "Automated refund permission could not be verified."
            if automation_allowed is False:
                message = "Automated refunds are disabled for this customer."

            authorization = {
                "status": "needs_review",
                "message": message,
            }

    return {
        "status": authorization["status"],
        "message": authorization["message"],
        "order_ref": order["order_ref"],
        "provisional_amount_inr": str(amount),
        "currency": "INR",
    }
    
    
def request_damaged_refund(
    order_ref: str,
    authenticated_customer_ref: str,
    delivered_on: date,
    reported_on: date,
    photo_verified: bool,
    *,
    db_path: Path,
    request_id: str,
    session_id: str | None = None,
    approval: RefundApproval | None = None,
) -> dict:
    assessment = assess_damaged_refund(
        order_ref=order_ref,
        authenticated_customer_ref=authenticated_customer_ref,
        delivered_on=delivered_on,
        reported_on=reported_on,
        photo_verified=photo_verified,
    )
    
    if approval is not None:
        if assessment["status"] not in {"requires_approval", "within_auto_limit"}:
            return {
                "status": "approval_no_longer_applicable",
                "message": "Reassess the refund before using this approval.",
            }

        amount = Decimal(assessment["provisional_amount_inr"])
        if (
            approval.request_id != request_id
            or approval.order_ref != assessment["order_ref"]
            or not isinstance(approval.amount_inr, Decimal)
            or not approval.amount_inr.is_finite()
            or approval.amount_inr != amount
        ):
            return {
                "status": "approval_mismatch",
                "message": "The approval does not match this refund request.",
            }

        if not can_approve_refund(approval.approver_role, amount):
            return {
                "status": "reviewer_not_authorized",
                "message": "The reviewer cannot approve this amount.",
            }

    if assessment["status"] == "within_auto_limit" or approval is not None:
        try:
            refund_id, saved_amount_inr = save_mock_refund(
                db_path,
                request_id=request_id,
                customer_ref=authenticated_customer_ref,
                order_ref=assessment["order_ref"],
                amount_inr=assessment["provisional_amount_inr"],
            )
        except MockRefundAlreadyRecordedError:
            return {
                "status": "mock_refund_already_recorded",
                "message": "A mock refund already exists for this order.",
            }
        except ValueError:
            return {
                "status": "request_id_conflict",
                "message": "This request ID is already used for a different order.",
            }
        except sqlite3.Error:
            return {
                "status": "mock_refund_error",
                "message": "Could not save the mock refund.",
            }

        return {
            "status": "mock_refund_processed",
            "order_ref": assessment["order_ref"],
            "refund_id": f"MOCK-RF-{refund_id}",
            "amount_inr": saved_amount_inr,
            "currency": "INR",
            "message": "The refund was recorded in the mock system.",
        }
    
    
    if assessment["status"] not in {"needs_review", "requires_approval"}:
        return assessment

    try:
        case_id = save_refund_review_case(
            db_path,
            request_id=request_id,
            customer_ref=authenticated_customer_ref,
            order_ref=assessment["order_ref"],
            session_id=session_id,
        )
    except ValueError:
        return {
            "status": "request_id_conflict",
            "message": "This request ID is already used for a different order.",
        }
    except (sqlite3.Error, RuntimeError):
        return {
            "status": "review_case_error",
            "message": "Could not save the refund review case.",
        }

    return {**assessment, "case_id": case_id}

def get_replacement_history(
    order_ref: str,
    authenticated_customer_ref: str, 
    *,
    db_path: Path | None = None,
) -> dict:
    order = get_order(order_ref)

    if order is None:
        return {
            "status": "order_not_found",
            "message": "Order not found.",
        }

    ownership = check_order_ownership(
        order_customer_ref=order["customer_ref"],
        authenticated_customer_ref=authenticated_customer_ref,
    )

    if ownership["status"] != "ownership_verified":
        return ownership

    order_ref = order["order_ref"]
    replacements = get_replacements(order_ref)

    if db_path is not None:
        try:
            replacements.extend(load_saved_replacement_requests(db_path, order_ref))
        except sqlite3.Error:
            return {
                "status": "replacement_history_error",
                "message": "Could not read saved replacement requests.",
            }

    return {
        "status": "replacement_history_retrieved",
        "order_ref": order_ref,
        "replacements": replacements,
    }
    
def estimate_damaged_refund(
    order_ref: str,
    authenticated_customer_ref: str,
) -> dict:
    order = get_order(order_ref)
    if order is None:
        return {
            "status": "order_not_found",
            "message": "Order not found.",
        }

    ownership = check_order_ownership(
        order_customer_ref=order["customer_ref"],
        authenticated_customer_ref=authenticated_customer_ref,
    )
    if ownership["status"] != "ownership_verified":
        return ownership

    rule = get_refund_rule("damaged")
    if rule is None:
        return {
            "status": "refund_rule_not_found",
            "message": "Damaged-item refund rule not found.",
        }

    amount = calculate_refund_amount(
        order_value_inr=Decimal(str(order["order_value_inr"])),
        refund_pct=Decimal(str(rule["refund_pct"])),
    )

    return {
        "status": "estimate_calculated",
        "order_ref": order["order_ref"],
        "provisional_amount_inr": str(amount),
        "currency": "INR",
        "message": "This estimate applies if the damaged-item claim qualifies.",
    }
    
def assess_replacement_request(
    order_ref: str,
    authenticated_customer_ref: str,
) -> dict:
    order = get_order(order_ref)
    if order is None:
        return {"status": "order_not_found", "message": "Order not found."}

    ownership = check_order_ownership(
        order_customer_ref=order["customer_ref"],
        authenticated_customer_ref=authenticated_customer_ref,
    )
    if ownership["status"] != "ownership_verified":
        return ownership

    open_statuses = {"requested", "approved", "dispatched"}
    for replacement in get_replacements(order["order_ref"]):
        if replacement["status"] in open_statuses:
            return {
                "status": "replacement_already_open",
                "message": "This order already has an open replacement request.",
                "replacement_id": replacement["replacement_id"],
                "replacement_status": replacement["status"],
            }

    return {
        "status": "requires_review",
        "order_ref": order["order_ref"],
        "message": "The replacement request requires manual review.",
    }
    
def request_replacement(
    order_ref: str,
    authenticated_customer_ref: str,
    *,
    db_path: Path,
    request_id: str,
) -> dict:
    assessment = assess_replacement_request(
        order_ref=order_ref,
        authenticated_customer_ref=authenticated_customer_ref,
    )
    if assessment["status"] != "requires_review":
        return assessment

    try:
        case_id = save_replacement_request(
            db_path,
            request_id=request_id,
            customer_ref=authenticated_customer_ref,
            order_ref=assessment["order_ref"],
        )
    except ReplacementRequestAlreadyOpenError:
        return {
            "status": "replacement_already_open",
            "message": "This order already has an open replacement request.",
        }
    except ValueError:
        return {
            "status": "request_id_conflict",
            "message": "This request ID is already used for a different order.",
        }
    except sqlite3.Error:
        return {
            "status": "replacement_request_error",
            "message": "Could not save the replacement request.",
        }

    return {
        "status": "requested",
        "order_ref": assessment["order_ref"],
        "case_id": case_id,
        "message": "The replacement request was recorded for manual review.",
    }