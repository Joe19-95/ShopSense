import pytest

from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_m7_breaker_opens_after_failure_threshold():
    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    assert breaker.state == CircuitState.CLOSED

    breaker.record_failure()
    breaker.record_failure()

    assert breaker.state == CircuitState.CLOSED

    breaker.record_failure()

    assert breaker.state == CircuitState.OPEN

    with pytest.raises(CircuitBreakerOpenError):
        breaker.before_call()


def test_m7_breaker_half_open_then_closes_on_success():
    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    breaker.record_failure()

    assert breaker.state == CircuitState.OPEN

    clock.advance(10)

    breaker.before_call()

    assert breaker.state == CircuitState.HALF_OPEN

    breaker.record_success()

    assert breaker.state == CircuitState.CLOSED


def test_m7_half_open_failure_reopens_breaker():
    clock = FakeClock()

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout_seconds=10,
        clock=clock,
    )

    breaker.record_failure()

    clock.advance(10)

    breaker.before_call()

    assert breaker.state == CircuitState.HALF_OPEN

    breaker.record_failure()

    assert breaker.state == CircuitState.OPEN
