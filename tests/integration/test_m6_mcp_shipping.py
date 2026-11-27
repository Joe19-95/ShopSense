import asyncio
import json
import shutil

from capstone.mcp import client


def test_m6_shipping_lookup_over_mcp(monkeypatch, tmp_path):
    shutil.copytree(
        client.PROJECT_ROOT / "src",
        tmp_path / "src",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    tables = tmp_path / "data" / "shopsense" / "mock_api"
    tables.mkdir(parents=True)

    orders = [
        {"order_ref": "ORDER-A", "customer_ref": "CUSTOMER-A"},
        {"order_ref": "ORDER-B", "customer_ref": "CUSTOMER-A"},
    ]
    shipments = [
        {"order_ref": "ORDER-A", "tracking_id": "TRACK-A", "last_scan": "in_transit"},
        {"order_ref": "ORDER-A", "tracking_id": "TRACK-B", "last_scan": "delivered"},
    ]
    for name, rows in (("orders", orders), ("shipments", shipments)):
        (tables / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")

    monkeypatch.setattr(client, "PROJECT_ROOT", tmp_path)

    async def run():
        found = await client.get_shipments_over_mcp(
            "ORDER-A", authenticated_customer_ref="CUSTOMER-A"
        )
        assert found == {
            "status": "ok",
            "shipments": [
                {"tracking_id": "TRACK-A", "last_scan": "in_transit"},
                {"tracking_id": "TRACK-B", "last_scan": "delivered"},
            ],
        }

        pending = await client.get_shipments_over_mcp(
            "ORDER-B", authenticated_customer_ref="CUSTOMER-A"
        )
        assert pending == {"status": "ok", "shipments": []}

        denied = await client.get_shipments_over_mcp(
            "ORDER-A", authenticated_customer_ref="CUSTOMER-B"
        )
        missing = await client.get_shipments_over_mcp(
            "MISSING", authenticated_customer_ref="CUSTOMER-A"
        )
        assert denied == missing == {"status": "order_not_found", "shipments": []}

    asyncio.run(run())
