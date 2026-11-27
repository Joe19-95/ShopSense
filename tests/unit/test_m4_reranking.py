from unittest.mock import Mock

from capstone.rag import reranking


def test_m4_reranker_accepts_fenced_json():
    assert reranking.parse_ranking("```json\n[2, 1]\n```", 2) == [2, 1]


def test_m4_reranker_retries_malformed_response_and_applies_valid_order(monkeypatch):
    passages = [
        {"source": "general.md", "section": "1", "text": "General fees"},
        {"source": "electronics.md", "section": "2", "text": "Electronics fees"},
    ]
    generate = Mock(side_effect=["[, 1]", "[2, 1]"])
    monkeypatch.setattr(reranking, "generate_text", generate)

    result = reranking.rerank_passages("What fee applies to headphones?", passages, Mock())

    assert generate.call_count == 2
    assert result[0] is passages[1]
    assert result[1] is passages[0]
