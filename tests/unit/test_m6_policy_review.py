from datetime import date

import pytest

from capstone.workflows import graph as refund_graph


@pytest.mark.parametrize(
    ("citation_counts", "expected_retries", "missing_citations"),
    [([1], 0, False), ([0, 1], 1, False), ([0, 0], 1, True)],
)
def test_m6_policy_review_before_human_approval(
    monkeypatch, tmp_path, citation_counts, expected_retries, missing_citations
):
    monkeypatch.setattr(
        refund_graph,
        "assess_damaged_refund",
        lambda **_: {
            "order_ref": "ORDER-A",
            "status": "requires_approval",
            "provisional_amount_inr": "2001.00",
        },
    )
    citation = {"source": "grocery.md", "section": "5", "page_number": None}
    counts = iter(citation_counts)
    questions = []

    def answer_policy(question):
        questions.append(question)
        return {"citations": [citation] * next(counts)}

    db_path = tmp_path / "refunds.sqlite"
    workflow = refund_graph.build_refund_graph(
        refund_db_path=db_path, policy_answerer=answer_policy
    )
    result = workflow.invoke(
        {
            "request_id": "REQ-A",
            "order_ref": "ORDER-A",
            "authenticated_customer_ref": "CUSTOMER-A",
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
            "sentiment": "calm",
        },
        config={"configurable": {"thread_id": "m6-review"}},
    )

    pending, = result["__interrupt__"]
    assert pending.value["amount_inr"] == "2001.00"
    assert len(questions) == expected_retries + 1
    assert len(set(questions)) == len(questions)
    assert result["policy_retry_count"] == expected_retries
    assert pending.value.get("policy_citations", []) == (
        [] if missing_citations else [citation]
    )
    assert ("policy_citations_missing" in pending.value["review_reasons"]) == missing_citations
    assert not db_path.exists()
