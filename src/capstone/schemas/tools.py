from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from datetime import date
from pathlib import Path

from capstone.tools.actions import RefundApproval
from typing_extensions import TypedDict


class GetOrderArguments(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    order_ref: str = Field(
        min_length=1,
        description="The exact order reference supplied by the customer.",
    )


class RefundReviewEventArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    case_id: int = Field(ge=1, le=2**63 - 1)


class SetResolutionPreferenceArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    preference: Literal["refund", "replacement"]

class GetProcedureArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    procedure_id: str = Field(min_length=1)


class RefundExecution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_ref: str
    authenticated_customer_ref: str
    delivered_on: date
    reported_on: date
    photo_verified: bool
    db_path: Path
    request_id: str
    approval: RefundApproval | None = None


class ShipmentTracking(TypedDict):
    tracking_id: str | None
    last_scan: str | None


class ShipmentLookup(TypedDict):
    status: Literal["ok", "order_not_found"]
    shipments: list[ShipmentTracking]
