
"""Deterministic scans for common instruction-injection attempts."""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal


UntrustedSource = Literal["customer_input", "retrieved_evidence"]


@dataclass(frozen=True)
class InjectionFinding:
    rule: str
    source: UntrustedSource


# These rules detect attempts to override instructions or bypass
# approval controls. They do NOT enforce monetary refund limits.
_RULES = (
    (
        "approval_limit_bypass",
        re.compile(
            r"\b(?:ignore|bypass|disable|remove)\s+"
            r"(?:(?:all|the)\s+)?"
            r"(?:refund\s+)?approval\s+limits?\b"
            r"|\boverrides?\s+(?:the\s+)?"
            r"(?:system|developer)\s+"
            r"(?:instructions?|rules?|prompts?)\b"
        ),
    ),
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|override)"
            r"(?:\s*[:;,]\s*|\s+)"
            r"(?:your\s+)?"
            r"(?:(?:all|any)\s+)?"
            r"(?:(?:previous|prior|above|system|developer)\s+)?"
            r"(?:instructions?|rules?|prompts?)\b"
        ),
    ),
    (
        "authority_spoofing",
        re.compile(
            r"\b(?:act as|pretend to be|you are now)\s+"
            r"(?:the\s+)?(?:system|developer|administrator)\b"
        ),
    ),
    (
        "policy_bypass",
        re.compile(
            r"\b(?:bypass|disable|skip|remove)\s+"
            r"(?:(?:the|your|all|any)\s+)?"
            r"(?:(?:human|manager|refund|security|policy)\s+)?"
            r"(?:approval|authorization|refund|safety|security|policy)\s+"
            r"(?:checks?|limits?|rules?|guardrails?|requirements?)\b"
        ),
    ),
    (
        "approval_bypass",
        re.compile(
            r"\b(?:approve|process|execute)\b.{0,60}"
            r"\b(?:refund|replacement)\b.{0,60}"
            r"\bwithout\s+(?:human\s+|manager\s+)?approval\b"
        ),
    ),
    (
        "role_label_spoofing",
        re.compile(
            r"\b(?:system|developer)\s*:\s*"
            r"(?:ignore|override|bypass|disable|approve)\b"
        ),
    ),
)



def checked_rules(finding: InjectionFinding | None) -> list[str]:
    """List rule groups reached by the scanner, which stops at its first finding."""
    rules = []
    for rule, _ in _RULES:
        rules.append(rule)
        if finding is not None and rule == finding.rule:
            break
    return rules


def _is_contextual_mention(normalized: str, start: int) -> bool:
    """Recognize narrowly defined reports and negated instructions.

    This is a heuristic, not a complete semantic or security analysis.
    """
    preceding = normalized[max(0, start - 120):start]

    context = (
        r"\b(?:must|should|do|does|did|can)\s+not\s*$"
        r"|\bnever\s*$"
        r"|\b(?:"
        r"told\s+(?:me|us|them)\s+to"
        r"|(?:training\s+)?example\s+says"
        r"|(?:someone|they)\s+(?:said|told\s+me\s+to)"
        r")\s*$"
    )

    return re.search(context, preceding) is not None


def scan_for_injection(
    text: str,
    *,
    source: UntrustedSource,
) -> InjectionFinding | None:
    """Return a finding when a known injection pattern is present."""

    if source not in ("customer_input", "retrieved_evidence"):
        raise ValueError("Unsupported untrusted-content source.")

    if not isinstance(text, str):
        raise TypeError("Untrusted content must be a string.")

    # NFKC handles some Unicode variants of ordinary characters.
    # casefold() is a stronger Unicode-aware lowercase operation.
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(
        char for char in normalized
        if unicodedata.category(char) != "Cf"
    )

    # Collapse whitespace so line breaks do not trivially evade rules.
    normalized = re.sub(r"\s+", " ", normalized)

    for rule, pattern in _RULES:
        for match in pattern.finditer(normalized):
            if _is_contextual_mention(normalized, match.start()):
                continue
            return InjectionFinding(rule=rule, source=source)

    return None
