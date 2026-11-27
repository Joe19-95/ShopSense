import json
from collections import Counter
from capstone.tools.refund_checks import check_existing_refunds
from capstone.tools.lookups import get_refunds
from capstone.tools.repository import load_refunds


print("Refunds for the example order:")
print(json.dumps(get_refunds("KW-O-001363"), indent=2))

print("\nRefunds for our working order:")
print(json.dumps(get_refunds("KW-O-000000"), indent=2))

print("\nStatuses across the dataset:")
print(dict(Counter(refund["status"] for refund in load_refunds())))

print("\nExisting-refund checks:")

for order_ref in ("KW-O-001363", "KW-O-000000"):
    result = check_existing_refunds(get_refunds(order_ref))
    print(f"{order_ref}: {result['status']}")
    
refunds = load_refunds()

refund_id_counts = Counter(refund["refund_id"] for refund in refunds)
order_ref_counts = Counter(refund["order_ref"] for refund in refunds)

print(
    "\nRepeated refund IDs:",
    {key: count for key, count in refund_id_counts.items() if count > 1},
)

print(
    "Orders with multiple refund records:",
    {key: count for key, count in order_ref_counts.items() if count > 1},
)

print("\nMultiple refunds for one order:")
print(json.dumps(get_refunds("KW-O-001245"), indent=2))

result = check_existing_refunds(get_refunds("KW-O-001245"))
print("Multiple-refund decision:", result["status"])