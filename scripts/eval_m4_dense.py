import json
from contextlib import closing
from pathlib import Path
from statistics import mean
from tempfile import gettempdir

from qdrant_client import QdrantClient

from capstone.rag.embeddings import embed_texts
from capstone.rag.index import EMBEDDING_BATCH_SIZE, POLICY_COLLECTION
from capstone.settings import PROJECT_ROOT, Settings


TOP_K = 5


def score_ranking(ranking, expected):
    relevant_ranks = [
        rank
        for rank, reference in enumerate(ranking, start=1)
        if reference in expected
    ]
    found = expected.intersection(ranking)

    return {
        "precision_at_5": len(found) / TOP_K,
        "recall_at_5": len(found) / len(expected),
        "reciprocal_rank_at_5": 1 / relevant_ranks[0] if relevant_ranks else 0.0,
        "all_evidence_at_5": found == expected,
    }


def main():
    eval_dir = PROJECT_ROOT / "data" / "shopsense" / "eval"
    golden_path = eval_dir / "m4_golden_questions.json"
    output_path = eval_dir / "m4_dense_baseline.json"
    cases = json.loads(golden_path.read_text(encoding="utf-8-sig"))
    settings = Settings()
    db_path = Path(gettempdir()) / "shopsense-m4-qdrant-demo"
    results = []

    with closing(QdrantClient(path=str(db_path))) as client:
        if not client.collection_exists(POLICY_COLLECTION):
            raise SystemExit(f"Missing collection {POLICY_COLLECTION} in {db_path}")

        for start in range(0, len(cases), EMBEDDING_BATCH_SIZE):
            batch = cases[start:start + EMBEDDING_BATCH_SIZE]
            vectors = embed_texts(
                [case["question"] for case in batch], settings=settings
            )

            for case, vector in zip(batch, vectors, strict=True):
                points = client.query_points(
                    collection_name=POLICY_COLLECTION,
                    query=vector,
                    limit=TOP_K,
                    with_payload=True,
                ).points
                ranking = [
                    (point.payload["source"], point.payload["section"])
                    for point in points
                ]
                expected = {
                    (ref["source"], ref["section"])
                    for ref in case["expected_evidence"]
                }
                metrics = score_ranking(ranking, expected)
                results.append({
                    "id": case["id"],
                    "expected_evidence": case["expected_evidence"],
                    "top_5": [
                        {"source": source, "section": section, "score": point.score}
                        for (source, section), point in zip(ranking, points, strict=True)
                    ],
                    "metrics": metrics,
                })
                print(
                    f"{case['id']}: recall@5={metrics['recall_at_5']:.2f}, "
                    f"RR@5={metrics['reciprocal_rank_at_5']:.2f}"
                )

    summary = {
        "precision_at_5": mean(row["metrics"]["precision_at_5"] for row in results),
        "recall_at_5": mean(row["metrics"]["recall_at_5"] for row in results),
        "mrr_at_5": mean(row["metrics"]["reciprocal_rank_at_5"] for row in results),
        "cases_with_all_evidence_at_5": sum(
            row["metrics"]["all_evidence_at_5"] for row in results
        ),
    }
    report = {
        "method": "dense",
        "golden_file": golden_path.name,
        "top_k": TOP_K,
        "question_count": len(results),
        "summary": summary,
        "results": results,
    }
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
