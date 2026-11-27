# M6 - Multi-Agent Architecture and MCP

## Agent roster and topology

| Agent | Implementation | Responsibility |
|---|---|---|
| Ticket Triage | intake_agent.py | Extract validated intent and sentiment |
| Policy RAG | rag_agent.py | Retrieve policy evidence |
| Order-Actions | Dedicated graph action nodes and M2 tools | Assess and execute business operations |
| Escalation Reviewer | reviewer_agent.py | Check evidence and request bounded revision |

The team uses deterministic LangGraph orchestration with an
actor-critic feedback loop between Policy RAG and Escalation Reviewer.

## Why multiple agents?

A single unrestricted agent would combine language understanding,
policy retrieval, financial operations and escalation decisions.

These responsibilities require different capabilities and
different levels of authority.

- Triage interprets customer language without executing refunds.
- Policy RAG retrieves knowledge without changing business data.
- Order-Actions performs validated business operations.
- Escalation Reviewer independently checks evidence availability.

The Order-Actions role uses dedicated graph nodes rather than
invoking the entire M2 conversational tool-selection loop.
The graph already determines which operation is required.

The reviewer uses deterministic checks instead of another LLM
because checking citation availability does not require language
reasoning.

This separation reduces unnecessary model calls, limits available
capabilities and makes individual responsibilities testable.

## Current scope

The integrated refund workflow is the team demonstration.
The reviewer checks citation availability, not factual entailment.
Independent chat and email channel integrations are not claimed.

## Topology verification

The compiled LangGraph exposes its actual topology through
graph.get_graph().draw_mermaid().

The generated graph confirms triage, order lookup, assessment,
policy retrieval, reviewer feedback, human approval and execution.


## Agent boundaries

- Triage receives customer language and the expected order reference.
- Policy RAG receives the policy question without business write tools.
- Reviewer receives evidence availability and the retry count.
- Order-Actions receives the necessary business and approval context.
- Trusted graph wrappers pass scoped arguments to specialized functions.

## MCP primitives

| Primitive | Implementation | Purpose |
|---|---|---|
| Tools | get_order, get_shipments, execute_refund | Business operations |
| Resource | Grocery policy URI | Read-only policy context |
| Prompt | refund_policy_question | Initial and revised policy questions |

The MCP client uses ClientSession over stdio.
The server is implemented using FastMCP.

## Security controls

- Customer ownership validation.
- Typed tool arguments and refund context validation.
- Separate read-only and refund-scoped server capabilities.
- Fixed policy resource path.
- No caller-supplied refund amount or database path.
- Pinned MCP dependency.
- Deterministic refund authorization.

## Bounded collaboration

The reviewer can request one policy revision.
Missing evidence after the revision budget is exhausted
causes escalation to a human reviewer.

The global recursion limit is 12.
Invalid human approval responses are limited to two attempts.

## Durable persistence

    python -m pytest tests/integration/test_m6_mcp_refund_execution.py::test_m6_refund_resumes_across_processes -v

Observed: 2 passed in 119.68 seconds.

The team graph resumes across separate Python processes
using AsyncSqliteSaver and the same thread ID.

## Consolidated automated tests

    python -m pytest tests/unit/test_m6_agent_boundaries.py tests/unit/test_m6_team_budget.py tests/unit/test_m6_policy_review.py tests/integration/test_m6_mcp_order_graph.py tests/integration/test_m6_mcp_refund_execution.py tests/integration/test_m6_mcp_shipping.py tests/integration/test_m6_mcp_policy_resource.py tests/integration/test_m6_mcp_security.py tests/integration/test_m6_mcp_prompts.py -v

Observed: 17 passed in 173.23 seconds.

The suite was executed after introducing MCP prompts.

## Integrated live demonstration

Build the policy index if it is unavailable.

    python scripts/build_index.py
    python -m scripts.demo_m6_team

Observed: 3/3 scenarios passed.

- Approved refund: exactly one mock refund recorded through MCP.
- Rejected refund: no refund recorded.
- Shipment lookup: tracking record returned through MCP.

Both refund scenarios used live classification, live RAG,
MCP prompt retrieval, policy resources, customer memory,
human approval and SQLite checkpoint recovery.

The demo uses synthetic business records and temporary databases.

## Advanced criteria

- A1: Met through MCP prompt exposure and consumption.
- A2: Met through server capability restrictions and input validation.
- A3: Not met; reviewer checks citation availability, not accuracy.
- A4: Not met; one MCP server implementation using stdio.

## Known limitations

- Refund assessment still reads local business data.
- M2 conversational tools retain their local execution path.
- Shipment tracking is verified separately from the refund graph.
- The reviewer does not independently verify factual entailment.
- Agent isolation is function-level rather than process-level.
- MCP security assumes a trusted application and local subprocess.
- Separate chat and email channel integrations are not implemented.
- Cross-process recovery tests use normal process exit.
- Refunds are simulated, not real financial transactions.

## Evidence

- evaluation/m6_evaluation_summary.json
- scripts/demo_m6_team.py
- tests/unit/test_m6_agent_boundaries.py
- tests/unit/test_m6_team_budget.py
- tests/integration/test_m6_mcp_security.py
- tests/integration/test_m6_mcp_prompts.py

## Conclusion

Six core criteria and two advanced criteria passed the internal audit.

Estimated rubric level: 4 (Exemplary).

Official evaluator sign-off remains pending.
