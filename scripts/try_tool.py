import json

from capstone.tools.executor import execute_tool


valid_result = execute_tool(
    name="get_order",
    arguments_json=json.dumps({"order_ref": "KW-O-000000"}),
    authenticated_customer_ref="KW-C-00246",
)
print("Valid request:", valid_result)

invalid_result = execute_tool(
    name="get_order",
    arguments_json=json.dumps({"order_ref": 123}),
)
print("Invalid request:", invalid_result)