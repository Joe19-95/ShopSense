from contextlib import contextmanager
from types import SimpleNamespace

from capstone.rag import embeddings
from capstone.settings import Settings


def test_embedding_records_usage_without_payloads(monkeypatch):
    captured = {}
    updates = []

    class FakeClient:
        @contextmanager
        def start_as_current_observation(self, **kwargs):
            captured.update(kwargs)
            yield SimpleNamespace(
                update=lambda **kwargs: updates.append(kwargs)
            )

    monkeypatch.setattr(
        embeddings, "get_client", lambda: FakeClient()
    )

    monkeypatch.setattr(
        embeddings,
        "embedding",
        lambda **kwargs: SimpleNamespace(
            data=[{"index": 0, "embedding": [0.1, 0.2]}],
            usage=SimpleNamespace(
                prompt_tokens=20,
                total_tokens=20,
            ),
            _hidden_params={"response_cost": 0.00001},
        ),
    )

    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    result = embeddings.embed_texts(
        ["Synthetic customer text"],
        settings=settings,
    )

    assert result == [[0.1, 0.2]]

    assert captured == {
        "name": "llm.embed_texts",
        "as_type": "embedding",
        "model": (settings).embedding_model,
    }

    assert updates == [{
        "usage_details": {"input": 20, "total": 20},
        "cost_details": {"total": 0.00001},
    }]
