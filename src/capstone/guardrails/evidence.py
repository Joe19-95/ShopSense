from capstone.guardrails.injection import scan_for_injection


class RetrievedEvidenceRejected(ValueError):
    """Retrieved policy evidence failed an integrity check."""


def validate_retrieved_evidence(passages: list[dict]) -> None:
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
