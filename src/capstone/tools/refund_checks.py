from datetime import date, timedelta
from decimal import Decimal


def is_within_claim_date_window(
    delivered_on: date,
    reported_on: date,
    defect_claim_days: int,
) -> bool:
    # datetime is a subclass of date; accept date-only values here.
    if type(delivered_on) is not date:
        raise ValueError("Delivery date must be a date-only value.")

    if type(reported_on) is not date:
        raise ValueError("Reporting date must be a date-only value.")

    if type(defect_claim_days) is not int or defect_claim_days <= 0:
        raise ValueError("Defect claim days must be a positive integer.")

    elapsed = reported_on - delivered_on

    if elapsed < timedelta(0):
        raise ValueError("Reporting date cannot be before delivery.")

    return elapsed <= timedelta(days=defect_claim_days)


def check_damaged_grocery_requirements(
    delivered_on: date,
    reported_on: date,
    defect_claim_days: int,
    photo_verified: bool,
) -> dict:
    if type(photo_verified) is not bool:
        raise ValueError("Photo verification must be a boolean.")

    within_window = is_within_claim_date_window(
        delivered_on=delivered_on,
        reported_on=reported_on,
        defect_claim_days=defect_claim_days,
    )

    if not within_window:
        return {
            "status": "outside_claim_window",
            "message": "The damage was reported after the claim deadline.",
        }

    if not photo_verified:
        return {
            "status": "photo_required",
            "message": "Verified photo evidence is required to proceed.",
        }

    return {
        "status": "checks_passed",
        "message": "Timing and photo requirements passed.",
    }

def check_auto_refund_limit(
    refund_amount_inr: Decimal,
    max_refund_inr: Decimal,
) -> dict:
    for value in (refund_amount_inr, max_refund_inr):
        if not isinstance(value, Decimal):
            raise ValueError("Refund amount and limit must be Decimals.")

        if not value.is_finite() or value < 0:
            raise ValueError("Refund amount and limit must be finite and nonnegative.")

    if refund_amount_inr > max_refund_inr:
        return {
            "status": "requires_approval",
            "message": "The amount exceeds the automated refund limit.",
        }

    return {
        "status": "within_auto_limit",
        "message": "The amount is within the automated refund limit.",
    }


def check_existing_refunds(refunds: list[dict]) -> dict:
    statuses = {refund["status"] for refund in refunds}

    supported_statuses = {
        "requested",
        "approved",
        "processed",
        "rejected",
    }

    if statuses - supported_statuses:
        raise ValueError("Unsupported refund status requires review.")

    if statuses & {"requested", "approved"}:
        return {
            "status": "refund_in_progress",
            "message": "An existing refund request must be resolved first.",
        }

    if "processed" in statuses:
        return {
            "status": "refund_history_requires_review",
            "message": "Review prior refund amounts before another refund.",
        }

    return {
        "status": "no_active_or_processed_refunds",
        "message": "No active or processed refunds were found.",
    }


def check_order_ownership(
    order_customer_ref: str,
    authenticated_customer_ref: str,
) -> dict:
    for reference in (order_customer_ref, authenticated_customer_ref):
        if not isinstance(reference, str) or not reference.strip():
            raise ValueError("Customer references must be nonblank strings.")

    if order_customer_ref != authenticated_customer_ref:
        return {
            "status": "not_authorized",
            "message": "The customer is not authorized to act on this order.",
        }

    return {
        "status": "ownership_verified",
        "message": "The order belongs to the authenticated customer.",
    }
