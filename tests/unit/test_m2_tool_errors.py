import json
from unittest.mock import Mock

import pytest

from capstone.agents import action_agent
from capstone.settings import Settings


@pytest.mark.parametrize(
    "expected_error",
    ["order_not_found", "tool_execution_failed"],
)
def test_m2_tool_error_reaches_model(monkeypatch, expected_error):
    def fake_model(*, messages, tools, settings):
        if messages[-1]["role"] == "user":
            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call-1",
                    "type": "function",
                    "function": {
                        "name": "get_order",
                        "arguments": '{"order_ref":"INVALID-ORDER"}',
                    },
                }],
            }

        assert messages[-1]["role"] == "tool"
        assert messages[-1]["tool_call_id"] == "call-1"

        result = json.loads(messages[-1]["content"])

        assert result["ok"] is False
        assert result["error"]["code"] == expected_error

        return {
            "role": "assistant",
            "content": "The order lookup could not be completed.",
        }

    monkeypatch.setattr(
        action_agent, "generate_tool_message", fake_model
    )

    if expected_error == "order_not_found":
        monkeypatch.setattr(
            "capstone.tools.executor.get_order",
            lambda order_ref: None,
        )
    else:
        monkeypatch.setattr(
            action_agent,
            "execute_tool",
            Mock(side_effect=OSError("Service unavailable")),
        )

    result = action_agent.run_action_agent(
        "Where is order INVALID-ORDER?",
        Mock(spec=Settings),
        authenticated_customer_ref="TEST-CUSTOMER",
    )

    assert result["ok"] is True
    assert result["iterations"] == 2
