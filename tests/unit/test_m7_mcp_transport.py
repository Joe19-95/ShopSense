import asyncio
import sys

from mcp import StdioServerParameters
from mcp.shared.exceptions import McpError
from mcp.types import ErrorData, CONNECTION_CLOSED, INVALID_PARAMS

from capstone.mcp import client
from capstone.reliability.circuit_breaker import CircuitBreaker


def test_nested_connection_failure_is_transient():
    error = ExceptionGroup(
        "outer",
        [
            ExceptionGroup(
                "inner",
                [
                    McpError(ErrorData(
                        code=CONNECTION_CLOSED,
                        message="Connection closed",
                    ))
                ],
            )
        ],
    )

    assert client.is_transient_transport_error(error)


def test_permanent_mcp_error_is_not_transient():
    error = McpError(ErrorData(
        code=INVALID_PARAMS,
        message="Invalid parameters",
    ))

    assert not client.is_transient_transport_error(error)


def test_mixed_exception_group_is_not_transient():
    error = ExceptionGroup(
        "mixed failures",
        [
            ConnectionError("Connection closed"),
            ValueError("Invalid request"),
        ],
    )

    assert not client.is_transient_transport_error(error)


def test_real_mcp_process_crash_uses_order_fallback(monkeypatch):
    calls = []

    def crashing_process(**kwargs):
        calls.append(1)

        return StdioServerParameters(
            command=sys.executable,
            args=["-c", "raise SystemExit(1)"],
        )

    monkeypatch.setattr(
        client, "StdioServerParameters", crashing_process
    )

    monkeypatch.setattr(
        client, "_ORDER_BREAKER", CircuitBreaker()
    )

    result = asyncio.run(
        client.get_order_over_mcp(
            "ORDER-TEST", "CUSTOMER-TEST"
        )
    )

    assert result["status"] == "service_unavailable"
    assert result["used_fallback"] is True
    assert len(calls) == 3
