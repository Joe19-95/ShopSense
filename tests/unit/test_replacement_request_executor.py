from unittest.mock import Mock

import pytest

from capstone.tools.executor import ReplacementRequestContext, execute_tool


@pytest.fixture
def replacement_context(tmp_path):
    return ReplacementRequestContext(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
        request_id="REQ-1",
        db_path=tmp_path / "review_cases.db",
    )


@pytest.mark.parametrize("context_order", [None, "ORD-456"])
def test_replacement_request_rejects_missing_or_mismatched_context(
    monkeypatch, tmp_path, context_order
):
    action = Mock()
    monkeypatch.setattr("capstone.tools.executor.request_replacement", action)

    context = None
    if context_order is not None:
        context = ReplacementRequestContext(
            order_ref=context_order,
            authenticated_customer_ref="CUST-OWNER",
            request_id="REQ-1",
            db_path=tmp_path / "review_cases.db",
        )

    result = execute_tool(
        "request_replacement",
        '{"order_ref": "ORD-123"}',
        replacement_context=context,
    )

    assert result["ok"] is False, result
    assert result["error"]["code"] == "replacement_context_required"
    action.assert_not_called()


def test_replacement_request_forwards_matching_context(
    monkeypatch, replacement_context
):
    saved_request = {"status": "requested", "case_id": 7}
    action = Mock(return_value=saved_request)
    monkeypatch.setattr("capstone.tools.executor.request_replacement", action)

    result = execute_tool(
        "request_replacement",
        '{"order_ref": "ORD-123"}',
        replacement_context=replacement_context,
    )

    action.assert_called_once_with(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
        request_id="REQ-1",
        db_path=replacement_context.db_path,
    )
    assert result == {"ok": True, "data": saved_request}