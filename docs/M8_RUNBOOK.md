# M8 - Evaluation and Service Runbook

## Objective

Evaluate ShopSense, enforce deterministic guardrails,
package the application as a service and verify reproducibility.

## Setup

Follow README.md using Python 3.14.10.
Configure local credentials in .env.

Build the policy index:

    python -m scripts.build_index

Expected index: 95 policy passages.

## Automated regression

    python -m pytest -q -rs

Enable RUN_LIVE_INTAKE=1 for live intake checks.

Final clean-clone result:
337 passed, zero failures, zero skips, exit code 0.
Duration: 198.83 seconds.

## Evaluation

Follow the evaluation commands in README.md.
Preserve historical baseline reports.

Evidence:
- evaluation/m8_evaluation_summary.json
- evaluation/m8_c3_guardrail_summary.json
- evaluation/m8_domain_metrics.json
- data/shopsense/eval/

## Start service

    python -m uvicorn capstone.api.main:app --host 127.0.0.1 --port 8000

Execute the HTTP examples in README.md.

Expected behaviour:
- Health: HTTP 200.
- Policy query: HTTP 200 with citations.
- Direct injection: HTTP 422 with reason.
- Unauthenticated protected request: HTTP 401.
- Invalid request: HTTP 422.

## Business workflow

Run the existing M6 team demonstration:

    python -m scripts.demo_m6_team

Refunds requiring human approval must pause.
Approved mock refunds execute once.
Rejected requests must not execute.

## Known deployment limitation

LangFuse trace export failed during clean-clone verification
because of certificate verification errors.

Application functionality and regression tests remained operational.

Use an approved trusted certificate configuration.
Do not disable TLS certificate verification.

Docker deployment is deferred.

## Assessment

All six mandatory criteria internally verified.
Three advanced criteria internally verified.
Estimated Level 4; official sign-off pending.
