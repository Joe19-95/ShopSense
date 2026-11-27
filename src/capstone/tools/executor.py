from pydantic import ValidationError

from capstone.schemas.tools import GetOrderArguments
from capstone.tools.lookups import get_order, get_shipments
from capstone.tools.refund_checks import check_order_ownership

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import sqlite3
from capstone.memory.long_term import load_refund_review_event,save_resolution_preference
from capstone.memory.procedures import load_procedure_catalog
from capstone.schemas.tools import RefundReviewEventArguments,SetResolutionPreferenceArguments,GetProcedureArguments
from capstone.tools.actions import (
    request_damaged_refund,
    get_replacement_history,
    estimate_damaged_refund,
    request_replacement,
    
)


@dataclass(frozen=True)
class RefundRequestContext:
    order_ref: str
    authenticated_customer_ref: str
    delivered_on: date
    reported_on: date
    photo_verified: bool
    request_id: str
    db_path: Path
    session_id: str | None = None


@dataclass(frozen=True)
class ReplacementRequestContext:
    order_ref: str
    authenticated_customer_ref: str
    request_id: str
    db_path: Path


# def execute_tool(name: str, arguments_json: str) -> dict:
#     if name not in ("get_order", "get_shipments"):
def execute_tool(
    name: str,
    arguments_json: str,
    *,
    refund_context: RefundRequestContext | None = None,
    authenticated_customer_ref: str | None = None,
    replacement_context: ReplacementRequestContext | None = None,
    replacement_db_path: Path | None = None,
    refund_review_db_path: Path | None = None,
    session_id: str | None = None,
    customer_memory_db_path: Path | None = None,
    procedure_catalog_path: Path | None = None,
) -> dict:
    if name == "get_procedure":
        if procedure_catalog_path is None:
            return {"ok": False, "error": {"code": "procedure_catalog_required"}}

        try:
            arguments = GetProcedureArguments.model_validate_json(arguments_json)
        except ValidationError:
            return {"ok": False, "error": {"code": "invalid_tool_arguments"}}

        try:
            catalog = load_procedure_catalog(procedure_catalog_path)
        except (OSError, ValueError):
            return {"ok": False, "error": {"code": "procedure_catalog_unavailable"}}

        procedure = catalog.get(arguments.procedure_id)
        if procedure is None:
            return {"ok": False, "error": {"code": "procedure_not_found"}}

        return {"ok": True, "data": procedure.model_dump(mode="json")}
    if name == "set_resolution_preference":
        if not authenticated_customer_ref or customer_memory_db_path is None:
            return {
                "ok": False,
                "error": {"code": "customer_memory_context_required"},
            }

        try:
            arguments = SetResolutionPreferenceArguments.model_validate_json(
                arguments_json
            )
        except ValidationError:
            return {
                "ok": False,
                "error": {"code": "invalid_tool_arguments"},
            }

        try:
            save_resolution_preference(
                customer_memory_db_path,
                authenticated_customer_ref=authenticated_customer_ref,
                preference=arguments.preference,
            )
        except sqlite3.Error:
            return {
                "ok": False,
                "error": {"code": "resolution_preference_save_error"},
            }

        return {"ok": True, "data": {"preference": arguments.preference}}
    if name == "get_refund_review_event":
        if not authenticated_customer_ref or refund_review_db_path is None:
            return {
                "ok": False,
                "error": {"code": "refund_review_context_required"},
            }

        try:
            arguments = RefundReviewEventArguments.model_validate_json(arguments_json)
        except ValidationError:
            return {
                "ok": False,
                "error": {"code": "invalid_tool_arguments"},
            }

        try:
            event = load_refund_review_event(
                refund_review_db_path,
                authenticated_customer_ref=authenticated_customer_ref,
                case_id=arguments.case_id,
            )
        except sqlite3.Error:
            return {
                "ok": False,
                "error": {"code": "refund_review_lookup_error"},
            }

        return {"ok": True, "data": event}
    if name not in (
        "get_order",
        "get_shipments",
        "request_replacement",
        "request_damaged_refund",
        "get_replacement_history",
        "estimate_damaged_refund",
        "get_refund_review_event",
    ):
        return {
            "ok": False,
            "error": {
                "code": "unknown_tool",
                "message": "The requested tool is not supported.",
            },
        }

    try:
        arguments = GetOrderArguments.model_validate_json(arguments_json)
    except ValidationError:
        return {
            "ok": False,
            "error": {
                "code": "invalid_arguments",
                "message": "Provide exactly one nonblank string: order_ref.",
            },
        }

    if name in ("get_order", "get_shipments"):
        if (
            not isinstance(authenticated_customer_ref, str)
            or not authenticated_customer_ref.strip()
        ):
            return {
                "ok": False,
                "error": {
                    "code": "authentication_required",
                    "message": "Sign in to access order information.",
                },
            }

        order = get_order(arguments.order_ref)

        if order is not None:
            try:
                ownership = check_order_ownership(
                    order.get("customer_ref"),
                    authenticated_customer_ref,
                )
                authorized = (
                    ownership["status"] == "ownership_verified"
                )
            except ValueError:
                authorized = False
        else:
            authorized = False

        if not authorized:
            return {
                "ok": False,
                "error": {
                    "code": "order_not_found",
                    "message": "No matching order was found.",
                },
            }

        if name == "get_shipments":
            return {
                "ok": True,
                "data": get_shipments(arguments.order_ref),
            }

        return {"ok": True, "data": order}

    if name == "request_damaged_refund":
        if refund_context is None or arguments.order_ref != refund_context.order_ref:
            return {
                "ok": False,
                "error": {
                    "code": "refund_context_required",
                    "message": "Refund request context is required for this order.",
                },
            }

        result = request_damaged_refund(
            order_ref=arguments.order_ref,
            authenticated_customer_ref=refund_context.authenticated_customer_ref,
            delivered_on=refund_context.delivered_on,
            reported_on=refund_context.reported_on,
            photo_verified=refund_context.photo_verified,
            db_path=refund_context.db_path,
            request_id=refund_context.request_id,
            session_id=refund_context.session_id,
        )

        if result["status"] in {"request_id_conflict", "review_case_error"}:
            return {
                "ok": False,
                "error": {
                    "code": result["status"],
                    "message": result["message"],
                },
            }

        return {"ok": True, "data": result}

    if name == "get_replacement_history":
        if not authenticated_customer_ref:
            return {
                "ok": False,
                "error": {
                    "code": "authentication_required",
                    "message": "Sign in to view replacement history.",
                },
            }

        # result = get_replacement_history(
        #     order_ref=arguments.order_ref,
        #     authenticated_customer_ref=authenticated_customer_ref,
        # )

        result = get_replacement_history(
            order_ref=arguments.order_ref,
            authenticated_customer_ref=authenticated_customer_ref,
            db_path=replacement_db_path,
        )

        if result["status"] != "replacement_history_retrieved":
            return {
                "ok": False,
                "error": {
                    "code": result["status"],
                    "message": result["message"],
                },
            }

        return {"ok": True, "data": result}

    if name == "estimate_damaged_refund":
        if not authenticated_customer_ref:
            return {
                "ok": False,
                "error": {
                    "code": "authentication_required",
                    "message": "Sign in to get a refund estimate.",
                },
            }

        result = estimate_damaged_refund(
            order_ref=arguments.order_ref,
            authenticated_customer_ref=authenticated_customer_ref,
        )

        if result["status"] != "estimate_calculated":
            return {
                "ok": False,
                "error": {
                    "code": result["status"],
                    "message": result["message"],
                },
            }

        return {"ok": True, "data": result}

    if name == "request_replacement":
        if (
            replacement_context is None
            or arguments.order_ref != replacement_context.order_ref
        ):
            return {
                "ok": False,
                "error": {
                    "code": "replacement_context_required",
                    "message": "Replacement request context is required for this order.",
                },
            }

        result = request_replacement(
            order_ref=arguments.order_ref,
            authenticated_customer_ref=replacement_context.authenticated_customer_ref,
            request_id=replacement_context.request_id,
            db_path=replacement_context.db_path,
        )

        if result["status"] != "requested":
            return {
                "ok": False,
                "error": {
                    "code": result["status"],
                    "message": result["message"],
                },
            }

        return {"ok": True, "data": result}

    return {
        "ok": False,
        "error": {"code": "unknown_tool"},
    }
