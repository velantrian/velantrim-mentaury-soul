# 08 — Speed and Efficiency (Flash)

Источник: `FULL_MATRIX_RESULTS` latency/usage/actual_cost · archive `SPEED_METRICS.json`.
TTFT: **NOT_MEASURED**. Retrieval/persistence micro-timers: **NOT_MEASURED** (есть только полная API latency).

## Config N

| Metric | Value |
|---|---:|
| Measurements (calls) | 68 |
| Latency P50 (ms) | 8228.5 |
| Latency P95 (ms) | 18094.2 |
| Latency P99 (ms) | 20321.0 |
| Latency mean (ms) | 9549.6 |
| Prompt tokens Σ | 17759 |
| Completion tokens Σ | 85358 |
| Reasoning tokens Σ | 54673 |
| Cached prompt tokens Σ | 3584 |
| Total tokens Σ | 103117 |
| Cost USD Σ (peak accounting) | 0.106704 |
| Experience block chars | 0 (N) |
| Retrieval latency | NOT_MEASURED |
| Persistence latency | NOT_MEASURED |
| Restore latency | NOT_MEASURED |

## Config A

| Metric | Value |
|---|---:|
| Measurements (calls) | 68 |
| Latency P50 (ms) | 7814.5 |
| Latency P95 (ms) | 15835.0 |
| Latency P99 (ms) | 20973.9 |
| Latency mean (ms) | 8343.5 |
| Prompt tokens Σ | 46284 |
| Completion tokens Σ | 72810 |
| Reasoning tokens Σ | 45644 |
| Cached prompt tokens Σ | 14975 |
| Total tokens Σ | 119094 |
| Cost USD Σ (peak accounting) | 0.096855 |
| Experience block chars at transfer P50 | 1834 |
| Experience block chars mean | 1880.5 |
| Retrieval latency | NOT_MEASURED |
| Persistence latency | NOT_MEASURED |
| Restore latency | NOT_MEASURED |

## Config C

| Metric | Value |
|---|---:|
| Measurements (calls) | 68 |
| Latency P50 (ms) | 7335.5 |
| Latency P95 (ms) | 12303.4 |
| Latency P99 (ms) | 18636.3 |
| Latency mean (ms) | 8000.2 |
| Prompt tokens Σ | 45711 |
| Completion tokens Σ | 74328 |
| Reasoning tokens Σ | 43173 |
| Cached prompt tokens Σ | 17908 |
| Total tokens Σ | 120039 |
| Cost USD Σ (peak accounting) | 0.097642 |
| Experience block chars at transfer P50 | 1882 |
| Experience block chars mean | 1894.0 |
| Retrieval latency | NOT_MEASURED |
| Persistence latency | NOT_MEASURED |
| Restore latency | NOT_MEASURED |

## Notes

- Полная задержка API ≠ время поиска памяти.
- A/C имеют выше prompt tokens vs N (ожидаемо: injection опыта).
- Run-level SPEED_METRICS: n_latency=221, avg=10628.71040723982.
