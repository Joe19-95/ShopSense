from capstone.observability.degradation import record_fallback
from capstone.observability.learning import learning_step
from fastapi import FastAPI, HTTPException, Request
from contextlib import asynccontextmanager
from uuid import uuid4

from capstone.observability.logging import (
    configure_logging,
    get_logger,
)
from capstone.observability.tracing import (
    build_langfuse_client,
    trace_request,
    trace_workflow_node,
)
from pydantic import ValidationError

from capstone.agents.intake_agent import (
    classify_ticket,
    CustomerInputRejected,
)
from capstone.schemas.intake import ClassifyTicketRequest, SupportTicket
from capstone.settings import Settings
from capstone.llm.client import EmptyModelResponseError
from litellm import RateLimitError, Timeout
from litellm.exceptions import (
    ServiceUnavailableError,
    APIConnectionError,
    BadRequestError,
)
from capstone.reliability.circuit_breaker import (
    CircuitBreakerOpenError,
)

from contextlib import closing
from pathlib import Path
from tempfile import gettempdir

from qdrant_client import QdrantClient

from capstone.rag.answer import answer_policy_question
from capstone.rag.index import POLICY_COLLECTION
from capstone.schemas.chat import ChatRequest, ChatResponse
from capstone.workflows.chat_graph import build_chat_graph

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app):
    configure_logging()
    app.state.langfuse = None

    try:
        app.state.langfuse = build_langfuse_client(Settings())
    except Exception as error:
        logger.warning(
            "telemetry_initialization_failed type=%s",
            type(error).__name__,
        )

    try:
        yield
    finally:
        if app.state.langfuse is not None:
            app.state.langfuse.flush()


app = FastAPI(title="ShopSense AI", lifespan=lifespan)


@app.middleware("http")
async def observe_ai_request(request: Request, call_next):
    routes = {
        "/chat": "chat",
        "/api/v1/tickets/classify": "classify",
    }

    operation = routes.get(request.url.path)
    client = getattr(request.app.state, "langfuse", None)

    if operation is None or client is None:
        return await call_next(request)

    request_id = uuid4().hex

    with trace_request(
        client=client,
        request_id=request_id,
        session_id=request_id,
        user_id="anonymous",
        name=f"shopsense-api-{operation}",
        trace_name=f"ShopSense API {operation}",
        tags=("shopsense", "m7", "api"),
    ) as observation:
        response = await call_next(request)

        observation.update(
            metadata={
                "request_id": request_id,
                "http_status": response.status_code,
            },
        )

        if response.status_code >= 500:
            observation.update(level="ERROR")

        logger.info(
            "api_request_completed operation=%s status=%s",
            operation,
            response.status_code,
        )

        response.headers["X-Request-ID"] = request_id

        return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/tickets/classify", response_model=SupportTicket)
def classify(request: ClassifyTicketRequest) -> SupportTicket:
    try:
        settings = Settings()
    except ValidationError as error:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "service_not_configured",
                "message": "The classification service is not configured correctly.",
            },
        ) from error

    try:
        with trace_workflow_node("classify_ticket"):
            return classify_ticket(
                message=request.message,
                settings=settings,
            )
    except CustomerInputRejected as error:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "prompt_injection_detected",
                "reason": error.reason,
                "disposition": "refused",
            },
        ) from error
    except (ValidationError, EmptyModelResponseError) as error:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "invalid_model_output",
                "message": "The model returned an invalid ticket.",
            },
        ) from error
    except CircuitBreakerOpenError as error:
        record_fallback("model_circuit_open", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_circuit_open",
                "message": "AI support is temporarily unavailable.",
                "used_fallback": True,
            },
        ) from error

    except APIConnectionError as error:
        record_fallback("model_connection_failed", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_connection_failed",
                "message": "The AI provider could not be reached.",
                "used_fallback": True,
            },
        ) from error

    except ServiceUnavailableError as error:
        record_fallback("model_unavailable", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_unavailable",
                "used_fallback": True,
                "message": "The AI provider is temporarily unavailable.",
            },
        ) from error
    except RateLimitError as error:
        record_fallback("model_rate_limited", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_rate_limited",
                "used_fallback": True,
                "message": "The model provider is temporarily unavailable.",
            },
        ) from error
    except Timeout as error:
        record_fallback("model_timeout", boundary="api")
        raise HTTPException(
            status_code=504,
            detail={
                "code": "model_timeout",
                "used_fallback": True,
                "message": "The model did not respond in time.",
            },
        ) from error


