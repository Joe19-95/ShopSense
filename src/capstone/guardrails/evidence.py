from capstone.guardrails.injection import scan_for_injection
from capstone.observability.learning import learning_step


class RetrievedEvidenceRejected(ValueError):
    """Retrieved policy evidence failed an integrity check."""


def validate_retrieved_evidence(passages: list[dict]) -> None:
    with learning_step("evidence_guard") as step:
        if step is not None:
            step["details"] = {
                "passages_received": len(passages),
                "checks": ["Source, section, and text fields", "Prompt injection"],
            }
        try:
            _validate_passages(passages)
        except RetrievedEvidenceRejected as error:
            if step is not None:
                step["details"]["rejected_by"] = str(error)
            raise
        if step is not None:
            step["output"] = f"{len(passages)} passages passed field and injection checks"


def _validate_passages(passages: list[dict]) -> None:
    for passage in passages:
        if not isinstance(passage, dict):
            raise RetrievedEvidenceRejected("invalid_evidence_field")

        for field in ("source", "section", "text"):
            value = passage.get(field)

            if not isinstance(value, str):
                raise RetrievedEvidenceRejected("invalid_evidence_field")

            finding = scan_for_injection(
                value,
                source="retrieved_evidence",
            )

            if finding is not None:
                raise RetrievedEvidenceRejected(finding.rule)
