import pytest
from fastapi.testclient import TestClient
from litellm.exceptions import ServiceUnavailableError

from capstone.api import main as api
from capstone.llm import client, reliability
from capstone.reliability import retries
from capstone.settings import Settings


@pytest.mark.parametrize(
    "endpoint",
    ["/chat", "/api/v1/tickets/classify"],
)
def test_provider_outage_uses_safe_fallback(
    monkeypatch, endpoint
):
    calls = []

    settings = Settings(
        _env_file=None,
        llm_model="gemini/test-model",
        llm_api_key="test-key",
    )

    monkeypatch.setattr(api, "Settings", lambda: settings)
    monkeypatch.setattr(
        api, "build_langfuse_client", lambda settings: None
    )

    monkeypatch.setattr(reliability, "_BREAKERS", {})
    monkeypatch.setattr(retries, "sleep", lambda delay: None)

    def unavailable_provider(**kwargs):
        calls.append(1)

        raise ServiceUnavailableError(
            message="PRIVATE_PROVIDER_DETAILS",
            model="gemini/test-model",
            llm_provider="gemini",
        )

    monkeypatch.setattr(
        client, "completion", unavailable_provider
    )

    with TestClient(api.app) as test_client:
        for _ in range(3):
            response = test_client.post(
                endpoint,
                json={"message": "Please track my order."},
            )

            assert response.status_code == 503
            detail = response.json()["detail"]

            assert detail["code"] == "model_unavailable"
            assert detail["used_fallback"] is True
            assert "PRIVATE_PROVIDER_DETAILS" not in response.text

        assert len(calls) == 9

        response = test_client.post(
            endpoint,
            json={"message": "Please track my order."},
        )

        assert response.status_code == 503
        assert response.json()["detail"]["code"] == (
            "model_circuit_open"
        )
        assert response.json()["detail"]["used_fallback"] is True

        # The open breaker prevented another provider call.
        assert len(calls) == 9
