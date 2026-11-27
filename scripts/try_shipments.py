import json

from capstone.tools.lookups import get_shipments


print("Matching shipments:")
print(json.dumps(get_shipments("KW-O-000000"), indent=2))

print("\nUnknown reference:")
print(get_shipments("DOES-NOT-EXIST"))