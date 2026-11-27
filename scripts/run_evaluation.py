import json
from contextlib import closing
from pathlib import Path
from tempfile import gettempdir

from qdrant_client import QdrantClient

from capstone.rag.answer import answer_policy_question
from capstone.rag.index import POLICY_COLLECTION
from capstone.settings import PROJECT_ROOT, Settings


EVAL_DIR = PROJECT_ROOT / "data" / "shopsense" / "eval"
GOLDEN_PATH = EVAL_DIR / "m8_golden_cases.json"
REPORT_PATH = EVAL_DIR / "m8_policy_baseline.json"


def score_policy_citations(
    citations: list[dict],
    expected_source: str,
) -> bool:
    """Check whether the required policy document was cited."""
    return any(
        citation.get("source") == expected_source
        for citation in citations
    )


def main() -> None:
    dataset = json.loads(
        GOLDEN_PATH.read_text(encoding="utf-8")
    )
    cases = dataset["cases"]

    if len(cases) < 20:
        raise ValueError("M8 requires at least 20 golden cases.")

    case_ids = [case["id"] for case in cases]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("Duplicate golden case IDs found.")

    policy_cases = [
        case
        for case in cases
        if case.get("expected", {}).get("evidence_source")
    ]

    if not policy_cases:
        raise ValueError("No policy-source cases found.")

    if REPORT_PATH.exists():
        raise SystemExit(
            "Baseline report already exists. "
            "Preserve it for before/after comparison."
        )

    db_path = Path(gettempdir()) / "shopsense-m4-qdrant-demo"

    if not db_path.exists():
        raise SystemExit(
            "Qdrant index missing. Run scripts/build_index.py first."
        )

    settings = Settings()
    results = []

    with closing(QdrantClient(path=str(db_path))) as client:
        if not client.collection_exists(POLICY_COLLECTION):
            raise SystemExit(
                "Policy collection missing. "
                "Run scripts/build_index.py first."
            )

        for case in policy_cases:
            question = case["input"]["message"]
            expected_source = case["expected"]["evidence_source"]

            actual = answer_policy_question(
                question,
                client,
                settings,
            )

            matched = score_policy_citations(
                actual["citations"],
                expected_source,
            )

            results.append({
                "id": case["id"],
                "question": question,
                "expected_source": expected_source,
                "actual_answer": actual["answer"],
                "actual_citations": actual["citations"],
                "citation_source_match": matched,
            })

            print(
                f"{case['id']}: citation_source_match={matched}"
            )

    matches = sum(
        result["citation_source_match"]
        for result in results
    )

    report = {
        "evaluation": "m8_policy_citation_baseline",
        "golden_file": GOLDEN_PATH.name,
        "metric": "expected_citation_source_present",
        "total_golden_cases": len(cases),
        "evaluated_cases": len(results),
        "not_evaluated": len(cases) - len(results),
        "citation_matches": matches,
        "citation_match_rate": matches / len(results),
        "results": results,
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"\nCitation matches: {matches}/{len(results)}")
    print(f"Report saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()