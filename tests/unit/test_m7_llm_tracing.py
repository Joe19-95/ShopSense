from contextlib import contextmanager
from types import SimpleNamespace

from pydantic import SecretStr

from capstone.llm import client


class FakeObservation:
    def __init__(self):
        self.updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)


def test_m7_generate_text_records_model_tokens_and_cost(
    monkeypatch,
):
    observation = FakeObservation()
    captured = {}

    @contextmanager
    def fake_trace(model, max_tokens):
        captured["model"] = model
        captured["max_tokens"] = max_tokens
        yield observation

    fake_response = SimpleNamespace(
        usage=SimpleNamespace(
            prompt_tokens=2000,
            completion_tokens=200,
            total_tokens=2200,
        ),
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Refund request classified."
                )
            )
        ],
        hidden_params={
            "response_cost": 0.0123,
        },
    )

    def fake_completion(**kwargs):
        return fake_response

    settings = SimpleNamespace(
        llm_model="gemini/test-model",
        llm_api_base=None,
        llm_api_key=SecretStr("test-key"),
        llm_max_tokens=500,
        llm_timeout_seconds=30,
    )

    monkeypatch.setattr(
        client,
        "trace_llm_generation",
        fake_trace,
    )

    monkeypatch.setattr(
        client,
        "completion",
        fake_completion,
    )

    result = client.generate_text(
        [
            {
                "role": "user",
                "content": "test",
            }
        ],
        settings,
    )

    assert result == (
        "Refund request classified."
    )

    assert captured == {
        "model": "gemini/test-model",
        "max_tokens": 500,
    }

    assert observation.updates[0] == {
        "usage_details": {
            "input": 2000,
            "output": 200,
            "total": 2200,
        },
        "cost_details": {
            "total": 0.0123,
        },
    }

    assert observation.updates[1] == {
        "output": {
            "status": "success",
        }
    }
