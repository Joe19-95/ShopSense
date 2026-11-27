from capstone.schemas.intake import SupportTicket
import pytest
from pydantic import ValidationError


def test_ticket_accepts_explicitly_missing_order_id():
    ticket = SupportTicket(
        issue_type="refund_request",
        order_id=None,
        sentiment="frustrated",
        urgency="high",
    )

    assert ticket.order_id is None
    assert ticket.issue_type == "refund_request"
    
def test_ticket_rejects_invalid_sentiment():
    with pytest.raises(ValidationError) as caught:
        SupportTicket(
            issue_type="refund_request",
            order_id=None,
            sentiment="happy",
            urgency="high",
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("sentiment",)
    assert errors[0]["type"] == "literal_error"

def test_ticket_requires_order_id_field():
    with pytest.raises(ValidationError) as caught:
        SupportTicket(
            issue_type="refund_request",
            sentiment="frustrated",
            urgency="high",
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("order_id",)
    assert errors[0]["type"] == "missing"
    
    
def test_ticket_rejects_extra_fields():
    with pytest.raises(ValidationError) as caught:
        SupportTicket(
            issue_type="refund_request",
            order_id=None,
            sentiment="frustrated",
            urgency="high",
            refund_approved=True,
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("refund_approved",)
    assert errors[0]["type"] == "extra_forbidden"
    
def test_ticket_rejects_blank_order_id():
    with pytest.raises(ValidationError) as caught:
        SupportTicket(
            issue_type="refund_request",
            order_id="   ",
            sentiment="frustrated",
            urgency="high",
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("order_id",)
    assert errors[0]["type"] == "string_too_short"


def test_ticket_rejects_numeric_order_id():
    with pytest.raises(ValidationError) as caught:
        SupportTicket(
            issue_type="refund_request",
            order_id=123,
            sentiment="frustrated",
            urgency="high",
        )

    errors = caught.value.errors()

    assert errors[0]["loc"] == ("order_id",)
    assert errors[0]["type"] == "string_type"
    
def test_ticket_validates_json_response():
    response_text = """
    {
        "issue_type": "refund_request",
        "order_id": null,
        "sentiment": "frustrated",
        "urgency": "high"
    }
    """

    ticket = SupportTicket.model_validate_json(response_text)

    assert ticket.issue_type == "refund_request"
    assert ticket.order_id is None
    assert ticket.sentiment == "frustrated"
    assert ticket.urgency == "high"