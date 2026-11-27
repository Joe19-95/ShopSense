import json
from datetime import date
from unittest.mock import Mock

from capstone.agents.action_agent import run_action_agent
from capstone.settings import Settings
from capstone.tools.executor import RefundRequestContext


def test_agent_returns_estimate_without_opening_refund_request(
    monkeypatch, tmp_path
):
    context = RefundRequestContext(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
        request_id="REQ-1",
        db_path=tmp_path / "review_cases.db",
    )
    estimate = {
        "status": "estimate_calculated",
        "order_ref": "ORD-123",
        "provisional_amount_inr": "10.00",
        "currency": "INR",
    }
    estimate_action = Mock(return_value=estimate)
    request_action = Mock()

    monkeypatch.setattr(
        "capstone.tools.executor.estimate_damaged_refund", estimate_action
    )
    monkeypatch.setattr(
        "capstone.tools.executor.request_damaged_refund", request_action
    )

    def fake_model(*, messages, tools, settings):
        if messages[-1]["role"] == "user":
            tool_names = {tool["function"]["name"] for tool in tools}
            assert {"estimate_damaged_refund", "request_damaged_refund"} <= tool_names

            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "estimate_damaged_refund",
                            "arguments": '{"order_ref": "ORD-123"}',
                        },
                    }
                ],
            }

        tool_message = messages[-1]
        assert tool_message["role"] == "tool"
        assert tool_message["tool_call_id"] == "call-1"
        assert json.loads(tool_message["content"]) == {
            "ok": True,
            "data": estimate,
        }
        return {"role": "assistant", "content": "The estimate is INR 10.00."}

    monkeypatch.setattr(
        "capstone.agents.action_agent.generate_tool_message", fake_model
    )

    result = run_action_agent(
        "How much might I get back for the damaged item on ORD-123?",
        Mock(spec=Settings),
        refund_context=context,
        authenticated_customer_ref="CUST-OWNER",
    )

    assert result == {
        "ok": True,
        "answer": "The estimate is INR 10.00.",
        "iterations": 2,
    }
    estimate_action.assert_called_once_with(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
    )
    request_action.assert_not_called()