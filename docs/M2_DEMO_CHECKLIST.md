# M2 - Demo Checklist

## Prerequisites

- Activated virtual environment.
- Configured Gemini credentials.
- ShopSense mock business datasets available.

## Demonstration

- [ ] Show tool definitions and typed arguments.
- [ ] Explain the agent tool-calling loop.
- [ ] Show deterministic refund authorization.
- [ ] Execute the live evaluation.

    python scripts/evaluate_m2.py

Expected results:

- Order lookup succeeds.
- Shipment tracking succeeds.
- Refund estimate creates no transaction.
- High-value refund creates a human review case.
- Replacement request creates a manual review case.
- Five out of five evaluation cases pass.

## Error and safety verification

    python -m pytest tests/unit/test_m2_tool_errors.py tests/unit/test_m2_unsafe_retry.py tests/unit/test_tool_executor.py -v

## Business rule verification

    python -m pytest tests/unit/test_refund_assessment.py tests/unit/test_mock_refund_action.py tests/unit/test_mock_refund_storage.py tests/unit/test_replacement_request_storage.py tests/unit/test_m8_refund_authority.py -q

## Evidence

- evaluation/m2_final_results.json
- docs/M2_RUNBOOK.md

All evaluation writes use temporary business databases.
No real financial transactions are executed.
