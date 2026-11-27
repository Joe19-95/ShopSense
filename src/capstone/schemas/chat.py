from capstone.settings import MAX_CUSTOMER_MESSAGE_LENGTH
"""M8 HTTP request and response validation."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )
    message: str = Field(min_length=1, max_length=MAX_CUSTOMER_MESSAGE_LENGTH)


class PolicyCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str = Field(min_length=1)
    section: str | None = None
    page_number: int | None = None


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    route: Literal["policy", "review", "tracking"]
    status: Literal["answered", "human_review_required"]
    answer: str = Field(min_length=1)
    citations: list[PolicyCitation]
