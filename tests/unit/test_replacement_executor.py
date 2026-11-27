from unittest.mock import Mock

import pytest

from capstone.tools.executor import execute_tool


@pytest.mark.parametrize(
    ("customer_ref", "expected_error"),
    [
        (None, "authentication_required"),
        ("CUST-OTHER", "not_authorized"),
        ("CUST-OWNER", None),
    ],
)
def test_replacement_history_checks_ownership(
    monkeypatch, customer_ref, expected_error
):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
        },
    )
    read_replacements = Mock(
        return_value=[{"replacement_id": "RP-1", "status": "approved"}]
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements", read_replacements
    )

    result = execute_tool(
        "get_replacement_history",
        '{"order_ref": "ORD-123"}',
        authenticated_customer_ref=customer_ref,
    )

    if expected_error is None:
        assert result["ok"] is True
        assert result["data"]["replacements"] == read_replacements.return_value
        read_replacements.assert_called_once_with("ORD-123")
    else:
        assert result["ok"] is False
        assert result["error"]["code"] == expected_error
        read_replacements.assert_not_called()