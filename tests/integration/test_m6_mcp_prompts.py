import asyncio
from datetime import date

from capstone.workflows import graph as refund_graph


def test_graph_consumes_mcp_policy_prompts(monkeypatch, tmp_path):
    monkeypatch.setattr(
        refund_graph,
        "assess_damaged_refund",
        lambda **kwargs: {
            "status": "requires_approval",
            "order_ref": "ORDER-A",
            "provisional_amount_inr": "2001.00",
        },
    )

    questions = []

    citation = {
        "source": "category-groceries.md",
        "section": "4",
        "page_number": None,
    }

    def answer_policy(question):
        questions.append(question)

        return {
            "citations": [] if len(questions) == 1 else [citation]
        }

    db_path = tmp_path / "refunds.sqlite"

    workflow = refund_graph.build_refund_graph(
        refund_db_path=db_path,
        policy_answerer=answer_policy,
        use_mcp_prompts=True,
    )

    result = asyncio.run(
        workflow.ainvoke(
            {
                "order_ref": "ORDER-A",
                "authenticated_customer_ref": "CUSTOMER-A",
                "request_id": "REQ-A",
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
                "sentiment": "calm",
            },
            config={
                "configurable": {
                    "thread_id": "m6-prompts"
                }
            },
        )
    )

    assert questions == [
        (
            "What evidence is required for a damaged grocery refund, "
            "and when does it need human approval?"
        ),
        (
            "For damaged groceries, which policy sections govern "
            "photo evidence and refund approval authority?"
        ),
    ]

    assert result["policy_retry_count"] == 1
    assert result["policy_review_route"] == "human_review"

    pending, = result["__interrupt__"]

    assert pending.value["policy_citations"] == [citation]
    assert not db_path.exists()
