from capstone.observability.degradation import record_fallback
from capstone.llm.reliability import LLM_TRANSIENT_ERRORS
from capstone.mcp.reliability import MCPDependencyUnavailable
from capstone.reliability.circuit_breaker import CircuitBreakerOpenError
from capstone.observability.logging import get_logger

from datetime import date
from operator import add
from typing import Annotated, Literal
from pathlib import Path
from capstone.schemas.intake import Sentiment
from langgraph.graph import END, START, StateGraph
from typing_extensions import NotRequired, TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from langgraph.checkpoint.base import BaseCheckpointSaver
from dataclasses import dataclass
from decimal import Decimal
from collections.abc import Callable
from capstone.agents.intake_agent import RefundTriageUpdate, triage_refund_ticket
from capstone.agents.rag_agent import RefundPolicyUpdate, get_refund_policy_evidence
from capstone.agents.reviewer_agent import (
    PolicyReviewDecision, PolicyReviewRoute, review_policy_evidence,
)
from capstone.mcp.resources import PolicyResource
from capstone.settings import Settings
from capstone.observability.tracing import trace_workflow_node
from langgraph.runtime import Runtime
from capstone.memory.long_term import load_resolution_preference
from capstone.tools.actions import (
    RefundApproval,
    assess_damaged_refund,
    request_damaged_refund,
)

logger = get_logger(__name__)

DEPENDENCY_ERRORS = (
    *LLM_TRANSIENT_ERRORS,
    CircuitBreakerOpenError,
    MCPDependencyUnavailable,
)


def dependency_fallback(reason: str) -> dict:
    record_fallback(reason, boundary="refund_workflow")
    logger.warning(
        "refund_workflow_degraded used_fallback=true reason=%s",
        reason,
    )

    return {
        "used_fallback": True,
        "fallback_reason": reason,
        "next_step": "manual_review",
        "review_reasons": [reason],
    }


NextStep = Literal["execute", "approval", "manual_review", "stop"]
MAX_INVALID_APPROVAL_ATTEMPTS = 2
REFUND_RECURSION_LIMIT = 12


class RefundState(TypedDict):
    review_reasons: Annotated[list[str], add]
    order_ref: str
    authenticated_customer_ref: str
    delivered_on: date
    reported_on: date
    photo_verified: bool
    order_lookup_status: NotRequired[
        Literal["found", "order_not_found", "service_unavailable"]
    ]
    used_fallback: NotRequired[bool]
    fallback_reason: NotRequired[str]
    message: NotRequired[str]
    mcp_policy: NotRequired[PolicyResource]
    policy_citations: NotRequired[list[dict[str, str | int | None]]]
    policy_review_route: NotRequired[PolicyReviewRoute]
    policy_retry_count: NotRequired[int]
    sentiment: NotRequired[Sentiment]
    triage_status: NotRequired[Literal["ready", "not_a_refund", "order_mismatch", "prompt_injection_detected"]]
    assessment: NotRequired[dict[str, str]]
    next_step: NotRequired[NextStep]
    customer_resolution_preference: NotRequired[str | None]
    approval_decision: NotRequired[Literal["approve", "reject"]]
    invalid_approval_attempts: NotRequired[int]
    approval_error: NotRequired[str | None]
    request_id: str
    refund_result: NotRequired[dict[str, str | int]]


