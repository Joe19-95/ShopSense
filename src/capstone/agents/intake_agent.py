import json
from typing import Literal, get_args

from capstone.settings import MAX_CUSTOMER_MESSAGE_LENGTH

from typing_extensions import NotRequired, TypedDict

from capstone.llm.client import generate_text
from capstone.guardrails.injection import scan_for_injection
from capstone.observability.learning import learning_step, learning_steps


class CustomerInputRejected(ValueError):
    """Customer input failed the injection guardrail."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)

from capstone.schemas.intake import IssueType, Sentiment, SupportTicket, Urgency
from capstone.settings import PROJECT_ROOT, Settings


def _ticket_preview(values: dict, message: str) -> dict:
    preview = {}
    for field, kind in (
        ("issue_type", IssueType), ("sentiment", Sentiment), ("urgency", Urgency)
    ):
        if field in values:
            value = values[field]
            preview[field] = value if value in get_args(kind) else "[unexpected value]"
    if "order_id" in values:
        order = values["order_id"]
        preview["order_id"] = (
            order if order is None or (isinstance(order, str) and 0 < len(order) <= 100 and order in message)
            else "[unverified reference]"
        )
    return preview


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

    steps = learning_steps.get()
    if steps and steps[-1]["name"] == "model":
        try:
            model_json = json.loads(response_text)
        except (ValueError, RecursionError):
            model_json = None
        steps[-1]["output"] = (
            "Ticket JSON returned" if isinstance(model_json, dict)
            else "Response was not a JSON object"
        )
        steps[-1]["details"] = (
            _ticket_preview(model_json, message)
            if isinstance(model_json, dict) else {"format": "Response was not a JSON object"}
        )

    with learning_step("ticket_validation") as step:
        ticket = SupportTicket.model_validate_json(response_text)
        if step is not None:
            order = "present" if ticket.order_id else "missing"
            step["output"] = (
                f"Issue: {ticket.issue_type} · Sentiment: {ticket.sentiment} · "
                f"Urgency: {ticket.urgency} · Order reference: {order}"
            )
            step["details"] = _ticket_preview(ticket.model_dump(), message)
        return ticket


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
