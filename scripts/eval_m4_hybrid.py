import json
from contextlib import closing
from pathlib import Path
from statistics import mean
from tempfile import gettempdir

from qdrant_client import QdrantClient

from capstone.rag.index import POLICY_COLLECTION
from capstone.rag.retrieval import retrieve_passages
from capstone.settings import PROJECT_ROOT, Settings
from eval_m4_dense import TOP_K, score_ranking


def main():
    eval_dir = PROJECT_ROOT / "data" / "shopsense" / "eval"
    golden_path = eval_dir / "m4_golden_questions.json"
    baseline_path = eval_dir / "m4_dense_baseline.json"
    output_path = eval_dir / "m4_hybrid_reranked.json"

    cases = json.loads(golden_path.read_text(encoding="utf-8-sig"))
    baseline = json.loads(baseline_path.read_text(encoding="utf-8-sig"))
    references = [(case["id"], case["expected_evidence"]) for case in cases]
    baseline_references = [
        (row["id"], row["expected_evidence"]) for row in baseline["results"]
    ]
    if (
        baseline["golden_file"] != golden_path.name
        or baseline["top_k"] != TOP_K
        or references != baseline_references
    ):
        raise SystemExit("The baseline does not match this evaluation set and cutoff.")

    db_path = Path(gettempdir()) / "shopsense-m4-qdrant-demo"
    settings = Settings()
    results = []

    with closing(QdrantClient(path=str(db_path))) as client:
        if not client.collection_exists(POLICY_COLLECTION):
            raise SystemExit(f"Missing collection {POLICY_COLLECTION} in {db_path}")

        for case, baseline_row in zip(cases, baseline["results"], strict=True):
            passages = retrieve_passages(
                case["question"], client, settings, candidate_limit=TOP_K
            )[:TOP_K]
            ranking = [(item["source"], item["section"]) for item in passages]
            expected = {
                (ref["source"], ref["section"]) for ref in case["expected_evidence"]
            }
            metrics = score_ranking(ranking, expected)
            results.append({
                "id": case["id"],
                "expected_evidence": case["expected_evidence"],
                "top_5": [
                    {"source": source, "section": section}
                    for source, section in ranking
                ],
                "metrics": metrics,
            })
            dense_recall = baseline_row["metrics"]["recall_at_5"]
            dense_rr = baseline_row["metrics"]["reciprocal_rank_at_5"]
            print(
                f"{case['id']}: recall@5 {dense_recall:.2f} -> "
                f"{metrics['recall_at_5']:.2f}, RR@5 {dense_rr:.2f} -> "
                f"{metrics['reciprocal_rank_at_5']:.2f}"
            )

    summary = {
        "precision_at_5": mean(row["metrics"]["precision_at_5"] for row in results),
        "recall_at_5": mean(row["metrics"]["recall_at_5"] for row in results),
        "mrr_at_5": mean(row["metrics"]["reciprocal_rank_at_5"] for row in results),
        "cases_with_all_evidence_at_5": sum(
            row["metrics"]["all_evidence_at_5"] for row in results
        ),
    }
    deltas = {
        metric: value - baseline["summary"][metric]
        for metric, value in summary.items()
    }
    report = {
        "method": "hybrid_rrf_reranked",
        "golden_file": golden_path.name,
        "top_k": TOP_K,
        "question_count": len(results),
        "summary": summary,
        "dense_baseline": baseline["summary"],
        "change_vs_dense": deltas,
        "results": results,
    }
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"summary": summary, "change_vs_dense": deltas}, indent=2))
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
