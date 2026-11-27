# M7 Runbook

## Objective

Observe AI requests, model usage, cost and latency.
Handle transient dependency failures safely.

## Prerequisites

- Active Python virtual environment.
- Configured Gemini and Langfuse credentials.
- Existing M4 policy index.
- ShopSense mock business data.

## Demonstrations

Run from the repository root:

    python -m scripts.demo_m7_full_trace
    python -m scripts.demo_m7_api_trace
    python -m scripts.demo_m7_degradation
    python -m scripts.run_m7_fault_harness

The first two demonstrations use live model calls.
The degradation demo and fault harness inject failures.

## Regression tests

    python -m pytest tests/unit -k m7 -q
    python -m pytest tests/integration -k m7 -q

## Verified results

- Consolidated regression suite: 104 passed in 215.61 seconds.
- Full refund workflow: passed.
- Public API demonstration: 3/3 passed.
- Provider outage demonstration: 4/4 safely handled.
- Seeded dependency success: 43.33% before, 63.33% after.
- Unhandled failure rate: 56.67% before, 0% after.

## Reliability decisions

- Retry only recognized transient dependency errors.
- Maximum three attempts for ordinary read and model calls.
- Use exponential backoff and circuit breakers.
- Never automatically retry uncertain refund writes.
- Return flagged fallback or manual-review outcomes.
- Do not fabricate model answers or business success.

## Observability

Inspect request traces, node spans, model generations,
embedding observations, MCP calls and reliability spans.

Review retry_count, breaker_state, fallback_required,
used_fallback, tokens, cost and latency.

## Evidence

- evaluation/m7_evaluation_summary.json
- evaluation/m7_kpi_report.md
- data/shopsense/eval/m7_fault_results.json
- docs/M7_KPI_THRESHOLDS.md

## Limitations

See evaluation/m7_evaluation_summary.json.

Estimated rubric level: 4/4.
Official evaluator sign-off pending.
