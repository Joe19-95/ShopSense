from unittest.mock import patch

from fastapi.testclient import TestClient
from litellm import RateLimitError, Timeout
from capstone.api.main import app
from capstone.settings import Settings
from pydantic import ValidationError
import pytest
from types import SimpleNamespace


def test_invalid_model_json_returns_502():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.agents.intake_agent.generate_text",
            return_value="This is not JSON.",
        ) as mock_generate,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "invalid_model_output"
    mock_generate.assert_called_once()

def test_blank_message_returns_422_without_classification():
    with patch(
        "capstone.api.main.classify_ticket"
    ) as mock_classify:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "   "},
            )

    assert response.status_code == 422
    mock_classify.assert_not_called()
    
def test_model_timeout_returns_504():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    timeout_error = Timeout(
        message="Simulated timeout",
        model="test/model",
        llm_provider="test",
    )

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.agents.intake_agent.generate_text",
            side_effect=timeout_error,
        ) as mock_generate,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 504
    assert response.json()["detail"]["code"] == "model_timeout"
    mock_generate.assert_called_once()

def test_model_rate_limit_returns_503():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    rate_limit_error = RateLimitError(
        message="Simulated provider rate limit",
        llm_provider="test",
        model="test/model",
    )

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.agents.intake_agent.generate_text",
            side_effect=rate_limit_error,
        ) as mock_generate,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "model_rate_limited"
    mock_generate.assert_called_once()
    

def test_invalid_configuration_returns_503():
    try:
        Settings(
            _env_file=None,
            llm_model="test/model",
            llm_api_key="test-key",
            llm_max_tokens=-1,
        )
    except ValidationError as error:
        configuration_error = error
    else:
        pytest.fail("Invalid settings unexpectedly passed validation.")

    with (
        patch(
            "capstone.api.main.Settings",
            side_effect=configuration_error,
        ),
        patch(
            "capstone.api.main.classify_ticket"
        ) as mock_classify,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "service_not_configured"
    mock_classify.assert_not_called()

def test_empty_model_response_returns_502():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    fake_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content="   ")
            )
        ]
    )

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.llm.client.completion",
            return_value=fake_response,
        ) as mock_completion,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "invalid_model_output"
    mock_completion.assert_called_once()

def test_missing_model_choices_returns_502():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    fake_response = SimpleNamespace(choices=[])

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.llm.client.completion",
            return_value=fake_response,
        ) as mock_completion,
    ):
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/tickets/classify",
                json={"message": "Where is my order?"},
            )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "invalid_model_output"
    mock_completion.assert_called_once()
    
def test_classify_returns_validated_ticket():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )
    model_output = """
    {
        "issue_type": "track_order",
        "order_id": "KW-O-000950",
        "sentiment": "calm",
        "urgency": "low"
    }
    """

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.agents.intake_agent.generate_text",
            return_value=model_output,
        ) as mock_generate,
        TestClient(app) as client,
    ):
        response = client.post(
            "/api/v1/tickets/classify",
            json={"message": "Where is my order KW-O-000950?"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "issue_type": "track_order",
        "order_id": "KW-O-000950",
        "sentiment": "calm",
        "urgency": "low",
    }
    mock_generate.assert_called_once()

def test_model_unavailable_returns_503():
    from litellm.exceptions import ServiceUnavailableError

    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    error = ServiceUnavailableError(
        message="Simulated provider outage PRIVATE_DETAILS",
        model="test/model",
        llm_provider="test",
    )

    with (
        patch("capstone.api.main.Settings", return_value=settings),
        patch(
            "capstone.agents.intake_agent.generate_text",
            side_effect=error,
        ),
        TestClient(app) as client,
    ):
        response = client.post(
            "/api/v1/tickets/classify",
            json={"message": "Where is my order?"},
        )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "model_unavailable"
    assert "PRIVATE_DETAILS" not in response.text
