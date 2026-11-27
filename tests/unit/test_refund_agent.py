import json
from datetime import date
from unittest.mock import Mock

from capstone.agents.action_agent import run_action_agent
from capstone.settings import Settings
from capstone.tools.executor import RefundRequestContext


def test_agent_sends_refund_case_id_back_to_model(monkeypatch, tmp_path):
    context = RefundRequestContext(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-7",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
        request_id="REQ-1",
        db_path=tmp_path / "review_cases.db",
    )

    def fake_model(*, messages, tools, settings):
        if messages[-1]["role"] == "user":
            assert "request_damaged_refund" in {
                tool["function"]["name"] for tool in tools
            }
            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "request_damaged_refund",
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
            "data": {"status": "needs_review", "case_id": 7},
        }
        return {"role": "assistant", "content": "Review case 7 was opened."}

    monkeypatch.setattr(
        "capstone.agents.action_agent.generate_tool_message",
        fake_model,
    )
    monkeypatch.setattr(
        "capstone.tools.executor.request_damaged_refund",
        lambda **kwargs: {"status": "needs_review", "case_id": 7},
    )

    result = run_action_agent(
        "Please start a refund request for the damaged item on ORD-123.",
        Mock(spec=Settings),
        refund_context=context,
    )

    assert result == {
        "ok": True,
        "answer": "Review case 7 was opened.",
        "iterations": 2,
    }