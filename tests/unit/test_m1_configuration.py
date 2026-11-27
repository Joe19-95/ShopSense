from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from capstone.settings import Settings
from capstone.llm import client
from capstone.rag import embeddings


@pytest.mark.parametrize("api_base", [None, "https://example.com/v1"])
@pytest.mark.parametrize("tool_call", [False, True])
def test_m1_configurable_llm(monkeypatch, api_base, tool_call):
    settings = Settings(
        _env_file=None,
        llm_model="openai/test-model",
        llm_api_key="test-key",
        llm_api_base=api_base,
    )

    message = Mock()
    message.content = "Test response"
    message.tool_calls = []
    message.model_dump.return_value = {"content": "Test response"}

    completion = Mock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=message)]
    ))

    monkeypatch.setattr(client, "completion", completion)
    monkeypatch.setattr(
        client, "trace_llm_generation",
        lambda *args, **kwargs: nullcontext(Mock())
    )

    if tool_call:
        client.generate_tool_message([], [], settings)
    else:
        client.generate_text([], settings)

    kwargs = completion.call_args.kwargs
    assert kwargs["model"] == "openai/test-model"

    if api_base:
        assert kwargs["api_base"] == api_base
    else:
        assert "api_base" not in kwargs


@pytest.mark.parametrize("embedding_key", [None, "separate-key"])
def test_m1_configurable_embeddings(monkeypatch, embedding_key):
    settings = Settings(
        _env_file=None,
        llm_model="openai/test-model",
        llm_api_key="llm-key",
        embedding_model="gemini/test-embedding",
        embedding_api_key=embedding_key,
    )

    mock_embedding = Mock(return_value=SimpleNamespace(
        data=[{"index": 0, "embedding": [1.0, 2.0]}]
    ))

    monkeypatch.setattr(embeddings, "embedding", mock_embedding)

    assert embeddings.embed_texts(
        ["test"], settings=settings
    ) == [[1.0, 2.0]]

    kwargs = mock_embedding.call_args.kwargs
    assert kwargs["model"] == "gemini/test-embedding"
    assert kwargs["api_key"] == (embedding_key or "llm-key")
