from unittest.mock import patch
from capstone.schemas.intake import SupportTicket
import pytest
from pydantic import ValidationError
from capstone.agents.intake_agent import classify_ticket
from capstone.settings import Settings


def test_blank_message_does_not_call_model():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    with patch(
        "capstone.agents.intake_agent.generate_text"
    ) as mock_generate:
        with pytest.raises(
            ValueError,
            match="Customer message cannot be blank",
        ):
            classify_ticket(message="   ", settings=settings)

        mock_generate.assert_not_called()


def test_classifier_returns_validated_ticket():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    fake_response = """
    {
        "issue_type": "track_order",
        "order_id": "KW-O-000950",
        "sentiment": "calm",
        "urgency": "low"
    }
    """

    with patch(
        "capstone.agents.intake_agent.generate_text",
        return_value=fake_response,
    ) as mock_generate:
        ticket = classify_ticket(
            message="Where is my order KW-O-000950?",
            settings=settings,
        )

        mock_generate.assert_called_once()

    assert isinstance(ticket, SupportTicket)
    assert ticket.issue_type == "track_order"
    assert ticket.order_id == "KW-O-000950"
    assert ticket.sentiment == "calm"
    assert ticket.urgency == "low"
    
    
def test_classifier_rejects_malformed_json():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    with patch(
        "capstone.agents.intake_agent.generate_text",
        return_value="This is not JSON.",
    ) as mock_generate:
        with pytest.raises(ValidationError) as caught:
            classify_ticket(
                message="Where is my order?",
                settings=settings,
            )

        mock_generate.assert_called_once()

    assert caught.value.errors()[0]["type"] == "json_invalid"