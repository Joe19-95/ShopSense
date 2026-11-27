import os
from contextlib import contextmanager
from collections.abc import Iterator

from langfuse import Langfuse, get_client, propagate_attributes
from langfuse.types import (
    MaskOtelSpansParams,
    MaskOtelSpansResult,
    OtelSpanPatch,
)
from langfuse.langchain import CallbackHandler

from capstone.settings import Settings
from capstone.observability.learning import learning_step


TRACE_IO_ATTRIBUTES = (
    "langfuse.observation.input",
    "langfuse.observation.output",
    "input.value",
    "output.value",
    "gen_ai.prompt",
    "gen_ai.completion",
    "mlflow.spanInputs",
    "mlflow.spanOutputs",
)


def mask_trace_io(
    *,
    params: MaskOtelSpansParams,
) -> MaskOtelSpansResult:
    """Remove request/response payloads before traces leave ShopSense."""

    patches = {}

    for identifier, span in params.spans.items():
        attributes_to_remove = tuple(
            key
            for key in TRACE_IO_ATTRIBUTES
            if key in span.attributes
        )

        status_key = "langfuse.observation.status_message"
        status = span.attributes.get(status_key)

        replacements = {}

        if status:
            replacements[status_key] = (
                "paused_for_approval"
                if str(status).startswith("(Interrupt(")
                else "details_redacted"
            )

        if attributes_to_remove or replacements:
            patches[identifier] = OtelSpanPatch(
                delete_attributes=attributes_to_remove,
                set_attributes=replacements,
            )

    return MaskOtelSpansResult(
        span_patches=patches,
    )


def should_export_safe_span(span) -> bool:
    """Reject observations containing unreviewed exception data."""
    scope = span.instrumentation_scope

    if scope is None or scope.name != "langfuse-sdk":
        return False

    if span.events:
        return False

    if span.status and span.status.description:
        return False

    return True


def build_langfuse_client(settings: Settings) -> Langfuse | None:
    """Create Langfuse only when tracing credentials are configured."""

    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key

    if public_key is None or secret_key is None:
        return None

    os.environ["LANGFUSE_PUBLIC_KEY"] = public_key.get_secret_value()
    os.environ["LANGFUSE_SECRET_KEY"] = secret_key.get_secret_value()
    os.environ["LANGFUSE_BASE_URL"] = settings.langfuse_base_url

    return Langfuse(
        public_key=public_key.get_secret_value(),
        secret_key=secret_key.get_secret_value(),
        base_url=settings.langfuse_base_url,
        mask_otel_spans=mask_trace_io,
        should_export_span=should_export_safe_span,
    )


def build_langfuse_handler(
    client: Langfuse | None,
) -> CallbackHandler | None:
    """Create the callback that listens to LangGraph execution events."""

    if client is None:
        return None

    return CallbackHandler()


@contextmanager
def trace_llm_generation(
    model: str,
    max_tokens: int,
    *,
    operation: str = "generate_text",
) -> Iterator[object]:
    """Trace one LLM call without storing prompt or response content."""

    client = get_client()

    with learning_step("model"), client.start_as_current_observation(
        name=f"llm.{operation}",
        as_type="generation",
        model=model,
        model_parameters={
            "max_tokens": max_tokens,
        },
    ) as observation:
        yield observation


@contextmanager
def trace_mcp_tool(name: str) -> Iterator[object]:
    """Trace one MCP tool call without recording customer payloads."""

    client = get_client()

    with client.start_as_current_observation(
        name=f"mcp.{name}",
        as_type="tool",
        metadata={
            "protocol": "mcp",
            "tool_name": name,
        },
    ) as observation:
        yield observation


@contextmanager
def trace_mcp_read(name: str) -> Iterator[object]:
    """Trace MCP prompt and resource operations without payloads."""
    client = get_client()

    with client.start_as_current_observation(
        name=f"mcp.{name}",
        as_type="span",
        metadata={"protocol": "mcp", "operation": name},
    ) as observation:
        yield observation


@contextmanager
def trace_workflow_node(name: str) -> Iterator[object]:
    """Create an active span for one ShopSense workflow node."""

    client = get_client()

    with learning_step(name), client.start_as_current_observation(
        name=f"node.{name}",
        as_type="span",
        metadata={
            "component": "langgraph",
            "node": name,
        },
    ) as observation:
        yield observation


@contextmanager
def trace_request(
    *,
    client: Langfuse | None,
    request_id: str,
    session_id: str,
    user_id: str,
    name: str = "shopsense-refund-request",
    trace_name: str = "ShopSense Refund Workflow",
    tags: tuple[str, ...] = ("shopsense", "m7", "refund"),
) -> Iterator[object | None]:
    """Create the root observation for one ShopSense request."""

    if client is None:
        yield None
        return

    with client.start_as_current_observation(
        name=name,
        as_type="span",
        metadata={
            "request_id": request_id,
            "session_id": session_id,
            "user_id": user_id,
        },
    ) as observation:
        with propagate_attributes(
            trace_name=trace_name,
            user_id=user_id,
            session_id=session_id,
            tags=list(tags),
            metadata={"request_id": request_id},
        ):
            yield observation
