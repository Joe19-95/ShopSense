from decimal import Decimal, ROUND_HALF_UP


def calculate_refund_amount(
    order_value_inr: Decimal,
    refund_pct: Decimal,
) -> Decimal:
    if not isinstance(order_value_inr, Decimal):
        raise ValueError("Order value must be a Decimal.")

    if not isinstance(refund_pct, Decimal):
        raise ValueError("Refund percentage must be a Decimal.")

    if not order_value_inr.is_finite() or order_value_inr <= 0:
        raise ValueError("Order value must be finite and greater than zero.")

    if not refund_pct.is_finite() or not 0 <= refund_pct <= 100:
        raise ValueError("Refund percentage must be between 0 and 100.")

    amount = order_value_inr * refund_pct / Decimal("100")

    return amount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )