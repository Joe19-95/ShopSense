import sqlite3
from contextlib import closing
from capstone.tools.executor import execute_tool
from capstone.tools.review_cases import save_refund_review_case
from capstone.agents import action_agent
from capstone.memory.long_term import save_resolution_preference
from capstone.memory.session import SessionMemory
from capstone.settings import Settings
from capstone.memory.long_term import (
    load_refund_review_event,
    record_refund_review_opened,
)


def test_m3_c2_refund_event_lookup_is_scoped_to_customer(tmp_path):
    db_path = tmp_path / "memory.db"

    with closing(sqlite3.connect(db_path)) as connection, connection:
        record_refund_review_opened(
            connection,
            case_id=1,
            customer_ref="KW-C-00246",
            order_ref="KW-O-000000",
            session_id="chat-a",
        )

    owner_event = load_refund_review_event(
        db_path, authenticated_customer_ref="KW-C-00246", case_id=1
    )
    other_event = load_refund_review_event(
        db_path, authenticated_customer_ref="KW-C-00247", case_id=1
    )

    assert owner_event is not None
    assert owner_event["session_id"] == "chat-a"
    assert other_event is None
    
def test_m3_c2_refund_lookup_tool_returns_event_only_to_owner(tmp_path):
    db_path = tmp_path / "reviews.db"
    case_id = save_refund_review_case(
        db_path,
        request_id="refund-request-1",
        customer_ref="KW-C-00246",
        order_ref="KW-O-000000",
        session_id="chat-a",
    )

    arguments = f'{{"case_id": {case_id}}}'
    owner_result = execute_tool(
        "get_refund_review_event",
        arguments,
        authenticated_customer_ref="KW-C-00246",
        refund_review_db_path=db_path,
    )
    other_result = execute_tool(
        "get_refund_review_event",
        arguments,
        authenticated_customer_ref="KW-C-00247",
        refund_review_db_path=db_path,
    )

    assert owner_result["ok"] is True, owner_result
    assert owner_result["data"]["case_id"] == case_id
    assert owner_result["data"]["session_id"] == "chat-a"
    assert other_result == {"ok": True, "data": None}
    
def test_m3_c3_agent_uses_latest_preference_only_for_its_owner(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "memory.db"
    customer_ref = "KW-C-00246"
    settings = Settings(
        _env_file=None, llm_model="test/model", llm_api_key="test-key"
    )
    system_messages = []

    def fake_model(*, messages, tools, settings):
        system_messages.append(messages[0]["content"])
        return {"content": "I can explain your options."}

    monkeypatch.setattr(action_agent, "generate_tool_message", fake_model)

    save_resolution_preference(
        db_path, authenticated_customer_ref=customer_ref, preference="refund"
    )
    save_resolution_preference(
        db_path, authenticated_customer_ref=customer_ref, preference="replacement"
    )

    for signed_in_customer in (customer_ref, "KW-C-00247"):
        action_agent.run_action_agent(
            "What are my options for a damaged item?",
            settings=settings,
            session_memory=SessionMemory(),
            authenticated_customer_ref=signed_in_customer,
            customer_memory_db_path=db_path,
        )

    assert "saved resolution preference is replacement." in system_messages[0]
    assert "saved resolution preference is refund." not in system_messages[0]
    assert "saved resolution preference" not in system_messages[1]