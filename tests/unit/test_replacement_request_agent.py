import json
import sqlite3
from contextlib import closing
from unittest.mock import Mock

from capstone.agents.action_agent import run_action_agent
from capstone.settings import Settings
from capstone.tools.executor import ReplacementRequestContext


def test_agent_returns_saved_replacement_case_id(monkeypatch, tmp_path):
    db_path = tmp_path / "review_cases.db"
    context = ReplacementRequestContext(
        order_ref="ORD-123",
        authenticated_customer_ref="CUST-OWNER",
        request_id="REQ-1",
        db_path=db_path,
    )

    monkeypatch.setattr(
        "capstone.tools.actions.get_order",
        lambda order_ref: {
            "order_ref": order_ref,
            "customer_ref": "CUST-OWNER",
        },
    )
    monkeypatch.setattr(
        "capstone.tools.actions.get_replacements", lambda order_ref: []
    )
    saved_case_id = None
    def fake_model(*, messages, tools, settings):
        nonlocal saved_case_id
        if messages[-1]["role"] == "user":
            assert "request_replacement" in {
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
                            "name": "request_replacement",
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
        assert result["data"]["status"] == "requested"

        case_id = result["data"]["case_id"]
        saved_case_id = case_id
        with closing(sqlite3.connect(db_path)) as connection:
            rows = connection.execute(
                "SELECT case_id, order_ref, status FROM replacement_requests"
            ).fetchall()

        assert rows == [(case_id, "ORD-123", "requested")]
        return {"role": "assistant", "content": f"Case {case_id} is pending review."}

    monkeypatch.setattr(
        "capstone.agents.action_agent.generate_tool_message", fake_model
    )

    result = run_action_agent(
        "Please open a replacement request for order ORD-123.",
        Mock(spec=Settings),
        replacement_context=context,
    )

    assert result["ok"] is True, result
    assert result["iterations"] == 2

    def fake_history_model(*, messages, tools, settings):
        if messages[-1]["role"] == "user":
            tool_names = {tool["function"]["name"] for tool in tools}
            assert "get_replacement_history" in tool_names
            assert "request_replacement" not in tool_names

            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-history",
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
        assert tool_message["tool_call_id"] == "call-history"

        history = json.loads(tool_message["content"])
        assert history["ok"] is True, history
        assert history["data"]["replacements"] == [
            {
                "case_id": saved_case_id,
                "order_ref": "ORD-123",
                "status": "requested",
            }
        ]

        return {
            "role": "assistant",
            "content": f"Case {saved_case_id} is pending review.",
        }

    monkeypatch.setattr(
        "capstone.agents.action_agent.generate_tool_message",
        fake_history_model,
    )

    history_run = run_action_agent(
        "What's the status of my replacement for order ORD-123?",
        Mock(spec=Settings),
        authenticated_customer_ref="CUST-OWNER",
        replacement_db_path=db_path,
    )

    assert history_run["ok"] is True, history_run
    assert history_run["iterations"] == 2