# M1 - Demo Checklist

## Objective

Convert unstructured customer messages into validated SupportTicket
objects using a configurable, provider-neutral LLM client.

## Prerequisites

- Activated Python virtual environment.
- Installed requirements-lock.txt dependencies.
- Configured Gemini credentials in .env.
- Local intake dataset available.

## Demonstration

- [ ] Show settings.py and the LiteLLM adapter.
- [ ] Show the SupportTicket Pydantic schema.
- [ ] Show JSON mode and model_validate_json.
- [ ] Demonstrate downstream usage in refund triage.
- [ ] Run the following verification commands.

```powershell
python -m pytest tests/unit/test_m1_configuration.py tests/unit/test_intake.py tests/unit/test_intake_agent.py tests/integration/test_intake_api.py -q

$env:RUN_LIVE_INTAKE = "1"
python -m pytest tests/integration/test_intake_live.py -v
Remove-Item Env:RUN_LIVE_INTAKE

python -m pytest tests/unit/test_m5_refund_graph.py -q

python scripts/evaluate_intake.py
python scripts/evaluate_urgency.py
```

## Expected results

- All selected automated tests pass.
- Both live Gemini test cases pass.
- Invalid structured responses are rejected.
- Ambiguous order references are not invented.
- Embedded instructions do not override classification.
- Evaluation results are comparable to the saved evidence.

## Evidence

- evaluation/m1_expected.json
- evaluation/m1_urgency_cases.json
- evaluation/m1_intake_results.txt
- evaluation/m1_urgency_results.txt

## Pending

- [ ] Live second-provider demonstration.
