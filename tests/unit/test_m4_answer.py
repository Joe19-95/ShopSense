import json
from unittest.mock import Mock
import pytest
from capstone.rag import answer

@pytest.mark.parametrize("fenced", [False, True], ids=["plain", "fenced"])
def test_answer_uses_reranked_evidence_order_and_resolves_citation(monkeypatch, fenced):
    electronics = {
        "source": "category-electronics.md",
        "section": "4.2.3",
        "text": "Opened change-of-mind returns carry a 15% restocking fee.",
    }
    general = {
        "source": "returns-policy.md",
        "section": "2.3",
        "text": "See the applicable category policy.",
    }
    monkeypatch.setattr(
        answer, "retrieve_passages", Mock(return_value=[electronics, general])
    )
    model_response = json.dumps({
        "answer": "The restocking fee is 15% for an opened change-of-mind return.",
        "citation_ids": [1],
    })
    if fenced:
        model_response = f"```json\n{model_response}\n```"

    model = Mock(return_value=model_response)
    monkeypatch.setattr(answer, "generate_text", model)

    question = "What fee applies to opened headphones?"
    result = answer.answer_policy_question(question, Mock(), Mock())

    messages, _ = model.call_args.args
    payload = json.loads(messages[1]["content"])
    assert payload["question"] == question
    assert [item["source"] for item in payload["evidence"]] == [
        "category-electronics.md",
        "returns-policy.md",
    ]
    assert result["citations"][0]["section"] == "4.2.3"
    
@pytest.mark.parametrize(
    "model_response",
    [
        pytest.param("this is not JSON", id="malformed-json"),
        pytest.param(
            '{"answer": "There is a fee of 500 rupees.", "citation_ids": [99]}',
            id="citation-outside-supplied-evidence",
        ),
        pytest.param(
            '{"answer": "The policy does not say.", "citation_ids": []}',
            id="model-reports-insufficient-evidence",
        ),
    ],
)
def test_answer_abstains_when_model_response_has_no_usable_citations(
    monkeypatch, model_response
):
    passage = {
        "source": "category-electronics.md",
        "section": "4.2.3",
        "text": "Opened change-of-mind returns carry a 15% restocking fee.",
    }
    monkeypatch.setattr(
        answer, "retrieve_passages", Mock(return_value=[passage])
    )
    monkeypatch.setattr(
        answer, "generate_text", Mock(return_value=model_response)
    )

    result = answer.answer_policy_question(
        "What fee applies to opened headphones?", Mock(), Mock()
    )

    assert result == {
        "answer": "I couldn't find enough policy evidence to answer that.",
        "citations": [],
    }