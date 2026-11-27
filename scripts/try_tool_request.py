import json
from capstone.tools.executor import execute_tool
from capstone.llm.client import generate_tool_message
from capstone.settings import Settings
from capstone.tools.definitions import GET_ORDER_TOOL


def main() -> None:
    messages = [
        {
            "role": "system",
            "content": (
                "You are ShopSense's customer-care assistant. "
                "Use get_order to retrieve recorded order details. "
                "Never invent an order status or order reference. "
                "Ask for the reference when it is missing."
            ),
        },
        {
            "role": "user",
            "content": "What is the status of order KW-O-000000?",
        },
    ]

    message = generate_tool_message(
        messages=messages,
        tools=[GET_ORDER_TOOL],
        settings=Settings(),
    )

    print(json.dumps(message, indent=2))
    tool_calls = message.get("tool_calls", [])

    if not tool_calls:
        print("The model did not request a tool.")
        return

    if len(tool_calls) > 1:
        raise ValueError("This exercise supports one tool call per run.")

    tool_call = tool_calls[0]

    result = execute_tool(
        name=tool_call["function"]["name"],
        arguments_json=tool_call["function"]["arguments"],
        authenticated_customer_ref="KW-C-00246",
    )

    print("\nTool result:")
    print(json.dumps(result, indent=2))
    
    # Preserve the assistant's original tool request and metadata.
    messages.append(message)

    # Add the application's result for that specific request.
    messages.append(
        {
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": json.dumps(result),
        }
    )

    final_message = generate_tool_message(
        messages=messages,
        tools=[GET_ORDER_TOOL],
        settings=Settings(),
    )

    if final_message.get("tool_calls"):
        raise RuntimeError(
            "The model requested another tool. "
            "This exercise stops after one tool execution."
        )

    print("\nCustomer response:")
    print(final_message["content"])

if __name__ == "__main__":
    main()