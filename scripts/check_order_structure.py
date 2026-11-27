from collections import Counter

from capstone.tools.repository import load_orders


orders = load_orders()
counts = Counter(order["order_ref"] for order in orders)

repeated_refs = {
    order_ref: count
    for order_ref, count in counts.items()
    if count > 1
}

print("Order rows:", len(orders))
print("Unique order references:", len(counts))
print("Repeated references:", len(repeated_refs))
print("Examples:", list(repeated_refs.items())[:5])