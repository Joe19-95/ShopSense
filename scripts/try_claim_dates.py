from datetime import date, timedelta

from capstone.tools.lookups import (
    get_category_policy,
    get_order_fulfilment,
)
from capstone.tools.refund_checks import (
    check_damaged_grocery_requirements,
    is_within_claim_date_window,
)


fulfilment = get_order_fulfilment("KW-O-000000")
policy = get_category_policy("Groceries")

if fulfilment is None or policy is None:
    raise ValueError("Required fulfilment or policy record is missing.")

if fulfilment["delivered_on"] is None:
    raise ValueError("No delivery date is recorded.")

delivered_on = date.fromisoformat(fulfilment["delivered_on"])
claim_days = policy["defect_claim_days"]

print("Date-window checks:")

for days_after in (1, 2, 3):
    reported_on = delivered_on + timedelta(days=days_after)

    result = is_within_claim_date_window(
        delivered_on=delivered_on,
        reported_on=reported_on,
        defect_claim_days=claim_days,
    )

    print(f"Reported on {reported_on}: {result}")

print("\nCombined checks:")

cases = [
    ("Within window, photo missing", 1, False),
    ("Within window, photo verified", 1, True),
    ("After deadline, photo verified", 3, True),
]

for label, days_after, photo_verified in cases:
    result = check_damaged_grocery_requirements(
        delivered_on=delivered_on,
        reported_on=delivered_on + timedelta(days=days_after),
        defect_claim_days=claim_days,  
        photo_verified=photo_verified,
    )

    print(f"{label}: {result['status']}")