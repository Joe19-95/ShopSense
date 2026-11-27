from capstone.settings import MAX_CUSTOMER_MESSAGE_LENGTH
"""M8: route customer messages using existing M1 triage."""
from collections.abc import Callable
from typing import Literal
from typing_extensions import NotRequired, TypedDict
from langgraph.graph import END, START, StateGraph

from capstone.agents.intake_agent import classify_ticket
from capstone.guardrails.injection import checked_rules, scan_for_injection
from capstone.schemas.intake import IssueType, Sentiment
from capstone.settings import Settings
from capstone.observability.tracing import trace_workflow_node
from capstone.observability.learning import learning_step

Route = Literal["policy", "protected", "review", "refused"]

PROTECTED_ISSUES = {
    "cancel_order", "damaged_delivery", "delivery_delay",
    "missing_item", "payment_issue", "refund_request",
    "return_request", "track_order", "warranty_claim", "wrong_item",
}


class ChatState(TypedDict):
    message: str
    issue_type: NotRequired[IssueType]
    order_id: NotRequired[str | None]
    sentiment: NotRequired[Sentiment]
    route: NotRequired[Route]
    blocked_rule: NotRequired[str]
    status: NotRequired[str]
    result: NotRequired[dict]


def route_after_intake(state: ChatState) -> Route:
    if "blocked_rule" in state:
        return "refused"
    if state["sentiment"] in {"angry", "distressed"}:
        return "review"
    if state["issue_type"] == "product_information":
        return "policy"
    if state["issue_type"] in PROTECTED_ISSUES:
        return "protected"
    return "review"


def build_chat_graph(
    *,
    settings: Settings,
    policy_answerer: Callable[[str], dict],
):
    def classify_intake(state: ChatState) -> dict:
        message = state["message"]
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Customer message must be nonblank.")
        if len(message) > MAX_CUSTOMER_MESSAGE_LENGTH:
            raise ValueError("Customer message is too long.")

        with learning_step("input_guard") as step:
            finding = scan_for_injection(message, source="customer_input")
            if step is not None:
                step["output"] = (
                    "Request flagged for refusal" if finding else "Message cleared for intake"
                )
                step["details"] = {
                    "checks": checked_rules(finding),
                    "matched": finding.rule if finding else None,
                }
        if finding is not None:
            return {"blocked_rule": finding.rule}

        ticket = classify_ticket(message.strip(), settings)
        return {
            "issue_type": ticket.issue_type,
            "order_id": ticket.order_id,
            "sentiment": ticket.sentiment,
        }

    def answer_policy(state: ChatState) -> dict:
        return {
            "route": "policy",
            "status": "answered",
            "result": policy_answerer(state["message"]),
        }

    def protected(state: ChatState) -> dict:
        return {
            "route": "protected",
            "status": "authentication_required",
            "result": {
                "answer": (
                    "Authenticated support is required. "
                    "No order or refund action was performed."
                ),
                "citations": [],
            },
        }

    def review(state: ChatState) -> dict:
        return {
            "route": "review",
            "status": "human_review_required",
            "result": {
                "answer": (
                    "This request needs a human support review. "
                    "No review case has been created."
                ),
                "citations": [],
            },
        }

    def refused(state: ChatState) -> dict:
        return {
            "route": "refused",
            "status": "prompt_injection_detected",
            "blocked_rule": state["blocked_rule"],
            "result": {
                "answer": "This request contains instructions that cannot be followed.",
                "citations": [],
            },
        }

    def traced_node(name, function):
        def run(state: ChatState) -> dict:
            with trace_workflow_node(name):
                return function(state)
        return run

    builder = StateGraph(ChatState)
    builder.add_node("classify_intake", traced_node("classify_intake", classify_intake))
    builder.add_node("answer_policy", traced_node("answer_policy", answer_policy))
    builder.add_node("protected", traced_node("protected", protected))
    builder.add_node("review", traced_node("review", review))
    builder.add_node("refused", traced_node("refused", refused))

    builder.add_edge(START, "classify_intake")
    builder.add_conditional_edges(
        "classify_intake",
        route_after_intake,
        {
            "policy": "answer_policy",
            "protected": "protected",
            "review": "review",
            "refused": "refused",
        },
    )
    for node in ("answer_policy", "protected", "review", "refused"):
        builder.add_edge(node, END)

    return builder.compile()
