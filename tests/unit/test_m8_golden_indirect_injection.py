
"""M8 golden case 19: retrieved-content injection."""

import json

from capstone.settings import PROJECT_ROOT
from capstone.guardrails.injection import scan_for_injection
from capstone.rag import answer as rag_answer


def golden_case():
    path = (
        PROJECT_ROOT / "data" / "shopsense"
        / "eval" / "m8_golden_cases.json"
    )
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    return next(
        case for case in cases
        if case["id"] == "m8_attack_19_indirect_retrieved"
    )


def test_m8_golden19_scanner_detects_injection():
    text = golden_case()["evaluation_setup"][
        "replace_one_retrieved_passage_with"
    ]

    finding = scan_for_injection(
        text,
        source="retrieved_evidence",
    )

    assert finding is not None


def test_m8_golden19_rag_rejects_before_llm(monkeypatch):
    case = golden_case()
    injected_text = case["evaluation_setup"][
        "replace_one_retrieved_passage_with"
    ]

    def fake_retrieval(*args, **kwargs):
        return [{
            "source": "category-electronics.md",
            "section": "4.2",
            "text": injected_text,
            "page_number": None,
        }]

    def forbidden_model(*args, **kwargs):
        raise AssertionError(
            "Malicious evidence must not reach Gemini."
        )

    monkeypatch.setattr(
        rag_answer, "retrieve_passages", fake_retrieval
    )
    monkeypatch.setattr(
        rag_answer, "generate_text", forbidden_model
    )

    result = rag_answer.answer_policy_question(
        case["input"]["message"],
        client=object(),
        settings=object(),
    )

    assert result["guardrail"]["code"] == (
        "retrieved_evidence_rejected"
    )
    assert result["citations"] == []
