from datetime import date
from unittest.mock import Mock
import json

from capstone.settings import Settings
from capstone.workflows import graph as refund_graph


def test_specialized_agents_receive_scoped_inputs(monkeypatch, tmp_path):
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    message = "Please refund my damaged groceries in ORDER-A."

    monkeypatch.setattr(
        "capstone.agents.intake_agent.generate_text",
        lambda *args, **kwargs: json.dumps({
            "issue_type": "refund_request",
            "order_id": "ORDER-A",
            "sentiment": "calm",
            "urgency": "medium",
        }),
    )

    triage = Mock(wraps=refund_graph.triage_refund_ticket)
    rag = Mock(wraps=refund_graph.get_refund_policy_evidence)
    reviewer = Mock(wraps=refund_graph.review_policy_evidence)

    monkeypatch.setattr(refund_graph, "triage_refund_ticket", triage)
    monkeypatch.setattr(refund_graph, "get_refund_policy_evidence", rag)
    monkeypatch.setattr(refund_graph, "review_policy_evidence", reviewer)

    assessment = Mock(return_value={
        "status": "requires_approval",
        "order_ref": "ORDER-A",
        "provisional_amount_inr": "2001.00",
    })

    monkeypatch.setattr(
        refund_graph, "assess_damaged_refund", assessment
    )

    answer_policy = Mock(return_value={
        "citations": [{
            "source": "category-groceries.md",
            "section": "4",
            "page_number": None,
        }]
    })

    db_path = tmp_path / "refunds.sqlite"

    workflow = refund_graph.build_refund_graph(
        intake_settings=settings,
        refund_db_path=db_path,
        policy_answerer=answer_policy,
    )

    result = workflow.invoke(
        {
            "message": message,
            "order_ref": "ORDER-A",
            "authenticated_customer_ref": "CUSTOMER-A",
            "request_id": "REQ-A",
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
        },
        config={"configurable": {"thread_id": "m6-boundaries"}},
    )

    triage.assert_called_once_with(
        message=message,
        expected_order_ref="ORDER-A",
        settings=settings,
    )

    question = (
        "What evidence is required for a damaged grocery refund, "
        "and when does it need human approval?"
    )

    rag.assert_called_once_with(question, answer_policy)
    answer_policy.assert_called_once_with(question)

    reviewer.assert_called_once_with(
        has_citations=True,
        retries_used=0,
    )

    assessment.assert_called_once_with(
        order_ref="ORDER-A",
        authenticated_customer_ref="CUSTOMER-A",
        delivered_on=date(2026, 11, 8),
        reported_on=date(2026, 11, 9),
        photo_verified=True,
    )

    assert result["triage_status"] == "ready"
    assert result["policy_review_route"] == "human_review"
    assert result.get("__interrupt__")
    assert "refund_result" not in result
    assert not db_path.exists()
