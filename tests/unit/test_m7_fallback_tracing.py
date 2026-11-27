from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from litellm.exceptions import ServiceUnavailableError

from capstone.api import main as api
from capstone.observability import degradation
from capstone.workflows import graph, chat_graph
from capstone.settings import Settings


@pytest.fixture
def spans(monkeypatch):
    recorded = []

    @contextmanager
    def fake_span(name, **kwargs):
        yield SimpleNamespace(
            update=lambda **data: recorded.append((name, data))
        )

    monkeypatch.setattr(
        degradation,
        "get_client",
        lambda: SimpleNamespace(
            start_as_current_observation=fake_span
        ),
    )

    return recorded


@pytest.mark.parametrize(
    "endpoint",
    ["/chat", "/api/v1/tickets/classify"],
)
def test_api_fallback_is_traced(monkeypatch, spans, endpoint):
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    def unavailable(*args, **kwargs):
        raise ServiceUnavailableError(
            message="PRIVATE_PROVIDER_DETAILS",
            model="test/model",
            llm_provider="test",
        )

    monkeypatch.setattr(api, "Settings", lambda: settings)
    monkeypatch.setattr(
        api, "build_langfuse_client", lambda settings: None
    )
    monkeypatch.setattr(api, "classify_ticket", unavailable)
    monkeypatch.setattr(chat_graph, "classify_ticket", unavailable)

    with TestClient(api.app) as client:
        response = client.post(
            endpoint,
            json={"message": "Please track my order."},
        )

    assert response.status_code == 503
    assert response.json()["detail"]["used_fallback"] is True

    name, data = spans[-1]

    assert name == "reliability.fallback"

    metadata = data["metadata"]

    assert metadata["used_fallback"] is True
    assert metadata["boundary"] == "api"
    assert metadata["fallback_reason"] == "model_unavailable"
    assert metadata["outcome"] == "fallback"
    assert "PRIVATE_PROVIDER_DETAILS" not in str(spans)


def test_workflow_fallback_is_traced(spans):
    result = graph.dependency_fallback(
        "policy_evidence_unavailable"
    )

    assert result["next_step"] == "manual_review"

    name, data = spans[-1]

    assert name == "reliability.fallback"
    assert data["metadata"]["used_fallback"] is True
    assert data["metadata"]["boundary"] == "refund_workflow"
    assert data["metadata"]["outcome"] == "fallback"
