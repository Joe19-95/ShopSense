from capstone.agents import action_agent
from capstone.memory.session import SessionMemory
from capstone.settings import Settings


def test_m3_c1_follow_up_includes_previous_exchange(monkeypatch):
    settings = Settings(
        _env_file=None, llm_model="test/model", llm_api_key="test-key"
    )
    session = SessionMemory()
    model_inputs = []

    def fake_model(*, messages, tools, settings):
        model_inputs.append(messages)
        return {"content": "Can you share the order ID?"}

    monkeypatch.setattr(action_agent, "generate_tool_message", fake_model)

    action_agent.run_action_agent(
        "My headset arrived damaged.", settings, session_memory=session
    )
    action_agent.run_action_agent(
        "It's order 123.", settings, session_memory=session
    )

    assert model_inputs[1][1:] == [
        {"role": "user", "content": "My headset arrived damaged."},
        {"role": "assistant", "content": "Can you share the order ID?"},
        {"role": "user", "content": "It's order 123."},
    ]
    
def test_m3_c1_keeps_only_three_recent_exchanges():
    session = SessionMemory()

    for number in range(1, 5):
        session.record_exchange(f"Question {number}", f"Reply {number}")

    assert [message["content"] for message in session.history()] == [
        "Question 2", "Reply 2",
        "Question 3", "Reply 3",
        "Question 4", "Reply 4",
    ]