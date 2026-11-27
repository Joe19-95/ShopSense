# ShopSense AI ? M8 Evaluation Report

## Component evaluations

| Component | Verified result |
| --- | --- |
| LangGraph routing | 12/12 |
| Tool selection baseline | 2/4 |
| Tool selection after prompt | 3/4 |
| LLM answer judge | 6/6 |
| Public API contracts | 19/19 |
| Guardrail baseline | 19/24 |
| Guardrail after improvement | 24/24 |
| Refund authorization | 10/10 |

## Demonstrated improvements

- Tool-selection accuracy improved from 50% to 75% after a prompt change.
- Guardrail accuracy improved from 19/24 to 24/24.
- Guardrail false positives decreased from 3 to 0 on the evaluation dataset.

## Golden scenarios

- 22 scenarios defined.
- 19 public API contract checks passed.
- Conversation-memory scenario verified with real Gemini.
- Retrieved-content injection verified with a controlled RAG test.
- MCP outage verified with three retries and safe fallback. In a controlled integration test, real Gemini correctly informed the customer that order status could not be verified.

## Regression

- 240 tests passed.
- 2 tests skipped; reasons require review.
- No test failures reported in the final regression run.

## Limitations

- Different evaluations use different execution boundaries.
- Public API contract success is not equivalent to full business-workflow execution.
- The LLM tool-selection evaluation achieved 75%, not 100%.
- LLM-judge results require human spot-checking.
- The guardrail dataset was reused during development; unseen-attack performance is unknown.
- Full clean-clone deployment and final demonstration are not yet verified.

## Final verification - November 27, 2026

Supersedes the earlier regression and deployment status above.

- Fresh clone and dependency installation successful.
- Fresh Qdrant index: 95 points.
- Final regression: 337 passed, zero failed, zero skipped.
- Duration: 198.83 seconds; exit code 0.
- Actual HTTP service verified twice.
- Unauthorized high-value refund cases: 0/6.
- LangFuse export failed due to SSL certificate verification.
- Docker deferred.
- Estimated M8 Level 4; official approval pending.

Final structured evidence:
evaluation/m8_evaluation_summary.json
