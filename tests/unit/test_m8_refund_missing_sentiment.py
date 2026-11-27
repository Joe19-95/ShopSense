from datetime import date

import pytest

from capstone.workflows import graph


@pytest.mark.parametrize(
    "sentiment,expected_route,expected_reasons",
    [
        ("calm", "execute", []),
        ("angry", "approval", ["angry_sentiment"]),
        (None, "manual_review", ["sentiment_unavailable"]),
    ],
)
def test_m8_refund_sentiment_guardrail(
    monkeypatch, sentiment, expected_route, expected_reasons
):
    monkeypatch.setattr(
        graph,
        "assess_damaged_refund",
        lambda **kwargs: {"status": "within_auto_limit"},
    )

    state = {
        "order_ref": "TEST-ORDER",
        "authenticated_customer_ref": "TEST-CUSTOMER",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "request_id": "TEST-REQUEST",
    }

    if sentiment is not None:
        state["sentiment"] = sentiment

    result = graph.assess_refund(state)

    assert result["next_step"] == expected_route
    assert result["review_reasons"] == expected_reasons

    assert graph.route_after_assessment(result) == expected_route


def test_m8_missing_sentiment_stops_refund_workflow(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        graph,
        "assess_damaged_refund",
        lambda **kwargs: {
            "status": "within_auto_limit",
            "order_ref": "TEST-ORDER",
            "provisional_amount_inr": "799.00",
        },
    )

    def forbidden_execution(**kwargs):
        pytest.fail("Refund must not execute without sentiment.")

    monkeypatch.setattr(
        graph,
        "request_damaged_refund",
        forbidden_execution,
    )

    db_path = tmp_path / "refunds.sqlite"

    workflow = graph.build_refund_graph(
        refund_db_path=db_path,
    )

    result = workflow.invoke(
        {
            "order_ref": "TEST-ORDER",
            "authenticated_customer_ref": "TEST-CUSTOMER",
            "delivered_on": date(2026, 11, 8),
            "reported_on": date(2026, 11, 9),
            "photo_verified": True,
            "request_id": "TEST-MISSING-SENTIMENT",
        },
        config={
            "configurable": {
                "thread_id": "missing-sentiment-test"
            }
        },
    )

    assert result["next_step"] == "manual_review"
    assert "sentiment_unavailable" in result["review_reasons"]
    assert "refund_result" not in result
    assert not result.get("__interrupt__")
    assert not db_path.exists()
