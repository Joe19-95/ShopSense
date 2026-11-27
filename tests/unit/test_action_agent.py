from unittest.mock import patch

from capstone.agents.action_agent import (
    MAX_AGENT_ITERATIONS,
    run_action_agent,
)
from capstone.settings import Settings


def test_repeated_tool_requests_stop_at_iteration_limit():
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    responses = [
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": f"call_{index}",
                    "type": "function",
                    "function": {
                        "name": "get_order",
                        "arguments": '{"order_ref": "ORDER-A"}',
                    },
                }
            ],
        }
        for index in range(MAX_AGENT_ITERATIONS)
    ]

    with (
        patch(
            "capstone.agents.action_agent.generate_tool_message",
            side_effect=responses,
        ) as mock_generate,
        patch(
            "capstone.agents.action_agent.execute_tool",
            return_value={
                "ok": True,
                "data": {"order_ref": "ORDER-A"},
            },
        ) as mock_execute,
    ):
        result = run_action_agent(
            message="Where is order ORDER-A?",
            settings=settings,
        )

    assert result["ok"] is False
    assert result["error"]["code"] == "iteration_limit"
    assert result["iterations"] == MAX_AGENT_ITERATIONS

    assert mock_generate.call_count == MAX_AGENT_ITERATIONS
    assert mock_execute.call_count == MAX_AGENT_ITERATIONS - 1