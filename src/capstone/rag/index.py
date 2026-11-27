from qdrant_client import QdrantClient, models

from capstone.rag.chunking import PolicyChunk
from capstone.rag.embeddings import embed_texts
from capstone.settings import Settings


POLICY_COLLECTION = "shopsense_policies_m3"
VECTOR_SIZE = 3072
EMBEDDING_BATCH_SIZE = 8


def index_policy_chunks(
    client: QdrantClient,
    chunks: list[PolicyChunk],
    *,
    settings: Settings,
) -> int:
    if not chunks:
        raise ValueError("No policy passages to index.")

    points = []
    for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        batch = chunks[start:start + EMBEDDING_BATCH_SIZE]
        vectors = embed_texts([chunk.text for chunk in batch], settings=settings)

        for chunk, vector in zip(batch, vectors, strict=True):
            if len(vector) != VECTOR_SIZE:
                raise ValueError(f"Unexpected vector size for {chunk.chunk_id}.")

            points.append(
                models.PointStruct(
                    id=chunk.chunk_id,
                    vector=vector,
                    payload={
                        "source": chunk.source,
                        "section": chunk.section,
                        "page_number": chunk.page_number,
                        "text": chunk.text,
                        "embedding_model": settings.embedding_model,
                    },
                )
            )

    if not client.collection_exists(POLICY_COLLECTION):
        client.create_collection(
            collection_name=POLICY_COLLECTION,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

    client.upsert(collection_name=POLICY_COLLECTION, points=points, wait=True)
    return len(points)