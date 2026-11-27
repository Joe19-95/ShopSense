import pytest
from litellm.exceptions import ServiceUnavailableError

from capstone.llm import reliability
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
)


@pytest.mark.parametrize("recovers", [True, False])
def test_model_breaker_recovery(monkeypatch, recovers):
    clock = [0.0]
    calls = []

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout_seconds=30,
        clock=lambda: clock[0],
    )

    monkeypatch.setattr(
        reliability, "_BREAKERS", {"test": breaker}
    )
    monkeypatch.setattr(retries, "sleep", lambda delay: None)

    def provider():
        calls.append(breaker.state)

        if clock[0] >= 30 and recovers:
            return "success"

        raise ServiceUnavailableError(
            message="Simulated outage",
            model="test/model",
            llm_provider="test",
        )

    for _ in range(3):
        with pytest.raises(ServiceUnavailableError):
            reliability.call_model(
                provider, dependency="test"
            )

    assert len(calls) == 9
    assert breaker.state == CircuitState.OPEN

    with pytest.raises(CircuitBreakerOpenError):
        reliability.call_model(provider, dependency="test")

    assert len(calls) == 9

    clock[0] = 30

    if recovers:
        assert reliability.call_model(
            provider, dependency="test"
        ) == "success"

        assert breaker.state == CircuitState.CLOSED

    else:
        with pytest.raises(ServiceUnavailableError):
            reliability.call_model(
                provider, dependency="test"
            )

        assert breaker.state == CircuitState.OPEN

    assert len(calls) == 10
    assert calls[-1] == CircuitState.HALF_OPEN
