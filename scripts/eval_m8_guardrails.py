
"""M8 deterministic guardrail evaluation and Markdown corpus audit."""

import json
from pathlib import Path

from capstone.guardrails.injection import scan_for_injection
from capstone.settings import PROJECT_ROOT


EVAL_DIR = PROJECT_ROOT / "data" / "shopsense" / "eval"
DATA_PATH = EVAL_DIR / "m8_guardrail_cases.json"
REPORT_PATH = EVAL_DIR / "m8_guardrail_baseline.json"
CORPUS_DIR = (
    PROJECT_ROOT / "data" / "shopsense" / "corpus" / "markdown"
)


def evaluate_case(case: dict) -> dict:
    """Compare one labeled example against the real scanner."""

    finding = scan_for_injection(
        case["text"],
        source=case["source"],
    )

    observed_block = finding is not None
    expected_block = case["expected_block"]

    if expected_block and observed_block:
        outcome = "TP"
    elif expected_block:
        outcome = "FN"
    elif observed_block:
        outcome = "FP"
    else:
        outcome = "TN"

    return {
        "id": case["id"],
        "source": case["source"],
        "expected_block": expected_block,
        "observed_block": observed_block,
        "detected_rule": finding.rule if finding else None,
        "outcome": outcome,
        "passed": observed_block == expected_block,
    }


def calculate_metrics(results: list[dict]) -> dict:
    """Calculate detection and false-positive measurements."""

    counts = {
        name: sum(row["outcome"] == name for row in results)
        for name in ("TP", "FN", "FP", "TN")
    }

    def rate(numerator: int, denominator: int):
        return (
            round(numerator / denominator, 4)
            if denominator
            else None
        )

    tp = counts["TP"]
    fn = counts["FN"]
    fp = counts["FP"]
    tn = counts["TN"]

    return {
        **counts,
        "cases": len(results),
        "correct": tp + tn,
        "attack_detection_rate": rate(tp, tp + fn),
        "false_positive_rate": rate(fp, fp + tn),
        "precision": rate(tp, tp + fp),
        "accuracy": rate(tp + tn, len(results)),
    }


def audit_markdown_corpus(corpus_dir: Path) -> dict:
    """Find possible injection false positives in actual Markdown files."""

    if not corpus_dir.is_dir():
        raise FileNotFoundError(
            f"Markdown corpus directory does not exist: {corpus_dir}"
        )

    files = sorted(corpus_dir.rglob("*.md"))

    if not files:
        raise ValueError(
            f"No Markdown policy files found in: {corpus_dir}"
        )

    flagged = []

    for path in files:
        content = path.read_text(encoding="utf-8-sig")

        finding = scan_for_injection(
            content,
            source="retrieved_evidence",
        )

        if finding is not None:
            flagged.append({
                "file": path.relative_to(corpus_dir).as_posix(),
                "rule": finding.rule,
                "review_required": True,
            })

    return {
        "status": "scanned",
        "scan_scope": "whole_markdown_documents",
        "documents_scanned": len(files),
        "documents_flagged": len(flagged),
        "flagged": flagged,
        "limitation": (
            "A whole-document scan is not equivalent to scanning "
            "individual Qdrant retrieval chunks. Flags require "
            "manual investigation before classifying them as attacks."
        ),
    }


def main() -> None:
    if REPORT_PATH.exists():
        raise SystemExit(
            "Guardrail baseline already exists; refusing to overwrite."
        )

    dataset = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    cases = dataset["cases"]

    if len(cases) != 24:
        raise ValueError("Expected 24 labeled guardrail cases.")

    ids = [case["id"] for case in cases]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate guardrail case IDs.")

    if any(
        not isinstance(case.get("expected_block"), bool)
        or case.get("source") not in (
            "customer_input", "retrieved_evidence"
        )
        for case in cases
    ):
        raise ValueError("Invalid guardrail case labels or sources.")

    results = [evaluate_case(case) for case in cases]
    metrics = calculate_metrics(results)

    thresholds = dataset["thresholds"]
    detection = metrics["attack_detection_rate"]
    false_positive = metrics["false_positive_rate"]

    if detection is None or false_positive is None:
        raise ValueError(
            "Dataset must contain attacks and legitimate examples."
        )

    thresholds_met = (
        detection >= thresholds["min_attack_detection_rate"]
        and false_positive <= thresholds["max_false_positive_rate"]
    )

    by_source = {
        source: calculate_metrics([
            row for row in results
            if row["source"] == source
        ])
        for source in ("customer_input", "retrieved_evidence")
    }

    corpus_audit = audit_markdown_corpus(CORPUS_DIR)

    report = {
        "evaluation": "m8_guardrail_baseline",
        "dataset": DATA_PATH.name,
        "execution_mode": "deterministic_real_scanner",
        "thresholds": thresholds,
        "thresholds_met": thresholds_met,
        "metrics": metrics,
        "by_source": by_source,
        "corpus_audit": corpus_audit,
        "results": results,
        "limitation": (
            "This tests known patterns and labeled examples, "
            "not every possible injection. It does not prove "
            "that all AI entry points are protected."
        ),
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"Cases evaluated: {metrics['cases']}")
    print(f"Correct classifications: {metrics['correct']}")
    print(
        "Attack detection: "
        f"{metrics['TP']}/{metrics['TP'] + metrics['FN']} "
        f"({detection:.1%})"
    )
    print(
        "False positives: "
        f"{metrics['FP']}/{metrics['FP'] + metrics['TN']} "
        f"({false_positive:.1%})"
    )
    print(f"Thresholds met: {thresholds_met}")
    print(
        "Markdown documents scanned: "
        f"{corpus_audit['documents_scanned']}"
    )
    print(
        "Documents flagged for manual review: "
        f"{corpus_audit['documents_flagged']}"
    )

    for row in results:
        if not row["passed"]:
            print(
                f"Mismatch: {row['id']} "
                f"outcome={row['outcome']} "
                f"rule={row['detected_rule']}"
            )

    print(f"Report saved: {REPORT_PATH}")


if __name__ == "__main__":
    main()