def assess_refund(state: RefundState) -> dict:
    assessment = assess_damaged_refund(
        order_ref=state["order_ref"],
        authenticated_customer_ref=state["authenticated_customer_ref"],
        delivered_on=state["delivered_on"],
        reported_on=state["reported_on"],
        photo_verified=state["photo_verified"],
    )
    next_step: NextStep = "stop"
    if assessment["status"] == "within_auto_limit":
        sentiment = state.get("sentiment")
        if sentiment is None:
            next_step = "manual_review"
        else:
            next_step = "approval" if sentiment == "angry" else "execute"
    elif assessment["status"] == "requires_approval":
        next_step = "approval"
    elif assessment["status"] == "needs_review":
        next_step = "manual_review"

    reasons: list[str] = []
    if (
        state.get("sentiment") == "angry"
        and state.get("triage_status") != "ready"
    ):
        reasons.append("angry_sentiment")
    if assessment["status"] == "requires_approval":
        reasons.append("above_auto_limit")
    if (
        assessment["status"] == "within_auto_limit"
        and state.get("sentiment") is None
    ):
        reasons.append("sentiment_unavailable")

    return {
        "assessment": assessment,
        "next_step": next_step,
        "review_reasons": reasons,
    }


def route_after_assessment(state: RefundState) -> NextStep:
    return state["next_step"]


def await_refund_approval(state: RefundState) -> dict:
    assessment = state["assessment"]
    prompt = {
        "order_ref": assessment["order_ref"],
        "amount_inr": assessment["provisional_amount_inr"],
        "review_reasons": state.get("review_reasons", []),
    }
    preference = state.get("customer_resolution_preference")
    if preference is not None:
        prompt["customer_resolution_preference"] = preference
    citations = state.get("policy_citations")
    if citations:
        prompt["policy_citations"] = citations
    if "mcp_policy" in state:
        prompt["mcp_policy"] = state["mcp_policy"]
    previous_error = state.get("approval_error")
    if previous_error:
        prompt["approval_error"] = previous_error

    decision = interrupt(prompt)
    if decision in ("approve", "reject"):
        return {"approval_decision": decision, "approval_error": None}

    attempts = state.get("invalid_approval_attempts", 0) + 1
    error = (
        "approval_retry_limit_reached"
        if attempts >= MAX_INVALID_APPROVAL_ATTEMPTS
        else "invalid_approval_response"
    )
    return {"invalid_approval_attempts": attempts, "approval_error": error}


@dataclass(frozen=True)
class ReviewerContext:
    approver_role: str


def route_after_approval(state: RefundState) -> Literal["execute", "retry", "stop"]:
    if state.get("approval_decision") == "approve":
        return "execute"
    if state.get("approval_error") == "invalid_approval_response":
        return "retry"
    return "stop"

def route_after_triage(state: RefundState) -> Literal["assess", "stop"]:
    if state.get("used_fallback"):
        return "stop"
    return "assess" if state["triage_status"] == "ready" else "stop"

