# M5 - Demo Checklist

## Architecture

- [ ] Show the typed RefundState.
- [ ] Explain append and overwrite reducers.
- [ ] Explain deterministic routing.
- [ ] Show the architecture decision tree.

## Workflow safety

- [ ] Demonstrate an eligible low-value refund.
- [ ] Show the high-value approval trigger.
- [ ] Explain policy and approval retry limits.
- [ ] Demonstrate unauthorized reviewer rejection.
- [ ] Explain amount revalidation and duplicate prevention.

## Live integrated demo

- [ ] Run python -m scripts.demo_m5_workflow.
- [ ] Inspect classification and escalation reasons.
- [ ] Show customer memory and policy citations.
- [ ] Verify exactly one approved mock refund.
- [ ] Verify no refund on rejection.

## Persistence

- [ ] Run the forced-process-termination integration test.
- [ ] Explain SQLite checkpoints and thread IDs.
- [ ] Show successful recovery after restart.

## Evidence

- [ ] Show consolidated automated test results.
- [ ] Show evaluation/m5_evaluation_summary.json.
- [ ] Explain the intake prompt correction.
- [ ] Explain known limitations and advanced criteria.
