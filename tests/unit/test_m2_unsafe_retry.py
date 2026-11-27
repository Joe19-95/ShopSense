from unittest.mock import Mock

from capstone.agents import action_agent
from capstone.settings import Settings
from capstone.tools.executor import RefundRequestContext


def test_m2_blocks_retry_after_unconfirmed_execution(monkeypatch):
    response = {
        "role": "assistant",
        "content": None,
        "tool_calls": [{
            "id": "call-1",
            "type": "function",
            "function": {
                "name": "request_damaged_refund",
                "arguments": '{"order_ref":"TEST-ORDER"}',
            },
        }],
    }

    model = Mock(return_value=response)
    executor = Mock(
        side_effect=OSError("Execution could not be confirmed")
    )

    monkeypatch.setattr(
        action_agent, "generate_tool_message", model
    )
    monkeypatch.setattr(
        action_agent, "execute_tool", executor
    )

    result = action_agent.run_action_agent(
        "Request a damaged-item refund for TEST-ORDER",
        Mock(spec=Settings),
        refund_context=Mock(spec=RefundRequestContext),
    )

    assert result["ok"] is False
    assert result["error"]["code"] == "tool_execution_unconfirmed"
    assert model.call_count == 2
    assert executor.call_count == 1
    assert result["iterations"] == 2
