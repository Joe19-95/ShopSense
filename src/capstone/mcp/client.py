from capstone.observability.degradation import trace_dependency
from mcp.shared.exceptions import McpError
from mcp.types import CONNECTION_CLOSED

from capstone.mcp.reliability import protect_mcp_operation
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from anyio import fail_after
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextResourceContents, TextContent
from pydantic import AnyUrl

from capstone.mcp.resources import GROCERY_POLICY_URI, PolicyResource
from capstone.observability.tracing import trace_mcp_tool, trace_mcp_read
from capstone.reliability.retries import retry_transient
from capstone.reliability.retries import TRANSIENT_ERRORS
from capstone.reliability.fallbacks import order_lookup_fallback
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
)

from capstone.settings import PROJECT_ROOT
from capstone.schemas.tools import RefundExecution, ShipmentLookup


_ORDER_BREAKER = CircuitBreaker(
    failure_threshold=3,
    recovery_timeout_seconds=5.0,
)

async def get_order_over_mcp(
    order_ref: str,
    authenticated_customer_ref: str,
) -> dict:
    with trace_dependency("reliability.mcp", dependency="get_order") as details:
        try:
            try:
                _ORDER_BREAKER.before_call()

            except CircuitBreakerOpenError as error:
                details["used_fallback"] = True
                details["outcome"] = "fallback"
                return order_lookup_fallback(error)

            async def call_order_system() -> dict:
                details["attempts"] += 1
                details["retry_count"] = details["attempts"] - 1
                return await _call_tool(
                    "get_order",
                    {"order_ref": order_ref},
                    authenticated_customer_ref,
                )

            try:
                result = await retry_transient(
                    call_order_system,
                    max_attempts=3,
                    base_delay_seconds=0.25,
                )

            except TRANSIENT_ERRORS as error:
                _ORDER_BREAKER.record_failure()

                details["used_fallback"] = True

                details["outcome"] = "fallback"

                return order_lookup_fallback(error)

            _ORDER_BREAKER.record_success()

            return result
        finally:
            details["breaker_state"] = _ORDER_BREAKER.state.value

@protect_mcp_operation("get_shipments_over_mcp", read_only=True)
async def get_shipments_over_mcp(
    order_ref: str, *, authenticated_customer_ref: str
) -> ShipmentLookup:
    """Read saved shipment tracking for the application's known customer."""
    return await _call_tool(
        "get_shipments", {"order_ref": order_ref}, authenticated_customer_ref
    )


@protect_mcp_operation("execute_refund_over_mcp", read_only=False)
async def execute_refund_over_mcp(request: RefundExecution) -> dict[str, str | int]:
    """Start a private MCP server scoped to one refund operation."""
    return await _call_tool(
        "execute_refund",
        {},
        request.authenticated_customer_ref,
        refund_context=request.model_dump_json(),
    )


@protect_mcp_operation("read_grocery_policy_over_mcp", read_only=True)
async def read_grocery_policy_over_mcp(
    *, authenticated_customer_ref: str
) -> PolicyResource:
    """Read the published grocery policy excerpt through the MCP resource API."""
    uri = AnyUrl(GROCERY_POLICY_URI)
    with trace_mcp_read("read_resource"):
        async with _open_session(authenticated_customer_ref) as session:
            result = await session.read_resource(uri)

    if len(result.contents) != 1:
        raise RuntimeError("Expected one grocery policy resource.")
    content = result.contents[0]
    if not isinstance(content, TextResourceContents) or content.uri != uri:
        raise RuntimeError("Unexpected grocery policy resource.")
    return {"uri": str(content.uri), "text": content.text}


@protect_mcp_operation("get_policy_prompt_over_mcp", read_only=True)
async def get_policy_prompt_over_mcp(
    *, authenticated_customer_ref: str, stage: str
) -> str:
    """Retrieve a reusable policy question from the MCP server."""
    if stage not in {"initial", "revision"}:
        raise ValueError("Unsupported policy review stage.")

    with trace_mcp_read("get_prompt"):
        async with _open_session(authenticated_customer_ref) as session:
            result = await session.get_prompt(
                "refund_policy_question",
                arguments={"stage": stage},
            )

    if len(result.messages) != 1:
        raise RuntimeError("Expected one policy prompt message.")

    message = result.messages[0]

    if (
        message.role != "user"
        or not isinstance(message.content, TextContent)
        or not message.content.text.strip()
    ):
        raise RuntimeError("Invalid MCP policy prompt.")

    return message.content.text


async def _call_tool(
    name: str,
    arguments: dict[str, str],
    authenticated_customer_ref: str,
    *,
    refund_context: str | None = None,
) -> dict:
    with trace_mcp_tool(name) as observation:
        try:
            async with _open_session(
                authenticated_customer_ref,
                refund_context,
            ) as session:
                result = await session.call_tool(
                    name,
                    arguments,
                )

            if result.isError or result.structuredContent is None:
                raise RuntimeError(
                    f"ShopSense MCP tool failed: {name}."
                )

            output = result.structuredContent

            status = (
                output.get("status")
                if isinstance(output, dict)
                else None
            )

            observation.update(
                output={
                    "status": status or "ok",
                }
            )

            return output

        except Exception as error:
            observation.update(
                level="ERROR",
                status_message=type(error).__name__,
            )
            raise


def is_transient_transport_error(error: BaseException) -> bool:
    """Recognize transport failures, including nested exception groups."""

    if isinstance(error, BaseExceptionGroup):
        return all(
            is_transient_transport_error(child)
            for child in error.exceptions
        )

    if isinstance(error, McpError):
        return error.error.code == CONNECTION_CLOSED

    return isinstance(error, (TimeoutError, ConnectionError))


@asynccontextmanager
async def _open_session(
    authenticated_customer_ref: str, refund_context: str | None = None
) -> AsyncIterator[ClientSession]:
    env = {
        "PYTHONPATH": str(PROJECT_ROOT / "src"),
        "SHOPSENSE_MCP_CUSTOMER_REF": authenticated_customer_ref,
    }
    if refund_context is not None:
        env["SHOPSENSE_MCP_REFUND_CONTEXT"] = refund_context

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "capstone.mcp.server"],
        env=env,
    )

    try:
        with fail_after(15):
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session

    except Exception as error:
        if isinstance(error, (TimeoutError, ConnectionError)):
            raise

        if is_transient_transport_error(error):
            raise ConnectionError(
                "MCP transport connection failed."
            ) from error

        raise
