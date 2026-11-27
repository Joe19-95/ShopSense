from unittest.mock import patch

import pytest

from capstone.tools.lookups import get_order


def test_existing_order_is_returned():
    orders = [
        {"order_ref": "ORDER-A", "status": "delivered"},
        {"order_ref": "ORDER-B", "status": "shipped"},
    ]

    with patch(
        "capstone.tools.lookups.load_orders",
        return_value=orders,
    ):
        result = get_order("ORDER-B")

    assert result == orders[1]


def test_unknown_order_returns_none():
    with patch(
        "capstone.tools.lookups.load_orders",
        return_value=[{"order_ref": "ORDER-A"}],
    ):
        result = get_order("ORDER-MISSING")

    assert result is None


def test_surrounding_whitespace_is_trimmed():
    order = {"order_ref": "ORDER-A"}

    with patch(
        "capstone.tools.lookups.load_orders",
        return_value=[order],
    ):
        result = get_order("  ORDER-A  ")

    assert result == order


@pytest.mark.parametrize("order_ref", ["", "   ", None, 123])
def test_invalid_reference_is_rejected_before_loading(order_ref):
    with patch(
        "capstone.tools.lookups.load_orders"
    ) as mock_load:
        with pytest.raises(ValueError):
            get_order(order_ref)

        mock_load.assert_not_called()