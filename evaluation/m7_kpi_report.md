# M7 KPI Evaluation

Source: Actual Langfuse observations, 2026-11-26.
Refund trace: c227a8d8c1fbbce35acfd82912cef6bf

| Operation | Tokens | Recorded model cost USD | Latency seconds |
|---|---:|---:|---:|
| Triage | 1143 | 0.0004507 | 1.854 |
| Policy RAG | 2959 | 0.0011411 | 9.941 |
| Order lookup | 0 | 0 | 2.672 |
| Policy resource | 0 | 0 | 2.449 |
| Refund execution | 0 | 0 | 3.124 |
| Total request | 4102 | 0.0015918 | 20.358 |

## Separate API demonstration

- Requests: 3
- HTTP statuses: [200, 200, 503]
- Server errors: 1
- Error rate: 33.33%
- Failure: Gemini service unavailable.
- Failed trace: 92adfce59c848290ce24dd47bc07dce7

## Limitations

- Metrics were extracted from actual live observations.
- Policy RAG includes embedding, reranking and generation.
- Costs cover recorded model calls, not infrastructure.
- Zero means no model usage recorded for that operation.
- Latencies are not summed across nested spans.
- API error rate is based on only three requests.
- Fallback rate has not yet been measured.
