from contextlib import closing

from qdrant_client import QdrantClient

from capstone.rag import index as policy_index
from capstone.rag.chunking import split_markdown
from capstone.settings import Settings


def test_m3_c6_search_returns_policy_passage_and_source(monkeypatch):
    chunks = split_markdown(
        "### Return Window\nReturns are allowed within 15 days.\n\n"
        "### Restocking Fee\nOpened items may incur a restocking fee.",
        source="category-electronics.md",
    )
    window_vector = [1.0, 0.0] + [0.0] * (policy_index.VECTOR_SIZE - 2)
    fee_vector = [0.0, 1.0] + [0.0] * (policy_index.VECTOR_SIZE - 2)
    vectors_by_text = {
        chunks[0].text: window_vector,
        chunks[1].text: fee_vector,
    }

    def fake_embed_texts(texts, *, settings):
        return [vectors_by_text[text] for text in texts]

    monkeypatch.setattr(policy_index, "embed_texts", fake_embed_texts)
    settings = Settings(
        _env_file=None, llm_model="test/model", llm_api_key="test-key"
    )

    with closing(QdrantClient(":memory:")) as client:
        assert policy_index.index_policy_chunks(
            client, chunks, settings=settings
        ) == 2

        matches = client.query_points(
            collection_name=policy_index.POLICY_COLLECTION,
            query=fee_vector,
            limit=1,
            with_payload=True,
        ).points

    assert len(matches) == 1
    assert matches[0].payload["source"] == "category-electronics.md"
    assert matches[0].payload["section"] == "Restocking Fee"
    assert matches[0].payload["text"] == chunks[1].text