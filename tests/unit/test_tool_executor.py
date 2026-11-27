import json
from unittest.mock import patch

import pytest

from capstone.tools.executor import execute_tool


@pytest.mark.parametrize(
    "shipments",
    [
        [],
        [
            {
                "tracking_id": "TRACK-A",
                "order_ref": "ORDER-A",
                "last_scan": "in_transit",
            },
            {
                "tracking_id": "TRACK-B",
                "order_ref": "ORDER-A",
                "last_scan": "delivered",
            },
        ],
    ],
)
def test_shipping_tool_returns_lookup_results(shipments):
    with (
        patch(
            "capstone.tools.executor.get_shipments",
            return_value=shipments,
        ) as mock_shipments,
        patch(
            "capstone.tools.executor.get_order",
            return_value={
                "order_ref": "ORDER-A",
                "customer_ref": "CUSTOMER-A",
            },
        ) as mock_order,
    ):
        result = execute_tool(
            name="get_shipments",
            arguments_json=json.dumps({"order_ref": "ORDER-A"}),
            authenticated_customer_ref="CUSTOMER-A",
        )

    assert result == {"ok": True, "data": shipments}
    mock_shipments.assert_called_once_with("ORDER-A")
    mock_order.assert_called_once_with("ORDER-A")


def test_invalid_shipping_arguments_do_not_execute_lookup():
    with patch(
        "capstone.tools.executor.get_shipments"
    ) as mock_shipments:
        result = execute_tool(
            name="get_shipments",
            arguments_json=json.dumps({"order_ref": 123}),
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_arguments"
    mock_shipments.assert_not_called()