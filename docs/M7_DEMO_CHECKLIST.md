# M7 Evaluator Demo Checklist

## Observability

- [ ] Run full-team traced refund workflow.
- [ ] Open request trace in Langfuse.
- [ ] Show nested agent and MCP observations.
- [ ] Show model names, token usage and cost.
- [ ] Show session and user identifiers.
- [ ] Show masked inputs and outputs.
- [ ] Show KPI report.

## Reliability

- [ ] Explain transient-only retries and backoff.
- [ ] Explain closed, open and half-open breaker states.
- [ ] Run degradation demonstration.
- [ ] Show retry counts and breaker state in trace metadata.
- [ ] Show used_fallback and safe HTTP 503 response.
- [ ] Demonstrate that an open breaker blocks provider calls.
- [ ] Explain why uncertain refund writes are not retried.

## Evaluation

- [ ] Run seeded fault harness.
- [ ] Compare dependency success rates before and after.
- [ ] Distinguish safe fallback from successful execution.
- [ ] Show documented KPI thresholds.
- [ ] Show consolidated regression and live-demo evidence.

## Security and approval

- [ ] Show refund approval pause before execution.
- [ ] Show exactly one recorded mock refund.
- [ ] Show unauthorized operation blocked with HTTP 401.

Official evaluator sign-off: pending.
