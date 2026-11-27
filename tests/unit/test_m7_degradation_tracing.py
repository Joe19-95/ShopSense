from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from litellm.exceptions import ServiceUnavailableError

from capstone.llm import reliability
from capstone.observability import degradation
from capstone.reliability import retries
from capstone.reliability.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerOpenError,
)


@pytest.mark.parametrize(
    "scenario",
    ["recovery", "exhausted", "open"],
)
def test_model_degradation_metadata(monkeypatch, scenario):
    updates = []
    calls = []

    @contextmanager
    def fake_span(**kwargs):
        yield SimpleNamespace(
            update=lambda **data: updates.append(data)
        )

    monkeypatch.setattr(
        degradation,
        "get_client",
        lambda: SimpleNamespace(
            start_as_current_observation=fake_span
        ),
    )

    monkeypatch.setattr(
        retries, "sleep", lambda delay: None
    )

    breaker = CircuitBreaker(failure_threshold=1)

    if scenario == "open":
        breaker.record_failure()

    monkeypatch.setattr(
        reliability, "_BREAKERS", {"test": breaker}
    )

    def provider():
        calls.append(1)

        if scenario == "recovery" and len(calls) == 3:
            return "success"

        raise ServiceUnavailableError(
            message="PRIVATE_PROVIDER_DETAILS",
            model="test/model",
            llm_provider="test",
        )

    def invoke():
        return reliability.call_model(
            provider, dependency="test"
        )

    if scenario == "recovery":
        assert invoke() == "success"

    elif scenario == "exhausted":
        with pytest.raises(ServiceUnavailableError):
            invoke()

    else:
        with pytest.raises(CircuitBreakerOpenError):
            invoke()

    metadata = updates[-1]["metadata"]

    assert metadata["attempts"] == (
        0 if scenario == "open" else 3
    )

    assert metadata["retry_count"] == (
        0 if scenario == "open" else 2
    )

    assert metadata["breaker_state"] == (
        "closed" if scenario == "recovery" else "open"
    )

    assert metadata.get("fallback_required", False) == (
        scenario != "recovery"
    )

    assert "PRIVATE_PROVIDER_DETAILS" not in str(updates)
