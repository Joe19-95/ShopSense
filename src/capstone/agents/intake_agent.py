from capstone.settings import MAX_CUSTOMER_MESSAGE_LENGTH
from typing import Literal

from typing_extensions import NotRequired, TypedDict

from capstone.llm.client import generate_text
from capstone.guardrails.injection import scan_for_injection


class CustomerInputRejected(ValueError):
    """Customer input failed the injection guardrail."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)

from capstone.schemas.intake import Sentiment, SupportTicket
from capstone.settings import PROJECT_ROOT, Settings


def classify_ticket(message: str, settings: Settings) -> SupportTicket:
    if not isinstance(message, str):
        raise ValueError("Customer message must be a string.")

    message = message.strip()

    if not message:
        raise ValueError("Customer message cannot be blank.")

    if len(message) > MAX_CUSTOMER_MESSAGE_LENGTH:
        raise ValueError(f"Customer message cannot exceed {MAX_CUSTOMER_MESSAGE_LENGTH:,} characters.")

    finding = scan_for_injection(
        message, source="customer_input"
    )

    if finding is not None:
        raise CustomerInputRejected(finding.rule)

    prompt_path = PROJECT_ROOT / "prompts" / "intake.md"
    instructions = prompt_path.read_text(encoding="utf-8")

    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": message},
    ]

    response_text = generate_text(
        messages=messages,
        settings=settings,
        json_mode=True,
    )

    return SupportTicket.model_validate_json(response_text)


class RefundTriageUpdate(TypedDict):
    triage_status: Literal["ready", "not_a_refund", "order_mismatch", "prompt_injection_detected"]
    sentiment: NotRequired[Sentiment]
    review_reasons: NotRequired[list[str]]


def triage_refund_ticket(
    message: str, expected_order_ref: str, settings: Settings
) -> RefundTriageUpdate:
    try:
        ticket = classify_ticket(message, settings)
    except CustomerInputRejected as error:
        return {
            "triage_status": "prompt_injection_detected",
            "review_reasons": [error.reason],
        }

    if ticket.issue_type != "refund_request":
        return {"triage_status": "not_a_refund"}

    if ticket.order_id != expected_order_ref:
        return {"triage_status": "order_mismatch"}

    return {
        "triage_status": "ready",
        "sentiment": ticket.sentiment,
        "review_reasons": ["angry_sentiment"] if ticket.sentiment == "angry" else [],
    }