def build_refund_graph(
    checkpointer: BaseCheckpointSaver | None = None,
    *,
    intake_settings: Settings | None = None,
    refund_db_path: Path,
    customer_memory_db_path: Path | None = None,
    policy_answerer: Callable[[str], dict] | None = None,
    use_mcp_orders: bool = False,
    use_mcp_refunds: bool = False,
    use_mcp_policy: bool = False,
    use_mcp_prompts: bool = False,
):
    def refund_arguments(state: RefundState, runtime: Runtime[ReviewerContext]) -> dict | None:
        approval = None
        if state["next_step"] == "approval":
            reviewer = runtime.context
            if reviewer is None or state.get("approval_decision") != "approve":
                return None

            assessment = state["assessment"]
            approval = RefundApproval(
                request_id=state["request_id"],
                order_ref=assessment["order_ref"],
                amount_inr=Decimal(assessment["provisional_amount_inr"]),
                approver_role=reviewer.approver_role,
            )

        return dict(
            order_ref=state["order_ref"],
            authenticated_customer_ref=state["authenticated_customer_ref"],
            delivered_on=state["delivered_on"],
            reported_on=state["reported_on"],
            photo_verified=state["photo_verified"],
            db_path=refund_db_path,
            request_id=state["request_id"],
            approval=approval,
        )
    def missing_reviewer() -> dict:
        return {
            "refund_result": {
                "status": "reviewer_context_required",
                "message": "Reviewer context is required to record this refund.",
            }
        }

    def execute_refund(state: RefundState, runtime: Runtime[ReviewerContext]) -> dict:
        arguments = refund_arguments(state, runtime)
        if arguments is None:
            return missing_reviewer()
        return {"refund_result": request_damaged_refund(**arguments)}

    builder = StateGraph(RefundState, context_schema=ReviewerContext)
    builder.add_node("assess_refund", assess_refund)
    builder.add_node("await_refund_approval", await_refund_approval)
    if use_mcp_refunds:
        from capstone.mcp.client import execute_refund_over_mcp
        from capstone.schemas.tools import RefundExecution

        async def execute_mcp_refund(state: RefundState, runtime: Runtime[ReviewerContext]) -> dict:
            try:
                arguments = refund_arguments(state, runtime)
                if arguments is None:
                    return missing_reviewer()
                with trace_workflow_node("execute_refund"):
                    result = await execute_refund_over_mcp(RefundExecution(**arguments))
                    return {"refund_result": result}
            except DEPENDENCY_ERRORS:
                result = dependency_fallback("refund_outcome_unconfirmed")
                result["refund_result"] = {
                    "status": "outcome_unconfirmed",
                    "message": "Reconcile the refund before retrying.",
                }
                return result

        builder.add_node("execute_refund", execute_mcp_refund)
    else:
        builder.add_node("execute_refund", execute_refund)
    assessment_entry = "assess_refund"
    if use_mcp_orders:
        from capstone.mcp.client import get_order_over_mcp

        async def lookup_order(state: RefundState) -> dict:
            with trace_workflow_node("lookup_order"):
                result = await get_order_over_mcp(
                    state["order_ref"],
                    authenticated_customer_ref=state["authenticated_customer_ref"],
                )
                status = result.get("status")
                if status == "order_not_found":
                    return {"order_lookup_status": "order_not_found"}

                if (
                    status == "service_unavailable"
                    and result.get("used_fallback") is True
                ):
                    return {
                        "order_lookup_status": "service_unavailable",
                        "used_fallback": True,
                        "fallback_reason": "order_system_unavailable",
                        "next_step": "manual_review",
                        "review_reasons": [
                            "order_system_unavailable"
                        ],
                    }

                if status != "found" or result.get("order_ref") != state["order_ref"]:
                    raise RuntimeError("Unexpected order lookup result from MCP.")
                return {"order_lookup_status": "found"}

        builder.add_node("lookup_order", lookup_order)
        builder.add_conditional_edges(
            "lookup_order",
            lambda state: state["order_lookup_status"],
            {
                "found": "assess_refund",
                "order_not_found": END,
                "service_unavailable": END,
            },
        )
        assessment_entry = "lookup_order"

    if intake_settings is None:
        builder.add_edge(START, assessment_entry)
    else:
        settings = intake_settings

        def triage_refund(state: RefundState) -> dict:
            try:
                with trace_workflow_node("triage_refund"):
                    return triage_refund_ticket(
                        message=state["message"],
                        expected_order_ref=state["order_ref"],
                        settings=settings,
                    )
            except DEPENDENCY_ERRORS:
                result = dependency_fallback("triage_unavailable")
                return result

        builder.add_node("triage_refund", triage_refund)
        builder.add_edge(START, "triage_refund")
        builder.add_conditional_edges(
            "triage_refund",
            route_after_triage,
            {"assess": assessment_entry, "stop": END},
        )
    approval_entry = "await_refund_approval"
    if use_mcp_policy:
        from capstone.mcp.client import read_grocery_policy_over_mcp

        async def load_mcp_policy(state: RefundState) -> dict:
            try:
                with trace_workflow_node("load_mcp_policy"):
                    policy = await read_grocery_policy_over_mcp(
                        authenticated_customer_ref=state["authenticated_customer_ref"]
                    )
                    return {"mcp_policy": policy}
            except DEPENDENCY_ERRORS:
                result = dependency_fallback("policy_resource_unavailable")
                return result

        builder.add_node("load_mcp_policy", load_mcp_policy)
        builder.add_conditional_edges(
            "load_mcp_policy",
            lambda state: (
                "stop" if state.get("used_fallback") else "continue"
            ),
            {"stop": END, "continue": approval_entry},
        )
        approval_entry = "load_mcp_policy"

    if policy_answerer is not None:
        answer_policy = policy_answerer

        def load_policy_evidence(state: RefundState) -> dict:
            try:
                question = (
                    "What evidence is required for a damaged grocery refund, "
                    "and when does it need human approval?"
                )
                if state.get("policy_retry_count", 0):
                    question = (
                        "For damaged groceries, which policy sections govern "
                        "photo evidence and refund approval authority?"
                    )
                with trace_workflow_node("load_policy_evidence"):
                    return get_refund_policy_evidence(question, answer_policy)
            except DEPENDENCY_ERRORS:
                result = dependency_fallback("policy_evidence_unavailable")
                return result

        def review_policy(state: RefundState) -> PolicyReviewDecision:
            return review_policy_evidence(
                has_citations=bool(state.get("policy_citations")),
                retries_used=state.get("policy_retry_count", 0),
            )

        if use_mcp_prompts:
            from asyncio import to_thread
            from capstone.mcp.client import get_policy_prompt_over_mcp

            async def load_policy_evidence_over_mcp(
                state: RefundState,
            ) -> dict:
                try:
                    stage = (
                        "revision"
                        if state.get("policy_retry_count", 0)
                        else "initial"
                    )

                    with trace_workflow_node("load_policy_evidence"):
                        question = await get_policy_prompt_over_mcp(
                            authenticated_customer_ref=state["authenticated_customer_ref"],
                            stage=stage,
                        )

                        return await to_thread(
                            get_refund_policy_evidence,
                            question,
                            answer_policy,
                        )
                except DEPENDENCY_ERRORS:
                    result = dependency_fallback("policy_evidence_unavailable")
                    return result

            builder.add_node(
                "load_policy_evidence",
                load_policy_evidence_over_mcp,
            )
        else:
            builder.add_node(
                "load_policy_evidence",
                load_policy_evidence,
            )
        builder.add_node("review_policy_evidence", review_policy)
        builder.add_conditional_edges(
            "load_policy_evidence",
            lambda state: (
                "stop" if state.get("used_fallback") else "continue"
            ),
            {"stop": END, "continue": "review_policy_evidence"},
        )
        builder.add_conditional_edges(
            "review_policy_evidence",
            lambda state: state["policy_review_route"],
            {"retry_policy": "load_policy_evidence", "human_review": approval_entry},
        )
        approval_entry = "load_policy_evidence"

    if customer_memory_db_path is not None:
        memory_db_path = customer_memory_db_path

        def load_reviewer_context(state: RefundState) -> dict:
            return {
                "customer_resolution_preference": load_resolution_preference(
                    memory_db_path,
                    authenticated_customer_ref=state["authenticated_customer_ref"],
                )
            }

        builder.add_node("load_reviewer_context", load_reviewer_context)
        builder.add_edge("load_reviewer_context", approval_entry)
        approval_entry = "load_reviewer_context"
    builder.add_conditional_edges(
        "assess_refund",
        route_after_assessment,
        {
            "approval": approval_entry,
            "execute": "execute_refund",
            "manual_review": END,
            "stop": END,
        },
    )
    builder.add_conditional_edges(
        "await_refund_approval",
        route_after_approval,
        {
            "execute": "execute_refund",
            "retry": "await_refund_approval",
            "stop": END,
        },
    )
    builder.add_edge("execute_refund", END)

    if checkpointer is None:
        checkpointer = InMemorySaver()
    return builder.compile(checkpointer=checkpointer).with_config(
        {"recursion_limit": REFUND_RECURSION_LIMIT}
    )


