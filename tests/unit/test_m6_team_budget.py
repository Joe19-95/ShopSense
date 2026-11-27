import asyncio
import json

from datetime import date
from unittest.mock import AsyncMock, Mock

from langgraph.types import Command

from capstone.settings import Settings
from capstone.memory.long_term import save_resolution_preference
from capstone.mcp import client
from capstone.workflows import graph as refund_graph


def test_full_team_escalates_when_revision_budget_exhausted(
    monkeypatch, tmp_path
):
    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    monkeypatch.setattr(
        "capstone.agents.intake_agent.generate_text",
        lambda *args, **kwargs: json.dumps({
            "issue_type": "refund_request",
            "order_id": "ORDER-A",
            "sentiment": "angry",
            "urgency": "medium",
        }),
    )

    monkeypatch.setattr(
        refund_graph,
        "assess_damaged_refund",
        lambda **kwargs: {
            "status": "requires_approval",
            "order_ref": "ORDER-A",
            "provisional_amount_inr": "2001.00",
        },
    )

    lookup = AsyncMock(return_value={
        "status": "found",
        "order_ref": "ORDER-A",
    })

    policy_resource = AsyncMock(return_value={
        "uri": "shopsense://policies/groceries",
        "text": "Grocery damage policy.",
    })

    execute = AsyncMock()

    monkeypatch.setattr(client, "get_order_over_mcp", lookup)
    monkeypatch.setattr(
        client, "read_grocery_policy_over_mcp", policy_resource
    )
    monkeypatch.setattr(client, "execute_refund_over_mcp", execute)

    answer_policy = Mock(return_value={"citations": []})

    memory = tmp_path / "memory.sqlite"
    refunds = tmp_path / "refunds.sqlite"

    save_resolution_preference(
        memory,
        authenticated_customer_ref="CUSTOMER-A",
        preference="replacement",
    )

    workflow = refund_graph.build_refund_graph(
        intake_settings=settings,
        refund_db_path=refunds,
        customer_memory_db_path=memory,
        policy_answerer=answer_policy,
        use_mcp_orders=True,
        use_mcp_refunds=True,
        use_mcp_policy=True,
    )

    config = {"configurable": {"thread_id": "m6-budget"}}

    async def run():
        paused = await workflow.ainvoke(
            {
                "message": "I am furious! Refund order ORDER-A.",
                "request_id": "REQ-A",
                "order_ref": "ORDER-A",
                "authenticated_customer_ref": "CUSTOMER-A",
                "delivered_on": date(2026, 11, 8),
                "reported_on": date(2026, 11, 9),
                "photo_verified": True,
            },
            config=config,
        )

        pending, = paused["__interrupt__"]

        assert paused["policy_retry_count"] == 1
        assert paused["policy_review_route"] == "human_review"
        assert "policy_citations_missing" in pending.value["review_reasons"]
        assert pending.value["customer_resolution_preference"] == "replacement"
        assert answer_policy.call_count == 2

        retry = await workflow.ainvoke(
            Command(resume="invalid"),
            config=config,
        )

        assert retry["invalid_approval_attempts"] == 1
        assert retry.get("__interrupt__")

        done = await workflow.ainvoke(
            Command(resume="invalid"),
            config=config,
        )

        assert done["invalid_approval_attempts"] == 2
        assert done["approval_error"] == "approval_retry_limit_reached"
        assert not done.get("__interrupt__")
        assert "refund_result" not in done

    asyncio.run(run())

    lookup.assert_awaited_once()
    policy_resource.assert_awaited_once()
    execute.assert_not_awaited()

    assert answer_policy.call_count == 2
    assert not refunds.exists()
