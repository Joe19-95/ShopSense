import json

from capstone.tools.lookups import get_order_fulfilment


record = get_order_fulfilment("KW-O-000000")
print(json.dumps(record, indent=2))