from datetime import date
from unittest.mock import Mock

import pytest

from capstone.workflows import graph
from capstone.settings import Settings


def refund_input():
    return {
        "order_ref": "ORDER-A",
        "authenticated_customer_ref": "CUSTOMER-A",
        "request_id": "REQ-ROUTING",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "sentiment": "calm",
    }


@pytest.mark.parametrize(
    ("status", "expected_route"),
    [
        ("order_not_found", "stop"),
        ("policy_not_found", "stop"),
        ("needs_review", "manual_review"),
    ],
)
def test_m5_blocked_assessment_never_executes(
    monkeypatch, tmp_path, status, expected_route
):
    monkeypatch.setattr(
        graph,
        "assess_damaged_refund",
        Mock(return_value={"status": status}),
    )

    execute = Mock(side_effect=AssertionError("Refund must not execute"))
    monkeypatch.setattr(graph, "request_damaged_refund", execute)

    db = tmp_path / "refunds.sqlite"
    workflow = graph.build_refund_graph(refund_db_path=db)

    result = workflow.invoke(
        refund_input(),
        config={"configurable": {"thread_id": "routing-test"}},
    )

    assert result["next_step"] == expected_route
    assert not result.get("__interrupt__")
    assert "refund_result" not in result
    execute.assert_not_called()
    assert not db.exists()


@pytest.mark.parametrize(
    ("issue_type", "order_id", "expected_status"),
    [
        ("refund_request", "ORDER-B", "order_mismatch"),
        ("product_information", "ORDER-A", "not_a_refund"),
    ],
)
def test_m5_invalid_triage_stops_before_assessment(
    monkeypatch, tmp_path, issue_type, order_id, expected_status
):
    import json

    monkeypatch.setattr(
        "capstone.agents.intake_agent.generate_text",
        Mock(return_value=json.dumps({
            "issue_type": issue_type,
            "order_id": order_id,
            "sentiment": "calm",
            "urgency": "medium",
        })),
    )

    assess = Mock(side_effect=AssertionError("Assessment must not run"))
    execute = Mock(side_effect=AssertionError("Refund must not execute"))

    monkeypatch.setattr(graph, "assess_damaged_refund", assess)
    monkeypatch.setattr(graph, "request_damaged_refund", execute)

    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    db = tmp_path / "refunds.sqlite"
    workflow = graph.build_refund_graph(
        refund_db_path=db,
        intake_settings=settings,
    )

    result = workflow.invoke(
        {**refund_input(), "message": "Customer support request"},
        config={"configurable": {"thread_id": "triage-test"}},
    )

    assert result["triage_status"] == expected_status
    assert not result.get("__interrupt__")
    assess.assert_not_called()
    execute.assert_not_called()
    assert not db.exists()
