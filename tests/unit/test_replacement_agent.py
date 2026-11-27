import json
from unittest.mock import Mock

from capstone.agents.action_agent import run_action_agent
from capstone.settings import Settings


def test_signed_in_agent_returns_replacement_status_to_model(monkeypatch):
    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements",
        lambda order_ref: [{"replacement_id": "RP-1", "status": "approved"}],
    )

    def fake_model(*, messages, tools, settings):
        if messages[-1]["role"] == "user":
            assert "get_replacement_history" in {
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
                            "name": "get_replacement_history",
                            "arguments": '{"order_ref": "ORD-123"}',
                        },
                    }
                ],
            }

        tool_message = messages[-1]
        assert tool_message["role"] == "tool"
        assert tool_message["tool_call_id"] == "call-1"

        result = json.loads(tool_message["content"])
        assert result["ok"] is True, result
        assert result["data"]["replacements"] == [
            {"replacement_id": "RP-1", "status": "approved"}
        ]
        return {"role": "assistant", "content": "Replacement RP-1 is approved."}

    monkeypatch.setattr(
        "capstone.agents.action_agent.generate_tool_message", fake_model
    )

    result = run_action_agent(
        "What's the status of my replacement for order ORD-123?",
        Mock(spec=Settings),
        authenticated_customer_ref="CUST-OWNER",
    )

    assert result == {
        "ok": True,
        "answer": "Replacement RP-1 is approved.",
        "iterations": 2,
    }