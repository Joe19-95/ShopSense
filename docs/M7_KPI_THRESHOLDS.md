# M7 KPI Alert Thresholds

## Threshold definitions

| KPI | Warning | Critical |
|---|---:|---:|
| Refund workflow latency | >30 seconds | >60 seconds |
| Tokens per refund workflow | >6000 | >10000 |
| Model cost per refund workflow | >0.003 USD | >0.005 USD |
| API server error rate | >5% | >10% |
| Fallback rate | >10% | >25% |

## Measurement rules

- Latency, tokens and cost are evaluated per refund workflow run.
- Exclude human approval waiting time from active workflow latency.
- Server error rate = HTTP 5xx responses / total API requests.
- Fallback rate = requests using fallback / total eligible requests.
- Evaluate rates over a rolling 24-hour window.
- Require at least 30 requests before evaluating rate thresholds.
- Exclude deliberate fault-injection experiments from operational KPIs.
- Missing telemetry must not be interpreted as zero usage or cost.

## Observed reference

- Refund workflow latency: 20.358 seconds.
- Model tokens: 4102.
- Recorded model cost: 0.0015918 USD.
- Reference: evaluation/m7_kpi_report.md.

## Response to alerts

Warning: inspect affected traces and investigate the dependency.

Critical: prioritize investigation and verify safe degradation.

## Limitations

These are initial engineering thresholds, not production SLAs.
Thresholds are defined but automated alert delivery is not configured.
Rate thresholds require a representative operational workload.
