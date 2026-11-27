import asyncio

from datetime import date

from capstone.mcp.client import _open_session
from capstone.schemas.tools import RefundExecution


def test_mcp_server_capability_isolation(tmp_path):
    refund = RefundExecution(
        order_ref="ORDER-A",
        authenticated_customer_ref="CUSTOMER-A",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
        request_id="REQ-A",
        db_path=tmp_path / "refunds.sqlite",
    )

    async def run():
        async with _open_session("CUSTOMER-A") as session:
            result = await session.list_tools()
            names = {tool.name for tool in result.tools}

            assert names == {"get_order", "get_shipments"}

            invalid = await session.call_tool("get_order", {})
            assert invalid.isError

            invalid_type = await session.call_tool(
                "get_order",
                {"order_ref": ["ORDER-A"]},
            )
            assert invalid_type.isError

            denied = await session.call_tool("execute_refund", {})
            assert denied.isError

        async with _open_session(
            "CUSTOMER-A",
            refund.model_dump_json(),
        ) as session:
            result = await session.list_tools()

            assert len(result.tools) == 1

            tool = result.tools[0]
            assert tool.name == "execute_refund"
            assert not tool.inputSchema.get("properties")

            resources = await session.list_resources()
            assert not resources.resources

            denied = await session.call_tool(
                "get_order",
                {"order_ref": "ORDER-A"},
            )
            assert denied.isError

    asyncio.run(run())

    assert not refund.db_path.exists()
