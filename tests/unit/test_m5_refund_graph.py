from datetime import date
import sqlite3
import pytest
from contextlib import closing
from capstone.tools import actions
from langgraph.types import Command
from capstone.workflows.graph import ReviewerContext, build_refund_graph
import json
from functools import partial
from unittest.mock import Mock

from capstone.rag.answer import answer_policy_question
from capstone.memory.long_term import save_resolution_preference
from capstone.settings import Settings

@pytest.mark.parametrize(
    ("amount", "sentiment", "expected_status", "expected_next_step", "review_decision"),
    [
        ("799.00", "calm", "within_auto_limit", "execute", None),
        ("2001.00", "calm", "requires_approval", "approval", "reject"),
        ("2001.00", "calm", "requires_approval", "approval", "approve"),
        ("2001.00", "calm", "requires_approval", "approval", "maybe"),
        ("799.00", "angry", "within_auto_limit", "approval", "approve"),
        ("2001.00", "angry", "requires_approval", "approval", "approve"),
    ],
    ids=[
        "eligible-low-value",
        "reviewer-rejects",
        "reviewer-approves",
        "reviewer-exhausts-retry-limit",
        "angry-customer-under-cap",
        "angry-customer-over-cap",
    ],
)
def test_m5_graph_records_refund_decision(
    monkeypatch, tmp_path, amount, sentiment, expected_status,
    expected_next_step, review_decision,
):
    order = {
        "order_ref": "ORDER-A",
        "customer_ref": "CUSTOMER-A",
        "sku": "SKU-A",
        "order_value_inr": amount,
    }
    monkeypatch.setattr(actions, "get_order", lambda _: order)
    monkeypatch.setattr(actions, "get_refunds", lambda _: [])
    monkeypatch.setattr(actions, "get_product", lambda _: {"category": "Groceries"})
    monkeypatch.setattr(
        actions, "get_category_policy", lambda _: {"defect_claim_days": 2}
    )
    monkeypatch.setattr(actions, "get_refund_rule", lambda _: {"refund_pct": 100})
    monkeypatch.setattr(
        actions, "get_auto_refund_authority", lambda: {"max_refund_inr": 2000}
    )
    monkeypatch.setattr(
        actions, "get_customer_profile", lambda _: {"automated_refunds_allowed": True}
    )

    refund_db_path = tmp_path / "refunds.sqlite"
    graph_input = {
        "order_ref": "ORDER-A",
        "authenticated_customer_ref": "CUSTOMER-A",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "request_id": "REQ-M5-TEST-1",
    }

    intake_settings = None
    if sentiment == "angry":
        intake_settings = Settings(
            _env_file=None, llm_model="test/model", llm_api_key="test-key"
        )
        monkeypatch.setattr(
            "capstone.agents.intake_agent.generate_text",
            lambda *args, **kwargs: json.dumps(
                {
                    "issue_type": "refund_request",
                    "order_id": "ORDER-A",
                    "sentiment": "angry",
                    "urgency": "medium",
                }
            ),
        )
        graph_input["message"] = (
            "I'm furious that my groceries arrived damaged. "
            "Refund order ORDER-A."
        )
    else:
        graph_input["sentiment"] = sentiment
    customer_memory_db_path = None
    if sentiment == "angry":
        customer_memory_db_path = tmp_path / "customer-memory.sqlite"
        save_resolution_preference(
            customer_memory_db_path,
            authenticated_customer_ref="CUSTOMER-A",
            preference="replacement",
        )
        save_resolution_preference(
            customer_memory_db_path,
            authenticated_customer_ref="CUSTOMER-B",
            preference="refund",
        )
    policy_answerer = None
    if sentiment == "angry":
        monkeypatch.setattr(
            "capstone.rag.answer.retrieve_passages",
            lambda *args, **kwargs: [
                {
                    "source": "category-groceries.md",
                    "section": "5. Hazardous, Perishable, and Chilled Handling Rules",
                    "text": "A damaged grocery claim requires a verified photo.",
                }
            ],
        )
        monkeypatch.setattr(
            "capstone.rag.answer.generate_text",
            lambda *args, **kwargs: json.dumps(
                {
                    "answer": "A damaged grocery claim requires a verified photo.",
                    "citation_ids": [1],
                }
            ),
        )
        policy_answerer = partial(
            answer_policy_question, client=Mock(), settings=intake_settings
        )
    graph = build_refund_graph(
        refund_db_path=refund_db_path,
        intake_settings=intake_settings,
        policy_answerer=policy_answerer,
        customer_memory_db_path=customer_memory_db_path,
    )
    config = {"configurable": {"thread_id": "refund-test-1"}}
    result = graph.invoke(graph_input, config=config)

    if sentiment == "angry":
        assert result["triage_status"] == "ready"
        assert result["sentiment"] == "angry"
    
    assert result["assessment"]["status"] == expected_status
    assert result["assessment"]["provisional_amount_inr"] == amount
    assert result["next_step"] == expected_next_step
    assert "approval_decision" not in result

    if expected_next_step == "approval":
        pending, = result["__interrupt__"]
        expected_prompt = {"order_ref": "ORDER-A", "amount_inr": amount}
        expected_reasons = []
        if sentiment == "angry":
            expected_reasons.append("angry_sentiment")
        if expected_status == "requires_approval":
            expected_reasons.append("above_auto_limit")
        expected_prompt["review_reasons"] = expected_reasons
        if sentiment == "angry":
            expected_prompt["customer_resolution_preference"] = "replacement"
            expected_prompt["policy_citations"] = [
                {
                    "source": "category-groceries.md",
                    "section": "5. Hazardous, Perishable, and Chilled Handling Rules",
                    "page_number": None,
                }
            ]
        assert pending.value == expected_prompt
        assert pending.value == expected_prompt
        assert not refund_db_path.exists()

        monkeypatch.setattr(
            "capstone.tools.lookups.load_refund_authorities",
            lambda: [
                {
                    "approver": "team_lead",
                    "max_refund_inr": 10000,
                    "is_human": True,
                }
            ],
        )
        result = graph.invoke(
            Command(resume=review_decision),
            config=config,
            context=ReviewerContext(approver_role="team_lead"),
        )
        if review_decision == "maybe":
            assert result["invalid_approval_attempts"] == 1
            retry_prompt, = result["__interrupt__"]
            assert retry_prompt.value["approval_error"] == "invalid_approval_response"
            assert not refund_db_path.exists()

            result = graph.invoke(Command(resume="maybe"), config=config)

            assert result["invalid_approval_attempts"] == 2
            assert result["approval_error"] == "approval_retry_limit_reached"
            assert not result.get("__interrupt__")
            assert "approval_decision" not in result
            assert "refund_result" not in result
            assert not refund_db_path.exists()
            return

        assert result["approval_decision"] == review_decision

    assert not result.get("__interrupt__")

    if review_decision == "reject":
        assert "refund_result" not in result
        assert not refund_db_path.exists()
        return

    assert result["refund_result"]["status"] == "mock_refund_processed"
    with closing(sqlite3.connect(refund_db_path)) as connection:
        rows = connection.execute(
            "SELECT order_ref, amount_inr, status FROM mock_refunds"
        ).fetchall()
    assert rows == [("ORDER-A", amount, "processed")]