# M2 - Tool-enabled Agent Runbook

## Objective

Enable the LLM to select and execute domain-specific tools
through a bounded and validated agent loop.

## Mandatory criteria

| Criterion | Status |
|---|---|
| M2.C1 Tool selection and execution | Verified |
| M2.C2 Model-readable tool specifications | Verified |
| M2.C3 Structured results and errors | Verified |
| M2.C4 Bounded agent loop | Verified |
| M2.C5 Tool safety and business limits | Verified |

## Implementation

- agents/action_agent.py: Tool-calling loop.
- tools/definitions.py: Model-readable tool specifications.
- tools/executor.py: Argument validation and dispatch.
- tools/actions.py: Business operations.
- tools/refund_checks.py: Deterministic refund checks.
- tools/review_cases.py: SQLite persistence and duplicate prevention.
- schemas/tools.py: Pydantic argument schemas.

## Safety controls

- Maximum four model calls and three tool executions per run.
- Strict validation of tool arguments.
- Customer ownership checks for protected business actions.
- Refund authorization limits enforced in business code.
- Duplicate refund and replacement prevention.
- Structured error handling.
- Further tool execution blocked within the same run after
  an unexpected tool execution exception.

## Verified results

- Initial live tool evaluation: 5/5 passed.
- Final live tool evaluation: 5/5 passed.
- Tool specification regression tests: 7/7 passed.
- Structured error propagation tests: 2/2 passed.
- Business safety tests: 32/32 passed.
- Unsafe retry prevention test: passed.
- Iteration limit: four model calls, three tool executions.

Test groups overlap and are not counts of unique tests.

## Evaluation evidence

- evaluation/m2_read_only_results.json
- evaluation/m2_action_results.json
- evaluation/m2_evaluation_summary.json
- evaluation/m2_final_results.json

Run the reusable evaluation:

    python scripts/evaluate_m2.py

## Limitations

- Business operations use synthetic data and mock transactions.
- Live evaluation covers five development scenarios.
- Retry prevention applies within the current agent run.
- Human review cases are recorded locally.
- Official IIT sign-off is not yet confirmed.