# Reuse the path created by the existing M4 build_index.py.
# A persistent, configurable path belongs in the deployment step.
POLICY_INDEX_PATH = Path(gettempdir()) / "shopsense-m4-qdrant-demo"


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, http_request: Request) -> ChatResponse:
    """Serve policy chat and allow tracking when a trusted UI supplies it."""
    with learning_step("request_validated"):
        pass
    try:
        settings = Settings()
    except ValidationError as error:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "service_not_configured",
                "message": "AI service configuration is unavailable.",
            },
        ) from error

    def policy_answerer(question: str) -> dict:
        if not POLICY_INDEX_PATH.is_dir():
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "policy_index_unavailable",
                    "message": "The policy index has not been built.",
                },
            )

        with closing(
            QdrantClient(path=str(POLICY_INDEX_PATH))
        ) as client:
            if not client.collection_exists(POLICY_COLLECTION):
                raise HTTPException(
                    status_code=503,
                    detail={
                        "code": "policy_index_unavailable",
                        "message": "The policy collection is missing.",
                    },
                )

            return answer_policy_question(
                question,
                client,
                settings,
            )

    try:
        graph = build_chat_graph(
            settings=settings,
            policy_answerer=policy_answerer,
        )
        state = graph.invoke({"message": request.message})
        status = state.get("status")

        if status == "prompt_injection_detected":
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "prompt_injection_detected",
                    "reason": state.get("blocked_rule"),
                    "disposition": "refused",
                },
            )

        if status == "authentication_required":
            track_order = getattr(http_request.state, "demo_track_order", None)
            if track_order is not None:
                if state.get("issue_type") not in {"track_order", "delivery_delay"}:
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "code": "demo_action_unavailable",
                            "message": (
                                "You are signed in to the demo account. It can track sample "
                                "orders. Refunds, replacements, and other account actions "
                                "require full customer support."
                            ),
                        },
                    )
                order_id = state.get("order_id")
                if order_id is None or order_id.casefold() not in request.message.casefold():
                    order_id = None
                return ChatResponse(
                    route="tracking", status="answered",
                    answer=track_order(order_id), citations=[],
                )
            raise HTTPException(
                status_code=401,
                detail={
                    "code": "authentication_required",
                    "message": (
                        "Authenticated support is required. "
                        "No business action was performed."
                    ),
                },
            )

        if status not in ("answered", "human_review_required"):
            raise ValueError("Unexpected chat workflow status.")

        result = state.get("result")
        if not isinstance(result, dict):
            raise ValueError("Invalid chat workflow result.")

        if "guardrail" in result:
            guardrail = result["guardrail"]
            if (
                isinstance(guardrail, dict)
                and guardrail.get("code") == "retrieved_evidence_rejected"
            ):
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "retrieved_evidence_rejected",
                        "disposition": "refused",
                    },
                )
            raise ValueError("Invalid policy evidence status.")

        return ChatResponse.model_validate({
            "route": state.get("route"),
            "status": status,
            "answer": result.get("answer"),
            "citations": result.get("citations"),
        })

    except HTTPException:
        raise
    except BadRequestError as error:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "model_request_rejected",
                "message": "The AI provider could not process the request.",
            },
        ) from error
    except (ValidationError, EmptyModelResponseError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail={
                "code": "invalid_model_output",
                "message": "The AI workflow returned invalid data.",
            },
        ) from error

    except CircuitBreakerOpenError as error:
        record_fallback("model_circuit_open", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_circuit_open",
                "message": "AI support is temporarily unavailable.",
                "used_fallback": True,
            },
        ) from error

    except APIConnectionError as error:
        record_fallback("model_connection_failed", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_connection_failed",
                "message": "The AI provider could not be reached.",
                "used_fallback": True,
            },
        ) from error

    except ServiceUnavailableError as error:
        record_fallback("model_unavailable", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_unavailable",
                "used_fallback": True,
                "message": "The AI provider is temporarily unavailable.",
            },
        ) from error
    except RateLimitError as error:
        record_fallback("model_rate_limited", boundary="api")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_rate_limited",
                "used_fallback": True,
                "message": "The AI provider is temporarily unavailable.",
            },
        ) from error
    except Timeout as error:
        record_fallback("model_timeout", boundary="api")
        raise HTTPException(
            status_code=504,
            detail={
                "code": "model_timeout",
                "used_fallback": True,
                "message": "The AI provider did not respond in time.",
            },
        ) from error
