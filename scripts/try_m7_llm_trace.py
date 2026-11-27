from capstone.agents.intake_agent import classify_ticket
from capstone.observability.logging import configure_logging
from capstone.observability.tracing import (
    build_langfuse_client,
    trace_request,
)
from capstone.settings import Settings


def main() -> None:
    configure_logging()

    settings = Settings()

    langfuse = build_langfuse_client(settings)

    if langfuse is None:
        raise RuntimeError(
            "Langfuse credentials are not configured."
        )

    message = (
        "I want a refund for order KW-O-000000. "
        "The item arrived damaged."
    )

    with trace_request(
        client=langfuse,
        request_id="REQ-M7-LLM-001",
        session_id="SESSION-M7-LLM-001",
        user_id="KW-C-M7-DEMO",
    ):
        ticket = classify_ticket(
            message=message,
            settings=settings,
        )

        print("Issue type:", ticket.issue_type)
        print("Order:", ticket.order_id)
        print("Sentiment:", ticket.sentiment)

    langfuse.flush()

    print("Langfuse telemetry flushed.")


if __name__ == "__main__":
    main()
