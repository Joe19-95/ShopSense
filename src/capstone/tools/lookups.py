from capstone.tools.repository import (
    load_orders,
    load_products,
    load_shipments,
    load_category_policies,
    load_refund_rules,
    load_refund_authorities,
    load_refunds,load_order_fulfilments,
    load_customer_profiles,load_replacements,
)

from decimal import Decimal, InvalidOperation
def get_order(order_ref: str) -> dict | None:
    if not isinstance(order_ref, str):
        raise ValueError("Order reference must be a string.")

    order_ref = order_ref.strip()

    if not order_ref:
        raise ValueError("Order reference cannot be blank.")

    orders = load_orders()

    for order in orders:
        if order["order_ref"] == order_ref:
            return order

    return None


def get_shipments(order_ref: str) -> list[dict]:
    if not isinstance(order_ref, str):
        raise ValueError("Order reference must be a string.")

    order_ref = order_ref.strip()

    if not order_ref:
        raise ValueError("Order reference cannot be blank.")

    shipments = load_shipments()

    return [shipment for shipment in shipments if shipment["order_ref"] == order_ref]


def get_product(sku: str) -> dict | None:
    if not isinstance(sku, str):
        raise ValueError("SKU must be a string.")

    sku = sku.strip()

    if not sku:
        raise ValueError("SKU cannot be blank.")

    for product in load_products():
        if product["sku"] == sku:
            return product

    return None

def get_customer_profile(customer_ref: str) -> dict | None:
    for profile in load_customer_profiles():
        if profile["customer_ref"] == customer_ref:
            return profile
    return None


def get_category_policy(category: str) -> dict | None:
    if not isinstance(category, str):
        raise ValueError("Category must be a string.")

    category = category.strip()

    if not category:
        raise ValueError("Category cannot be blank.")

    for policy in load_category_policies():
        if policy["category"] == category:
            return policy

    return None


def get_refund_rule(reason_code: str) -> dict | None:
    if not isinstance(reason_code, str):
        raise ValueError("Reason code must be a string.")

    reason_code = reason_code.strip()

    if not reason_code:
        raise ValueError("Reason code cannot be blank.")

    for rule in load_refund_rules():
        if rule["reason_code"] == reason_code:
            return rule

    return None


def get_auto_refund_authority() -> dict:
    matches = [
        authority
        for authority in load_refund_authorities()
        if authority["approver"] == "auto"
    ]

    if len(matches) != 1:
        raise ValueError("Expected exactly one automated refund authority.")

    authority = matches[0]

    if authority["is_human"] is not False:
        raise ValueError("Automated authority must not represent a human.")

    return authority

def can_approve_refund(approver_role: str, amount_inr: Decimal) -> bool:
    if not isinstance(amount_inr, Decimal) or not amount_inr.is_finite():
        return False
    if amount_inr <= 0:
        return False

    matches = [
        authority
        for authority in load_refund_authorities()
        if authority.get("approver") == approver_role
    ]
    if len(matches) != 1 or matches[0].get("is_human") is not True:
        return False

    try:
        limit = matches[0]["max_refund_inr"]
        if limit is None:
            return approver_role == "finance"
        max_amount = Decimal(str(limit))
    except (KeyError, InvalidOperation):
        return False

    return max_amount.is_finite() and amount_inr <= max_amount

def get_refunds(order_ref: str) -> list[dict]:
    if not isinstance(order_ref, str):
        raise ValueError("Order reference must be a string.")

    order_ref = order_ref.strip()

    if not order_ref:
        raise ValueError("Order reference cannot be blank.")

    return [refund for refund in load_refunds() if refund["order_ref"] == order_ref]

def get_replacements(order_ref: str) -> list[dict]:
    if not isinstance(order_ref, str):
        raise ValueError("Order reference must be a string.")

    order_ref = order_ref.strip()

    if not order_ref:
        raise ValueError("Order reference cannot be blank.")

    return [
        replacement
        for replacement in load_replacements()
        if replacement["order_ref"] == order_ref
    ]


def get_order_fulfilment(order_ref: str) -> dict | None:
    if not isinstance(order_ref, str):
        raise ValueError("Order reference must be a string.")

    order_ref = order_ref.strip()

    if not order_ref:
        raise ValueError("Order reference cannot be blank.")

    matches = [
        item
        for item in load_order_fulfilments()
        if item["order_ref"] == order_ref
    ]

    if len(matches) > 1:
        raise ValueError("Multiple fulfilment records found for this order.")

    return matches[0] if matches else None

