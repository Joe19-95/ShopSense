# M5 - LangGraph and Human Approval


## Architecture pattern justification (M5.A4)

### Why a workflow instead of an autonomous agent?

Refund processing involves financial actions, customer ownership,
eligibility rules and authorization limits. These require predictable
execution and must not depend on probabilistic LLM decisions.

LangGraph is used to control execution order, conditional routing,
bounded retries, persistent checkpoints and human approval.

### Decision tree

    Customer refund request
        |
        v
    M1 LLM classification and Pydantic validation
        |
        +-- Wrong intent or order mismatch --> END
        |
        v
    M2 deterministic refund assessment
        |
        +-- Ineligible --> END
        |
        +-- Additional manual review required --> END
        |
        +-- Eligible, low risk --> Execute refund --> END
        |
        +-- Above automatic limit or eligible angry customer
                |
                v
            M3 customer memory (when configured)
                |
                v
            M4 policy retrieval (when configured)
                |
                v
            Human approval interrupt
                |
                +-- Invalid --> Bounded retry
                |
                +-- Reject --> END
                |
                +-- Approve
                        |
                        v
                    Revalidate eligibility,
                    amount and reviewer authority
                        |
                        v
                    Execute refund if authorized --> END

### Pattern selection by responsibility

| Responsibility | Pattern | Justification |
|---|---|---|
| Intent and sentiment classification | LLM | Natural language is ambiguous |
| Policy retrieval | RAG | Requires relevant external knowledge |
| Customer preference | Persistent memory | Recall must be customer scoped |
| Refund calculation | Deterministic function | Financial accuracy |
| Authorization | Deterministic function | Enforce business rules |
| Routing | LangGraph conditional edges | Predictable control flow |
| High-risk decision | Human approval | Human accountability |
| Refund execution | Deterministic tool | Validated and idempotent side effect |

The workflow restricts LLM autonomy to tasks where language
understanding is useful. Financial authority remains with
deterministic business rules and authorized human reviewers.

The manual-review route stops automatic processing; it does not
itself create a review case in this graph.


## Objective

Execute a controlled refund workflow with deterministic business
rules, bounded retries, durable checkpoints and human approval.

## Implementation

- LangGraph StateGraph and TypedDict state.
- Accumulating review reasons and overwrite-based routing fields.
- Deterministic assessment and conditional edges.
- Bounded policy and approval retries.
- SQLite checkpointing and process restart.
- Human approval and rejection through Command(resume=...).
- Revalidation of refund eligibility, amount and reviewer authority.
- Integration with M1 intake, M2 tools, M3 memory and M4 RAG.

## Consolidated automated tests

    python -m pytest tests/unit/test_m5_refund_graph.py tests/unit/test_m5_routing.py tests/unit/test_m5_refund_authority.py tests/unit/test_refund_assessment.py tests/unit/test_m6_policy_review.py tests/integration/test_m5_refund_restart.py tests/unit/test_m5_approval_safety.py tests/unit/test_mock_refund_action.py tests/unit/test_mock_refund_storage.py tests/unit/test_intake_agent.py tests/unit/test_long_term_memory.py tests/unit/test_refund_executor.py -v

Observed result: 45 passed in 83.26 seconds.
This run preceded the intake prompt correction.

## Durable restart verification

    python -m pytest tests/integration/test_m5_refund_restart.py -v

Observed result: 2 passed in 129.88 seconds.
Includes forced process termination and fresh-process recovery.

## Integrated live demonstration

Build the policy index first if it is unavailable.

    python -m scripts.demo_m5_workflow

Observed result: 2/2 passed after the intake prompt correction.

- Approve: exactly one mock refund recorded.
- Reject: no refund recorded.
- Both: live classification, policy citations, memory and SQLite resume.

The demo uses synthetic business records and temporary databases.

## Audit evidence

| Criterion | Observed result |
|---|---|
| M5.C1 | 6 tests passed |
| M5.C2 | 14 tests passed |
| M5.C3 | 4 tests passed |
| M5.C4 | 2 restart tests passed |
| M5.C5 | 11 safety and persistence tests passed |
| M5.C6 | 15 integration-related unit tests passed |

Individual criterion counts overlap.
The consolidated suite contains 45 distinct tests.

## Cross-milestone correction

Live testing exposed a refund-intent classification failure.
The M1 intake prompt was strengthened using intent precedence
rules and contrasting examples.

All five live regression scenarios passed across runs.
One provider availability failure required a targeted rerun.

Post-fix M1 evaluation retains an ambiguous intent mismatch
and an urgency mismatch for SHOPSENSE-00002.
Original evaluation labels and outputs are preserved.

## Evidence files

- evaluation/m5_evaluation_summary.json
- evaluation/m1_intake_after_m5_fix.txt
- evaluation/m1_urgency_after_m5_fix.txt
- scripts/demo_m5_workflow.py
- tests/unit/test_m5_routing.py
- tests/unit/test_m5_approval_safety.py

## Advanced criteria

- A1: Not met.
- A2: Met through risk-based approval gating.
- A3: Not met.
- A4: Met through architecture justification and decision tree.

## Known limitations

- Durable persistence requires an explicitly configured SQLite saver.
- Reviewer identity authentication is outside this mock workflow.
- Each independent refund workflow requires a unique thread ID.
- Payment settlement is simulated.
- The manual-review route stops execution without creating a case.
- Model classification is probabilistic.

## Conclusion

Six core criteria and two advanced criteria passed the internal audit.
Estimated rubric level: 4 (Exemplary).
Official evaluator sign-off remains pending.
