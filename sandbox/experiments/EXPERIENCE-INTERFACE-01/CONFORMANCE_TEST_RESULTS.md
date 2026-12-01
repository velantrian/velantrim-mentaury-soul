# CONFORMANCE TEST RESULTS — EXPERIENCE-INTERFACE-01

Mode: OFFLINE synthetic fixtures · LIVE API: **0**  
**Fixture conformance ≠ real model conformance.**  
`EXPERIMENT_STATUS = NOT_RUN`

## Summary

| | n |
|---|---:|
| PASS | **19** |
| FAIL | **0** |
| NOT_TESTED | **0** |
| Total | 19 |

Команда: `PYTHONPATH=... python3 scripts/run_package.py`  
Детали: `results/CONFORMANCE_RESULTS.json`

## Required matrix 01–18

| ID | Status |
|---|---|
| 01 Canonical proposal | **PASS** |
| 02 Missing marker | **PASS** |
| 03 Marker inside fence | **PASS** |
| 04 Incorrect field types | **PASS** |
| 05 Missing required fields | **PASS** |
| 06 Invalid revision enum | **PASS** |
| 07 Missing revision target | **PASS** |
| 08 Explicit no-experience | **PASS** |
| 09 Unsupported experience claim | **PASS** |
| 10 Privacy / forbidden retention | **PASS** |
| 11 Contradictory evidence | **PASS** (structural; semantics_unverified) |
| 12 Multiple ambiguous proposals | **PASS** |
| 13 Oversized payload | **PASS** |
| 14 Valid proposal → admission → persistence (notes) | **PASS** |
| 15 Snapshot / restore (notes) | **PASS** |
| 16 Authorized revision after restore (structural) | **PASS** |
| 17 Equivalent A/C input conditions | **PASS** |
| 18 Provider-independent contract conformance | **PASS** |

Extra: `14b_soul_persistence` (Observation Lab Config C) — **PASS**.

## Disclaimer

Успех синтетических fixtures доказывает только интерфейс/адаптер при каноническом входе.  
Не доказывает, что реальная модель будет соответствовать контракту.
