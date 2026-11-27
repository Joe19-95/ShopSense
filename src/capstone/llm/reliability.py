from capstone.observability.degradation import trace_dependency
from collections.abc import Callable
from threading import Lock
from typing import TypeVar

from litellm.exceptions import (
    APIConnectionError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)

from capstone.reliability.retries import retry_transient_sync
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
)


T = TypeVar("T")

LLM_TRANSIENT_ERRORS = (
    APIConnectionError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)

_BREAKERS: dict[str, CircuitBreaker] = {}
_BREAKER_LOCK = Lock()


def _call_model(
    operation: Callable[[], T],
    *,
    dependency: str,
) -> T:
    with _BREAKER_LOCK:
        if dependency not in _BREAKERS:
            _BREAKERS[dependency] = CircuitBreaker(
                failure_threshold=3,
                recovery_timeout_seconds=30.0,
            )

        breaker = _BREAKERS[dependency]

        if breaker.state == CircuitState.HALF_OPEN:
            raise CircuitBreakerOpenError(
                "Model recovery probe is in progress."
            )

        breaker.before_call()
        is_probe = breaker.state == CircuitState.HALF_OPEN

    try:
        result = retry_transient_sync(
            operation,
            transient_errors=LLM_TRANSIENT_ERRORS,
            max_attempts=1 if is_probe else 3,
            base_delay_seconds=1.0,
        )

    except LLM_TRANSIENT_ERRORS:
        with _BREAKER_LOCK:
            if is_probe or breaker.state == CircuitState.CLOSED:
                breaker.record_failure()
        raise

    except Exception:
        with _BREAKER_LOCK:
            if is_probe:
                breaker.record_success()
        raise

    with _BREAKER_LOCK:
        if is_probe or breaker.state == CircuitState.CLOSED:
            breaker.record_success()

    return result



def call_model(
    operation: Callable[[], T],
    *,
    dependency: str,
) -> T:
    with trace_dependency(
        "reliability.llm",
        dependency=dependency,
    ) as details:

        def counted_operation():
            details["attempts"] += 1
            details["retry_count"] = max(
                0, details["attempts"] - 1
            )
            return operation()

        try:
            return _call_model(
                counted_operation,
                dependency=dependency,
            )

        except (*LLM_TRANSIENT_ERRORS, CircuitBreakerOpenError):
            details["fallback_required"] = True
            raise

        finally:
            with _BREAKER_LOCK:
                breaker = _BREAKERS.get(dependency)
                if breaker is not None:
                    details["breaker_state"] = breaker.state.value
