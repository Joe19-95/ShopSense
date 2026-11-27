import json
from datetime import date, timedelta

from capstone.tools.actions import assess_damaged_refund
from capstone.tools.lookups import get_order_fulfilment


def main() -> None:
    order_ref = "KW-O-000000"
    fulfilment = get_order_fulfilment(order_ref)

    if fulfilment is None or fulfilment["delivered_on"] is None:
        raise ValueError("A recorded delivery date is required.")

    delivered_on = date.fromisoformat(fulfilment["delivered_on"])

    result = assess_damaged_refund(
        order_ref=order_ref,
        authenticated_customer_ref="KW-C-00246",
        delivered_on=delivered_on,
        # Synthetic reporting date and evidence for this exercise.
        reported_on=delivered_on + timedelta(days=1),
        photo_verified=True,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()