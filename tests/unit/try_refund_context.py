from capstone.tools.lookups import get_order, get_product


def main() -> None:
    order = get_order("KW-O-000000")

    if order is None:
        print("Order not found.")
        return

    product = get_product(order["sku"])

    if product is None:
        print("The order's product was not found.")
        return

    print("Order:", order["order_ref"])
    print("Product SKU:", product["sku"])
    print("Category:", product["category"])
    print("Recorded order value:", order["order_value_inr"])


if __name__ == "__main__":
    main()