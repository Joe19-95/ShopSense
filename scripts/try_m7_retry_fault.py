import asyncio

from capstone.mcp import client
from capstone.observability.logging import configure_logging


attempts = 0


async def flaky_order_system(
    name,
    arguments,
    authenticated_customer_ref,
    **kwargs,
):
    global attempts

    attempts += 1

    print(f"Injected order-system attempt: {attempts}")

    if attempts <= 2:
        raise TimeoutError(
            "simulated temporary order-system timeout"
        )

    return {
        "status": "found",
        "order_ref": arguments["order_ref"],
    }


async def main() -> None:
    configure_logging()

    # Demo-only fault injection.
    # Production MCP code is not changed.
    client._call_tool = flaky_order_system

    result = await client.get_order_over_mcp(
        "KW-O-000000",
        "KW-C-M7-DEMO",
    )

    print()
    print("Final result:", result)
    print("Total attempts:", attempts)


if __name__ == "__main__":
    asyncio.run(main())
