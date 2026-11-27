import time
from collections.abc import Callable
from enum import Enum

from capstone.observability.logging import get_logger


logger = get_logger(__name__)


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreakerOpenError(RuntimeError):
    """The dependency is temporarily blocked by the breaker."""


class CircuitBreaker:
    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_timeout_seconds: float = 5.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        if failure_threshold < 1:
            raise ValueError(
                "failure_threshold must be at least 1."
            )

        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = (
            recovery_timeout_seconds
        )
        self._clock = clock

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at: float | None = None

    def before_call(self) -> None:
        """Check whether a dependency call is currently allowed."""

        if self.state != CircuitState.OPEN:
            return

        assert self.opened_at is not None

        elapsed = self._clock() - self.opened_at

        if elapsed >= self.recovery_timeout_seconds:
            self.state = CircuitState.HALF_OPEN

            logger.info(
                "circuit_breaker_half_open"
            )

            return

        raise CircuitBreakerOpenError(
            "Circuit breaker is open."
        )

    def record_success(self) -> None:
        """A successful dependency call closes the breaker."""

        was_degraded = (
            self.state != CircuitState.CLOSED
            or self.failure_count > 0
        )

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at = None

        if was_degraded:
            logger.info(
                "circuit_breaker_closed"
            )

    def record_failure(self) -> None:
        """Record one failed dependency request."""

        if self.state == CircuitState.HALF_OPEN:
            self._open()
            return

        self.failure_count += 1

        if self.failure_count >= self.failure_threshold:
            self._open()

    def _open(self) -> None:
        self.state = CircuitState.OPEN
        self.opened_at = self._clock()

        logger.warning(
            "circuit_breaker_open "
            "failure_count=%s",
            self.failure_count,
        )
