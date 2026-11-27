import asyncio
from datetime import date

from capstone.observability.tracing import (
    build_langfuse_client,
    build_langfuse_handler,
    trace_request,
)
from capstone.settings import PROJECT_ROOT, Settings
from capstone.tools.repository import load_orders
from capstone.workflows import graph as refund_graph


def demo_refund_assessment(**kwargs) -> dict[str, str]:
    """Return the known M7 learning case without executing a refund."""

    return {
        "status": "requires_approval",
        "order_ref": kwargs["order_ref"],
        "provisional_amount_inr": "2001.00",
    }


async def main() -> None:
    settings = Settings()

    langfuse = build_langfuse_client(settings)
    handler = build_langfuse_handler(langfuse)

    if langfuse is None or handler is None:
        raise RuntimeError(
            "Langfuse credentials are not configured in the project .env file."
        )

    order = load_orders()[0]

    request_id = "REQ-M7-TRACE-001"
    thread_id = "THREAD-M7-TRACE-001"

    # Demo-only replacement so this run always reaches human approval.
    refund_graph.assess_damaged_refund = demo_refund_assessment

    workflow = refund_graph.build_refund_graph(
        refund_db_path=PROJECT_ROOT / "runtime" / "m7-trace-demo.sqlite3",
        use_mcp_orders=True,
    )

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "callbacks": [handler],
        "run_name": "m7-refund-trace-demo",
    }

    with trace_request(
        client=langfuse,
        request_id=request_id,
        session_id=thread_id,
        user_id=order["customer_ref"],
    ) as observation:
        result = await workflow.ainvoke(
            {
                "request_id": request_id,
                "order_ref": order["order_ref"],
                "authenticated_customer_ref": order["customer_ref"],
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config=config,
        )

        pending, = result["__interrupt__"]

        if observation is not None:
            observation.update(
                output={
                    "status": "paused_for_approval",
                    "amount_inr": pending.value["amount_inr"],
                }
            )

        print("Trace request:", request_id)
        print("Order:", order["order_ref"])
        print("Amount:", pending.value["amount_inr"])
        print("Workflow status: paused_for_approval")
        print("Refund executed: NO")

    # Short-lived scripts must flush background telemetry before exiting.
    langfuse.flush()

    print("Langfuse telemetry flushed.")


if __name__ == "__main__":
    asyncio.run(main())
