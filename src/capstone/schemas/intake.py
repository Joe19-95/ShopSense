from capstone.settings import MAX_CUSTOMER_MESSAGE_LENGTH
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


IssueType = Literal[
    "cancel_order",
    "complaint",
    "damaged_delivery",
    "delivery_delay",
    "missing_item",
    "payment_issue",
    "product_information",
    "refund_request",
    "return_request",
    "track_order",
    "warranty_claim",
    "wrong_item",
    "other",
]

Sentiment = Literal[
    "angry",
    "calm",
    "distressed",
    "frustrated",
    "unknown",
]

Urgency = Literal["low", "medium", "high", "critical"]


class SupportTicket(BaseModel):
    """Validated classification extracted from a customer message."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    issue_type: IssueType
    order_id: str | None = Field(
        min_length=1,
        description="Order reference explicitly present in the message, or null.",
    )
    sentiment: Sentiment
    urgency: Urgency
    
class ClassifyTicketRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    message: str = Field(
        min_length=1,
        max_length=MAX_CUSTOMER_MESSAGE_LENGTH,
    )