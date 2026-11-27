import asyncio
from datetime import date

import pytest
from langgraph.types import Command
from litellm.exceptions import ServiceUnavailableError

from capstone.workflows import graph
from capstone.mcp import client, reliability
from capstone.settings import Settings


@pytest.mark.parametrize(
    "operation",
    ["triage", "policy", "prompt", "resource", "refund"],
)
def test_workflow_dependency_failure(
    monkeypatch, tmp_path, operation
):
    db_path = tmp_path / "refunds.sqlite"
    calls = []

    settings = Settings(
        _env_file=None,
        llm_model="test/model",
        llm_api_key="test-key",
    )

    def unavailable(*args, **kwargs):
        raise ServiceUnavailableError(
            message="Simulated provider outage",
            model="test/model",
            llm_provider="test",
        )

    async def unavailable_mcp(*args, **kwargs):
        raise reliability.MCPDependencyUnavailable(
            "Simulated MCP outage"
        )

    async def refund_timeout(*args, **kwargs):
        calls.append(1)
        raise TimeoutError("Refund outcome unknown")

    monkeypatch.setattr(reliability, "_BREAKERS", {})

    monkeypatch.setattr(
        graph,
        "assess_damaged_refund",
        lambda **kwargs: {
            "status": "requires_approval",
            "order_ref": "ORDER-A",
            "provisional_amount_inr": "2001.00",
        },
    )

    monkeypatch.setattr(
        graph, "triage_refund_ticket", unavailable
    )

    monkeypatch.setattr(
        client, "get_policy_prompt_over_mcp", unavailable_mcp
    )

    monkeypatch.setattr(
        client, "read_grocery_policy_over_mcp", unavailable_mcp
    )

    monkeypatch.setattr(client, "_call_tool", refund_timeout)

    workflow = graph.build_refund_graph(
        refund_db_path=db_path,
        intake_settings=settings if operation == "triage" else None,
        policy_answerer=(
            unavailable if operation in ("policy", "prompt")
            else None
        ),
        use_mcp_prompts=operation == "prompt",
        use_mcp_policy=operation == "resource",
        use_mcp_refunds=operation == "refund",
    )

    state = {
        "request_id": "REQ-M7-FAILURE",
        "order_ref": "ORDER-A",
        "authenticated_customer_ref": "CUSTOMER-A",
        "message": "Refund my damaged groceries.",
        "delivered_on": date(2026, 11, 8),
        "reported_on": date(2026, 11, 9),
        "photo_verified": True,
        "sentiment": "calm",
        "review_reasons": [],
    }

    config = {
        "configurable": {"thread_id": operation}
    }

    async def run():
        result = await workflow.ainvoke(
            state, config=config
        )

        if operation == "refund":
            assert result.get("__interrupt__")
            assert not calls

            result = await workflow.ainvoke(
                Command(resume="approve"),
                config=config,
                context=graph.ReviewerContext(
                    approver_role="team_lead"
                ),
            )

        return result

    result = asyncio.run(run())

    assert result["used_fallback"] is True
    assert result["next_step"] == "manual_review"
    assert not result.get("__interrupt__")
    assert not db_path.exists()

    if operation == "refund":
        assert calls == [1]
        assert result["refund_result"]["status"] == (
            "outcome_unconfirmed"
        )
    else:
        assert not calls
        assert "refund_result" not in result
