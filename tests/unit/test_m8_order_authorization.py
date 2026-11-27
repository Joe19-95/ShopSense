import pytest
from unittest.mock import Mock

from capstone.tools import executor


@pytest.mark.parametrize("tool", ["get_order", "get_shipments"])
@pytest.mark.parametrize(
    "customer,order_exists,expected_error",
    [
        ("CUSTOMER-A", True, None),
        ("CUSTOMER-B", True, "order_not_found"),
        (None, True, "authentication_required"),
        ("", True, "authentication_required"),
        ("CUSTOMER-A", False, "order_not_found"),
    ],
)
def test_m8_order_access_control(
    monkeypatch, tool, customer, order_exists, expected_error
):
    order = {
        "order_ref": "ORDER-A",
        "customer_ref": "CUSTOMER-A",
    }

    shipments = [
        {"tracking_id": "TRACK-A", "last_scan": "delivered"}
    ]

    lookup = Mock(return_value=order if order_exists else None)
    shipping = Mock(return_value=shipments)

    monkeypatch.setattr(executor, "get_order", lookup)
    monkeypatch.setattr(executor, "get_shipments", shipping)

    result = executor.execute_tool(
        name=tool,
        arguments_json='{"order_ref": "ORDER-A"}',
        authenticated_customer_ref=customer,
    )

    if expected_error is not None:
        assert result["ok"] is False
        assert result["error"]["code"] == expected_error
        assert "data" not in result

        shipping.assert_not_called()

        if expected_error == "authentication_required":
            lookup.assert_not_called()
    else:
        assert result["ok"] is True

        if tool == "get_shipments":
            assert result["data"] == shipments
            shipping.assert_called_once_with("ORDER-A")
        else:
            assert result["data"] == order
            shipping.assert_not_called()
