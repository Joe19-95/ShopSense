from capstone.schemas.tools import GetOrderArguments
from capstone.memory.procedures import Procedure

GET_ORDER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_order",
        "description": (
            "Look up an order using its exact order reference. "
            "Use this to retrieve recorded order details and status. "
            "If the customer has not provided an order reference, "
            "ask for it instead of inventing one. Returns ok and data containing the order record, or a structured error."
        ),
        "parameters": GetOrderArguments.model_json_schema(),
    },
}

GET_SHIPMENTS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_shipments",
        "description": (
            "Retrieve recorded shipment tracking details for an exact "
            "order reference, including carrier, tracking ID, latest "
            "scan, scan time, and location. May return multiple shipments. "
            "An empty list means no shipment records were found; "
            "it does not prove that the order does not exist. "
            "These are saved records, not live carrier updates. Returns ok and data containing a list of shipment records. Do not use for general order-status inquiries."
        ),
        "parameters": GetOrderArguments.model_json_schema(),
    },
}

REQUEST_DAMAGED_REFUND_TOOL = {
    "type": "function",
    "function": {
        "name": "request_damaged_refund",
        "description": (
            "Use when the customer explicitly asks to start a refund request "
            "for a damaged item on a specific order. Applies the refund rules "
            "and returns the assessment, including a case ID if a review case "
            "was opened. For general refund policy questions, use another route. Returns ok and data containing status and, when applicable, a provisional amount and review case ID, or a structured error."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_ref": {
                    "type": "string",
                    "description": "The order reference for the damaged item.",
                    "minLength": 1,
                },
            },
            "required": ["order_ref"],
            "additionalProperties": False,
        },
    },
}

GET_REPLACEMENT_HISTORY_TOOL = {
    "type": "function",
    "function": {
        "name": "get_replacement_history",
        "description": (
            "Use when a signed-in customer asks about the status or history "
            "of an existing replacement for a specific order. Returns recorded "
            "replacement requests and their statuses. Returns ok and data containing replacement records. Use for status inquiries "
            "only."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_ref": {
                    "type": "string",
                    "description": "The order reference to check.",
                    "minLength": 1,
                },
            },
            "required": ["order_ref"],
            "additionalProperties": False,
        },
    },
}

ESTIMATE_DAMAGED_REFUND_TOOL = {
    "type": "function",
    "function": {
        "name": "estimate_damaged_refund",
        "description": (
            "Use when a signed-in customer asks how much they might receive "
            "for a damaged item on a specific order. Returns a provisional "
            "amount, conditional on the claim qualifying. This is a read-only "
            "estimate. Use request_damaged_refund when the customer explicitly "
            "asks to start a request and that tool is available. Returns ok and data containing status, provisional_amount_inr and currency, or a structured error."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_ref": {
                    "type": "string",
                    "description": "The order reference for the damaged item.",
                    "minLength": 1,
                },
            },
            "required": ["order_ref"],
            "additionalProperties": False,
        },
    },
}

REQUEST_REPLACEMENT_TOOL = {
    "type": "function",
    "function": {
        "name": "request_replacement",
        "description": (
            "Use when the customer explicitly asks to open a new replacement "
            "request for a specific order. Records the request for manual "
            "review and returns a case ID. Use get_replacement_history for "
            "questions about existing requests. Returns ok and data containing status, order_ref and case_id, or a structured error."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_ref": {
                    "type": "string",
                    "description": "The order reference for the new request.",
                    "minLength": 1,
                },
            },
            "required": ["order_ref"],
            "additionalProperties": False,
        },
    },
}

GET_REFUND_REVIEW_EVENT_TOOL = {
    "type": "function",
    "function": {
        "name": "get_refund_review_event",
        "description": (
            "Look up when a refund review case was opened. "
            "Use when the customer asks about a specific case ID. "
            "Returns ok and data containing the opening event or null. Do not use to retrieve the current approval status."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "case_id": {"type": "integer", "minimum": 1, "maximum": 9223372036854775807, "description": "The refund review case identifier."},
            },
            "required": ["case_id"],
            "additionalProperties": False,
        },
    },
}

SET_RESOLUTION_PREFERENCE_TOOL = {
    "type": "function",
    "function": {
        "name": "set_resolution_preference",
        "description": (
            "Save a standing resolution preference explicitly stated by the "
            "customer for future issues. A request about one specific order "
            "is insufficient. Confirm the preference was saved only if the "
            "tool reports success. Returns ok and data containing the saved preference, or a structured error."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "preference": {
                    "type": "string",
                    "enum": ["refund", "replacement"],
                    "description": "Standing resolution preference.",
                },
            },
            "required": ["preference"],
            "additionalProperties": False,
        },
    },
}

GET_ELECTRONICS_RETURN_PROCEDURE_TOOL = {
    "type": "function",
    "function": {
        "name": "get_electronics_return_procedure",
        "description": (
            "Read the current ShopSense change-of-mind return procedure "
            "for electronics. Use this for questions about the return window, "
            "packaging requirements, or fees for opened electronics. "
            "Use the returned clauses to explain the applicable steps and fees."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
}

def build_get_procedure_tool(catalog: dict[str, Procedure]) -> dict:
    available = "\n".join(
        f"- {procedure.id}: {procedure.applies_when}"
        for procedure in catalog.values()
    )

    return {
        "type": "function",
        "function": {
            "name": "get_procedure",
            "description": (
                "Retrieve the current ordered steps for a ShopSense procedure. "
                "Returns ok and data containing the selected procedure, or a structured error. Do not use for executing order actions. Select the procedure that matches the customer's situation.\n"
                f"Available procedures:\n{available}"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "procedure_id": {
                        "type": "string",
                        "enum": list(catalog),
                        "description": "Matching procedure identifier.",
                    },
                },
                "required": ["procedure_id"],
                "additionalProperties": False,
            },
        },
    }