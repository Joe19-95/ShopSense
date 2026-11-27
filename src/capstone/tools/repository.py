import json

from capstone.settings import PROJECT_ROOT


def load_orders() -> list[dict]:
    orders_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "orders.json"
    )

    with orders_path.open(encoding="utf-8") as file:
        orders = json.load(file)

    if not isinstance(orders, list):
        raise ValueError("orders.json must contain a JSON array.")

    if not all(isinstance(order, dict) for order in orders):
        raise ValueError("Every order must be a JSON object.")

    return orders

def load_shipments() -> list[dict]:
    shipments_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "shipments.json"
    )

    with shipments_path.open(encoding="utf-8") as file:
        shipments = json.load(file)

    if not isinstance(shipments, list):
        raise ValueError("shipments.json must contain a JSON array.")

    if not all(isinstance(shipment, dict) for shipment in shipments):
        raise ValueError("Every shipment must be a JSON object.")

    return shipments

def load_products() -> list[dict]:
    products_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "products.json"
    )

    with products_path.open(encoding="utf-8") as file:
        products = json.load(file)

    if not isinstance(products, list):
        raise ValueError("products.json must contain a JSON array.")

    if not all(isinstance(product, dict) for product in products):
        raise ValueError("Every product must be a JSON object.")

    return products


def load_customer_profiles() -> list[dict]:
    products_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "customer_profiles.json"
    )

    with products_path.open(encoding="utf-8") as file:
        products = json.load(file)

    if not isinstance(products, list):
        raise ValueError("products.json must contain a JSON array.")

    if not all(isinstance(product, dict) for product in products):
        raise ValueError("Every product must be a JSON object.")

    return products

def load_category_policies() -> list[dict]:
    policies_path = (
        PROJECT_ROOT
        / "data"
        / "shopsense"
        / "mock_api"
        / "category_policies.json"
    )

    with policies_path.open(encoding="utf-8") as file:
        policies = json.load(file)

    if not isinstance(policies, list):
        raise ValueError("category_policies.json must contain a JSON array.")

    if not all(isinstance(policy, dict) for policy in policies):
        raise ValueError("Every category policy must be a JSON object.")

    return policies

def load_refund_rules() -> list[dict]:
    rules_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "refund_rules.json"
    )

    with rules_path.open(encoding="utf-8") as file:
        rules = json.load(file)

    if not isinstance(rules, list):
        raise ValueError("refund_rules.json must contain a JSON array.")

    if not all(isinstance(rule, dict) for rule in rules):
        raise ValueError("Every refund rule must be a JSON object.")

    return rules

def load_refund_authorities() -> list[dict]:
    authorities_path = (
        PROJECT_ROOT
        / "data"
        / "shopsense"
        / "mock_api"
        / "refund_authority.json"
    )

    with authorities_path.open(encoding="utf-8") as file:
        authorities = json.load(file)

    if not isinstance(authorities, list):
        raise ValueError("refund_authority.json must contain a JSON array.")

    if not all(isinstance(authority, dict) for authority in authorities):
        raise ValueError("Every authority must be a JSON object.")

    return authorities

def load_refunds() -> list[dict]:
    refunds_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "refunds.json"
    )

    with refunds_path.open(encoding="utf-8") as file:
        refunds = json.load(file)

    if not isinstance(refunds, list):
        raise ValueError("refunds.json must contain a JSON array.")

    if not all(isinstance(refund, dict) for refund in refunds):
        raise ValueError("Every refund must be a JSON object.")

    return refunds

def load_replacements() -> list[dict]:
    replacements_path = (
        PROJECT_ROOT / "data" / "shopsense" / "mock_api" / "replacements.json"
    )

    with replacements_path.open(encoding="utf-8") as file:
        replacements = json.load(file)

    if not isinstance(replacements, list):
        raise ValueError("replacements.json must contain a JSON array.")

    if not all(isinstance(replacement, dict) for replacement in replacements):
        raise ValueError("Every replacement must be a JSON object.")

    return replacements

def load_order_fulfilments() -> list[dict]:
    fulfilments_path = (
        PROJECT_ROOT
        / "data"
        / "shopsense"
        / "mock_api"
        / "order_fulfilment.json"
    )

    with fulfilments_path.open(encoding="utf-8") as file:
        fulfilments = json.load(file)

    if not isinstance(fulfilments, list):
        raise ValueError("order_fulfilment.json must contain a JSON array.")

    if not all(isinstance(item, dict) for item in fulfilments):
        raise ValueError("Every fulfilment must be a JSON object.")

    return fulfilments