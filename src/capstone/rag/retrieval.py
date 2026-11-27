import re

from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi

from capstone.rag.embeddings import embed_texts
from capstone.rag.index import POLICY_COLLECTION
from capstone.rag.reranking import rerank_passages
from capstone.settings import Settings
from capstone.observability.learning import learning_step


def tokenize(text: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)+|\w+", text.lower())


@learning_step("hybrid_retrieval")
def retrieve_passages(
    question: str,
    client: QdrantClient,
    settings: Settings,
    candidate_limit: int = 5,
):
    query_vector, = embed_texts([question], settings=settings)
    dense_hits = client.query_points(
        collection_name=POLICY_COLLECTION,
        query=query_vector,
        limit=candidate_limit,
        with_payload=False,
    ).points
    dense_ids = [hit.id for hit in dense_hits]

    # BM25 searches the full corpus, including passages outside the dense top five.
    points = []
    offset = None
    while True:
        page, offset = client.scroll(
            collection_name=POLICY_COLLECTION,
            limit=128,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        points.extend(page)
        if offset is None:
            break

    passages_by_id = {point.id: point.payload for point in points if point.payload}
    if not passages_by_id:
        return []

    passage_ids = list(passages_by_id)
    bm25 = BM25Okapi([
        tokenize(passages_by_id[point_id]["text"]) for point_id in passage_ids
    ])
    scores = bm25.get_scores(tokenize(question))
    keyword_hits = sorted(
        zip(passage_ids, scores, strict=True),
        key=lambda hit: hit[1],
        reverse=True,
    )
    keyword_ids = [
        point_id for point_id, score in keyword_hits if score > 0
    ][:candidate_limit]

    # Like a JavaScript Map keyed by point ID. Each list adds its vote.
    fused_scores = {}
    for ranked_ids in (dense_ids, keyword_ids):
        for rank, point_id in enumerate(ranked_ids, start=1):
            fused_scores[point_id] = fused_scores.get(point_id, 0.0) + 1 / (60 + rank)

    fused_ids = sorted(fused_scores, key=fused_scores.__getitem__, reverse=True)
    candidates = [passages_by_id[point_id] for point_id in fused_ids]
    return rerank_passages(question, candidates, settings)
