# ShopSense AI - System Architecture

## Purpose

Customer care and order operations using applied AI,
with deterministic business authorization and human oversight.

## Components and data flow

Public HTTP path:

    Customer request
      -> FastAPI / Pydantic validation
      -> Input injection scan
      -> M1 structured intake through LiteLLM
      -> LangGraph routing
         -> Policy question: Qdrant + BM25 + RRF
            -> Evidence injection scan
            -> LLM reranking
            -> Final evidence validation
            -> Answer generation and citation validation
         -> Protected operation: authentication required
         -> Sensitive or unsupported request: human review
      -> Validated HTTP response

Internal business workflow:

    Trusted customer context
      -> Action agent or refund graph
      -> Validated tool arguments
      -> Local business functions / scoped MCP tools
      -> Deterministic ownership and policy checks
      -> Human approval where required
      -> Idempotent mock execution
      -> SQLite persistence

Session memory retains recent exchanges. Long-term preferences
and review events are stored in SQLite. Refund workflows support
persistent checkpointing when configured with a SQLite checkpointer.

LangFuse records sanitized observations, usage and latency.
Reliability components handle retries, circuit breaking and fallback.

## Milestone mapping

| Milestone | Implementation |
| --- | --- |
| M1 | Pydantic structured intake and configurable model integration |
| M2 | Tool calling, validated arguments and deterministic business checks |
| M3 | Session memory, persistent events/preferences and vector indexing |
| M4 | Dense and BM25 retrieval, RRF, reranking and cited answers |
| M5 | LangGraph approval and pause/resume workflow |
| M6 | Specialized agents and scoped MCP tools/resources |
| M7 | Tracing, usage, reliability and degradation evaluation |
| M8 | Golden evaluations, guardrails, HTTP service and reproducibility |

## Guardrails

- Customer input is scanned before model processing at the inspected
  customer-facing agent and workflow boundaries.
- Retrieved evidence is scanned before generative reranking and again
  before final answer generation.
- Pydantic validates structured tickets and tool arguments.
- Citation IDs and reranker output are checked in code.
- Order and shipment access requires trusted customer identity and ownership.
- Refund eligibility, amount, approval authority and idempotency are
  enforced by business functions.
- Refund thresholds are read from the mock authority configuration.
- Maximum customer message length is centralized in settings.
- Missing sentiment prevents automatic execution in the refund graph.

## Failure modes

| Failure | Handling |
| --- | --- |
| Invalid HTTP request | HTTP 422 |
| Detected prompt injection | Refusal / HTTP 422 |
| Unauthenticated protected request | HTTP 401 |
| Invalid structured model output | Rejection or HTTP 502 |
| Insufficient policy evidence | Abstention |
| Transient provider or read-tool failure | Bounded retries and backoff |
| Repeated dependency failure | Circuit breaker and safe fallback |
| Uncertain refund write | No blind retry; manual reconciliation |
| Missing refund approval | Pause or review; no unauthorized execution |

## Evaluation summary

- Golden dataset: 22 defined domain scenarios.
- Tool-selection accuracy improved from 2/4 to 3/4.
- Routing evaluation: 12/12.
- Hybrid retrieval: 11/11 required-evidence cases.
- Policy citation-source evaluation: 6/6.
- LLM answer judge: 6/6.
- Public API contract evaluation: 19/19.
- Guardrail evaluation improved from 19/24 to 24/24.
- Refund authorization evaluation: 10/10.
- C3 consolidated regression: 175 passing tests.
- C4 service verification: health plus six chat requests passed.

See evaluation/m8_c3_guardrail_summary.json and
evaluation/m8_domain_metrics.json for detailed safety evidence.

These evaluations use different execution boundaries.
They are not a claim of 22 successful end-to-end business workflows.

## Known limitations

- Injection detection is heuristic, not immunity to unseen attacks.
- Development evaluation datasets are small and reused for tuning.
- Citation validity does not prove semantic entailment.
- Classification accuracy varies across live model runs.
- Customer and reviewer identities must come from a trusted caller.
- Public chat does not provide authenticated business operations.
- Public chat does not expose persistent conversational memory.
- Manual-review responses do not always create persistent cases.
- Refunds are simulated; no financial settlement occurs.
- Circuit breakers are process-local.
- Automatic reconciliation of uncertain writes is not implemented.

## Deployment

The verified development stack runs locally on Windows with
Python 3.14.10, pinned dependencies, FastAPI, embedded Qdrant
and SQLite. See README.md for setup and execution.

Docker files are unimplemented placeholders and are not a supported
deployment path. Production authentication, durable shared storage,
distributed concurrency and payment integrations are future work.

Fresh-clone verification passed with 337 tests and 95 indexed policy passages. LangFuse export encountered an SSL certificate verification error. Official evaluator sign-off remains pending.
