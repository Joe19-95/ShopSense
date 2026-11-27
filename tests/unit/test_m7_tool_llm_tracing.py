from contextlib import contextmanager
from types import SimpleNamespace

from capstone.llm import client
from capstone.settings import Settings


class FakeObservation:
    def __init__(self):
        self.updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)


class FakeMessage:
    content = None
    tool_calls = [object()]

    def model_dump(self, exclude_none=True):
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call-1",
                    "function": {
                        "name": "get_order",
                        "arguments": "{}",
                    },
                }
            ],
        }


def test_m7_tool_llm_records_generation_tokens_and_cost(
    monkeypatch,
):
    observation = FakeObservation()
    trace_calls = []

    @contextmanager
    def fake_trace(
        model,
        max_tokens,
        *,
        operation="generate_text",
    ):
        trace_calls.append(
            {
                "model": model,
                "max_tokens": max_tokens,
                "operation": operation,
            }
        )

        yield observation

    response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=FakeMessage(),
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=1000,
            completion_tokens=100,
            total_tokens=1100,
        ),
        _hidden_params={
            "response_cost": 0.0042,
        },
    )

    monkeypatch.setattr(
        client,
        "trace_llm_generation",
        fake_trace,
    )

    monkeypatch.setattr(
        client,
        "completion",
        lambda **kwargs: response,
    )

    settings = Settings(
        _env_file=None,
        llm_model="gemini/test-model",
        llm_api_key="test-key",
    )

    result = client.generate_tool_message(
        messages=[
            {
                "role": "user",
                "content": "Check my order.",
            }
        ],
        tools=[],
        settings=settings,
    )

    assert trace_calls == [
        {
            "model": "gemini/test-model",
            "max_tokens": 500,
            "operation": "generate_tool_message",
        }
    ]

    assert observation.updates[0] == {
        "usage_details": {
            "input": 1000,
            "output": 100,
            "total": 1100,
        },
        "cost_details": {
            "total": 0.0042,
        },
    }

    assert observation.updates[1] == {
        "output": {
            "status": "success",
        }
    }

    assert result["tool_calls"][0][
        "function"
    ]["name"] == "get_order"
