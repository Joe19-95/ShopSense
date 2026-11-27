from capstone.observability.degradation import trace_dependency
from functools import wraps
from threading import Lock

from capstone.reliability.retries import (
    retry_transient,
    TRANSIENT_ERRORS,
)
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
)


_BREAKERS = {}
_LOCK = Lock()


class MCPDependencyUnavailable(RuntimeError):
    """An MCP operation could not be completed reliably."""

    used_fallback = True


def protect_mcp_operation(name, *, read_only):
    def decorate(function):
        @wraps(function)
        async def wrapped(*args, **kwargs):
            with trace_dependency(
                "reliability.mcp", dependency=name,
            ) as details:
                async def counted_operation():
                    details["attempts"] += 1
                    details["retry_count"] = details["attempts"] - 1
                    return await function(*args, **kwargs)
                try:
                    with _LOCK:
                        if name not in _BREAKERS:
                            _BREAKERS[name] = CircuitBreaker(
                                failure_threshold=3,
                                recovery_timeout_seconds=5.0,
                            )

                        breaker = _BREAKERS[name]

                        try:
                            if breaker.state == CircuitState.HALF_OPEN:
                                raise CircuitBreakerOpenError(
                                    "Recovery probe already in progress."
                                )

                            breaker.before_call()

                        except CircuitBreakerOpenError as error:
                            raise MCPDependencyUnavailable(
                                f"{name}: circuit open"
                            ) from error

                        is_probe = breaker.state == CircuitState.HALF_OPEN

                    try:
                        result = await retry_transient(
                            counted_operation,
                            max_attempts=3 if read_only and not is_probe else 1,
                            base_delay_seconds=0.25,
                        )

                    except TRANSIENT_ERRORS as error:
                        with _LOCK:
                            if is_probe or breaker.state == CircuitState.CLOSED:
                                breaker.record_failure()

                        raise MCPDependencyUnavailable(
                            f"{name}: dependency unavailable"
                        ) from error

                    except Exception:
                        with _LOCK:
                            if is_probe:
                                breaker.record_success()
                        raise

                    with _LOCK:
                        if is_probe or breaker.state == CircuitState.CLOSED:
                            breaker.record_success()

                    return result
                except MCPDependencyUnavailable:
                    details["fallback_required"] = True
                    raise
                finally:
                    with _LOCK:
                        breaker = _BREAKERS.get(name)
                        if breaker is not None:
                            details["breaker_state"] = breaker.state.value

        return wrapped

    return decorate
