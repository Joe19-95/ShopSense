# M1 — Structured Intake Runbook

## Status

All five mandatory implementation criteria implemented. Live second-provider verification remains pending.
Official milestone completion has not been confirmed.

## Tested environment

- Windows PowerShell
- Python 3.14.10
- Exact package versions: requirements-lock.txt

## Setup

Run from the applied-ai-capstone-starter root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
```

For an existing checkout, preserve any existing .env.
Set LLM_MODEL and LLM_API_KEY in .env.
Never commit credentials.

The successful model-call configuration used:
LLM_MODEL=gemini/gemini-flash-lite-latest

## Run the API

```powershell
python -m uvicorn capstone.api.main:app --reload
```

- GET http://127.0.0.1:8000/health
- Interactive docs: http://127.0.0.1:8000/docs
- POST /api/v1/tickets/classify

Example request:

```json
{"message": "Where is my order KW-O-000950?"}
```

## Automated tests

```powershell
python -m pytest tests/unit tests/integration -v
```

Last confirmed combined run: 14 tests passed, before the two
additional configuration tests were added.

The five API tests and one empty-key settings test subsequently
passed together. A combined run of all current tests is pending.

## Evaluation

Required local inputs:
- data/shopsense/intake/records.jsonl
- evaluation/m1_expected.json
- evaluation/m1_urgency_cases.json

The intake file was generated using the adjacent course data toolkit
with domain shopsense, seed 42 and --fresh-table-rng, then copied
into the application.

```powershell
python scripts/evaluate_intake.py
python scripts/evaluate_urgency.py
```

Each script currently makes five real model calls.

Observed results on five development records:
- Validated responses: 5/5
- Issue-type agreement: 4/5
- Sentiment agreement: 4/5
- Order-ID agreement: 5/5
- Urgency agreement: 5/5

Separate five-case urgency check:
- Validated responses: 5/5
- Urgency agreement: 5/5

These small development sets do not establish general accuracy.
One earlier prompt revision included an evaluated order reference;
its removal was requested but the final prompt has not been audited.
Record the exact prompt version alongside future evaluation results.

Verified on 2026-11-03:

- Command: python -m pytest tests/unit tests/integration -v
- Result: 17 passed, 1 warning in 13.04 seconds
- Tests use mocked model calls; no real provider calls are made.
- Warning: Starlette reports that its HTTPX-based TestClient
  integration is deprecated and recommends httpx2.

## Failure responses

- 422: invalid request
- 502 / invalid_model_output: invalid model ticket JSON
- 503 / model_rate_limited: provider rate limit
- 503 / service_not_configured: settings validation failure
- 504 / model_timeout: provider timeout

## Known limitations

- No automatic schema repair; invalid output fails explicitly.
- Broader untouched evaluation data has not been scored.
- Provider authentication and other provider failures do not yet have
  dedicated HTTP handling.
- Whitespace-only model content is verified to return HTTP 502.
  Other response-shape edge cases have not been verified.
- A TestClient HTTPX deprecation warning remains unresolved.
- Installation from the dependency snapshot has not been verified
  in a fresh environment.

## Final implementation audit

| Criterion | Status |
|---|---|
| M1.C1 Provider-neutral LLM | Verified |
| M1.C2 Configurable provider | Implemented; live provider switch pending |
| M1.C3 Typed Pydantic schema | Verified |
| M1.C4 Structured output validation | Verified with live Gemini |
| M1.C5 Downstream usage | Verified |

### Latest verification results

- Configuration and regression tests: 10/10 passed.
- Pydantic schema tests: 7/7 passed.
- Intake and API regression tests: 17/17 passed.
- Live Gemini intake tests: 2/2 passed.
- Refund workflow tests: 6/6 passed.

These test groups overlap and must not be summed as unique tests.

### Evaluation results

- Validated responses: 10/10.
- Issue type: 4/5.
- Sentiment: 4/5.
- Order ID: 5/5.
- Urgency: 10/10.

Evidence:
- evaluation/m1_intake_results.txt
- evaluation/m1_urgency_results.txt

These are small development datasets, not independent accuracy benchmarks.

### Outstanding verification

- Live second-provider demonstration requires another provider credential.
- Official IIT sign-off has not been confirmed.

See M1_DEMO_CHECKLIST.md for reproduction commands.


## Cross-milestone correction during M5 audit

The intake prompt was updated to distinguish explicit refund
requests from damage reports and policy questions.

Five live regression scenarios passed across runs.
The integrated M5 approval and rejection demo passed 2/2.

Post-fix intake evaluation:
- Validated responses: 5/5
- Intent: 4/5
- Sentiment: 4/5
- Order ID: 5/5
- Urgency: 4/5

Separate urgency evaluation: four successful correct responses,
one provider failure, followed by a successful targeted retest.

SHOPSENSE-00002 remains a mixed-intent classification discrepancy.
See evaluation/m5_evaluation_summary.json for details.

Original evaluation results remain unchanged.
