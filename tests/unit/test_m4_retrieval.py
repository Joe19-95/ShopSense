from types import SimpleNamespace
from unittest.mock import Mock

from capstone.rag import retrieval


def test_hybrid_retrieval_keeps_keyword_only_hit_and_returns_reranked_order(
    monkeypatch,
):
    passages = [
        {"source": "dense.md", "section": "1", "text": "Dense-only passage"},
        {"source": "shared.md", "section": "2", "text": "Shared passage"},
        {"source": "keyword.md", "section": "3", "text": "Keyword-only passage"},
    ]
    client = Mock()
    client.query_points.return_value = SimpleNamespace(
        points=[SimpleNamespace(id=1), SimpleNamespace(id=2)]
    )
    client.scroll.return_value = (
        [
            SimpleNamespace(id=point_id, payload=passage)
            for point_id, passage in enumerate(passages, start=1)
        ],
        None,
    )
    monkeypatch.setattr(retrieval, "embed_texts", Mock(return_value=[[1.0]]))

    bm25 = Mock()
    bm25.get_scores.return_value = [0.0, 8.0, 6.0]
    monkeypatch.setattr(retrieval, "BM25Okapi", Mock(return_value=bm25))

    rerank = Mock(return_value=[passages[2], passages[1], passages[0]])
    monkeypatch.setattr(retrieval, "rerank_passages", rerank)

    question = "What fee applies to opened headphones?"
    settings = Mock()
    result = retrieval.retrieve_passages(
        question, client, settings, candidate_limit=2
    )

    rerank.assert_called_once_with(
        question, [passages[1], passages[0], passages[2]], settings
    )
    assert result == [passages[2], passages[1], passages[0]]