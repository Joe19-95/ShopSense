from types import SimpleNamespace

import pytest
from litellm.exceptions import ServiceUnavailableError

from capstone.llm import client
from capstone.rag import embeddings
from capstone.reliability import retries
from capstone.settings import Settings


@pytest.mark.parametrize(
    "operation",
    ["text", "tool", "embedding"],
)
@pytest.mark.parametrize(
    "failure",
    ["transient", "permanent", "persistent"],
)
def test_model_call_reliability(
    monkeypatch, operation, failure
):
    calls = []
    delays = []

    monkeypatch.setattr(retries, "sleep", delays.append)

    settings = Settings(
        _env_file=None,
        llm_model="gemini/test-model",
        llm_api_key="test-key",
    )

    def fake_provider(**kwargs):
        calls.append(kwargs)

        if failure == "permanent":
            raise ValueError("Invalid request")

        if failure == "persistent" or len(calls) < 3:
            raise ServiceUnavailableError(
                message="Temporary provider failure",
                model="gemini/test-model",
                llm_provider="gemini",
            )

        if operation == "embedding":
            return SimpleNamespace(
                data=[{
                    "index": 0,
                    "embedding": [0.1, 0.2],
                }]
            )

        message = SimpleNamespace(
            content="success",
            tool_calls=[],
            model_dump=lambda **kwargs: {
                "role": "assistant",
                "content": "success",
            },
        )

        return SimpleNamespace(
            choices=[SimpleNamespace(message=message)]
        )

    monkeypatch.setattr(
        client, "completion", fake_provider
    )

    monkeypatch.setattr(
        embeddings, "embedding", fake_provider
    )

    def invoke():
        messages = [{"role": "user", "content": "test"}]

        if operation == "text":
            return client.generate_text(messages, settings)

        if operation == "tool":
            return client.generate_tool_message(
                messages=messages,
                tools=[],
                settings=settings,
            )

        return embeddings.embed_texts(
            ["test"], settings=settings
        )

    if failure == "permanent":
        with pytest.raises(ValueError):
            invoke()

        assert len(calls) == 1
        assert delays == []

    elif failure == "persistent":
        with pytest.raises(ServiceUnavailableError):
            invoke()

        assert len(calls) == 3
        assert delays == [1.0, 2.0]

    else:
        expected = {
            "text": "success",
            "tool": {
                "role": "assistant",
                "content": "success",
            },
            "embedding": [[0.1, 0.2]],
        }

        assert invoke() == expected[operation]
        assert len(calls) == 3
        assert delays == [1.0, 2.0]

    assert all(
        call["num_retries"] == 0 for call in calls
    )

    assert all(
        call["timeout"] == settings.llm_timeout_seconds
        for call in calls
    )
