import os

from mcp.server.fastmcp import FastMCP

from capstone.mcp.resources import GROCERY_POLICY_URI
from capstone.schemas.tools import RefundExecution, ShipmentLookup
from capstone.settings import PROJECT_ROOT
from capstone.tools.actions import request_damaged_refund
from capstone.tools.lookups import get_order as lookup_order
from capstone.tools.lookups import get_shipments as lookup_shipments
from capstone.tools.refund_checks import check_order_ownership


def build_server(
    authenticated_customer_ref: str, refund: RefundExecution | None = None
) -> FastMCP:
    if not authenticated_customer_ref.strip():
        raise ValueError("A customer reference is required to start the MCP server.")

    server = FastMCP("ShopSense Orders")
    if refund is not None:
        if refund.authenticated_customer_ref != authenticated_customer_ref:
            raise ValueError("Refund context customer does not match the server customer.")

        @server.tool()
        def execute_refund() -> dict[str, str | int]:
            """Execute the single refund operation supplied by the workflow."""
            return request_damaged_refund(**dict(refund))

        return server

    @server.resource(GROCERY_POLICY_URI, mime_type="text/markdown")
    def get_grocery_policy() -> str:
        """Return the damaged-delivery and handling sections of the grocery policy."""
        path = PROJECT_ROOT / "data/shopsense/corpus/markdown/category-groceries.md"
        source = path.read_text(encoding="utf-8")
        _, heading, rest = source.partition("## 4. ")
        excerpt, next_heading, _ = rest.partition("\n## 6. ")
        if not heading or not next_heading:
            raise ValueError("Expected grocery policy sections 4 and 5.")
        return (heading + excerpt).strip()

    @server.prompt()
    def refund_policy_question(stage: str) -> str:
        """Return the policy question for the requested review stage."""
        if stage == "initial":
            return (
                "What evidence is required for a damaged grocery refund, "
                "and when does it need human approval?"
            )
        if stage == "revision":
            return (
                "For damaged groceries, which policy sections govern "
                "photo evidence and refund approval authority?"
            )
        raise ValueError("Unsupported policy review stage.")

    def find_owned_order(order_ref: str) -> dict | None:
        order = lookup_order(order_ref)
        if order is None or check_order_ownership(
            order["customer_ref"], authenticated_customer_ref
        )["status"] != "ownership_verified":
            return None
        return order

    @server.tool()
    def get_order(order_ref: str) -> dict[str, str]:
        """Look up a mock order belonging to the customer bound to this server."""
        order = find_owned_order(order_ref)
        if order is None:
            return {"status": "order_not_found"}

        return {
            "status": "found",
            "order_ref": order["order_ref"],
            "sku": order["sku"],
            "order_value_inr": str(order["order_value_inr"]),
        }

    @server.tool()
    def get_shipments(order_ref: str) -> ShipmentLookup:
        """Read saved tracking IDs and scan states for an owned mock order."""
        order = find_owned_order(order_ref)
        if order is None:
            return {"status": "order_not_found", "shipments": []}

        shipments = lookup_shipments(order["order_ref"])
        return {
            "status": "ok",
            "shipments": [
                {"tracking_id": row.get("tracking_id"), "last_scan": row.get("last_scan")}
                for row in shipments
            ],
        }

    return server


if __name__ == "__main__":
    context = os.environ.get("SHOPSENSE_MCP_REFUND_CONTEXT")
    refund = RefundExecution.model_validate_json(context) if context is not None else None
    build_server(os.environ["SHOPSENSE_MCP_CUSTOMER_REF"], refund).run(transport="stdio")
