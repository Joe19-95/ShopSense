
from unittest.mock import Mock

from capstone.agents import action_agent
from capstone.settings import Settings


def make_settings():
    return Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )


def test_m8_single_tool_guidance_reaches_model(monkeypatch):
    captured = {}

    def fake_model(*, messages, tools, settings):
        captured["prompt"] = messages[0]["content"]
        return {
            "role": "assistant",
            "content": "Please provide your order reference.",
        }

    monkeypatch.setattr(
        action_agent,
        "generate_tool_message",
        fake_model,
    )

    result = action_agent.run_action_agent(
        "I need help with an order.",
        make_settings(),
    )

    assert result["ok"] is True
    assert "Call at most one tool" in captured["prompt"]
    assert "use get_order only" in captured["prompt"]
    assert "Use get_shipments only" in captured["prompt"]


def test_m8_multiple_tool_calls_remain_blocked(monkeypatch):
    model_response = {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call-order",
                "type": "function",
                "function": {
                    "name": "get_order",
                    "arguments": '{"order_ref":"ORDER-1"}',
                },
            },
            {
                "id": "call-shipment",
                "type": "function",
                "function": {
                    "name": "get_shipments",
                    "arguments": '{"order_ref":"ORDER-1"}',
                },
            },
        ],
    }

    monkeypatch.setattr(
        action_agent,
        "generate_tool_message",
        lambda **kwargs: model_response,
    )

    executor = Mock()
    monkeypatch.setattr(
        action_agent,
        "execute_tool",
        executor,
    )

    result = action_agent.run_action_agent(
        "Check order ORDER-1.",
        make_settings(),
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "too_many_tool_calls"
    executor.assert_not_called()
