# PREFLIGHT_ACCEPTANCE — LIVE-PILOT-04

UTC: 2026-12-01T17:18:01Z
MODE: **OFFLINE ONLY** · LIVE_AUTHORIZATION: **CLOSED** · LIVE API: **0**
BASE: `f865b6b94c53d84d5eff03a0c3d9341687aadaf7`

Итог: **8/8**

| # | Проверка | Статус | Доказательство |
|---|---|---|---|
| 01 | `01_runner_executable_live_locked` | **PASS** | `scripts/pilot04_runner.py` selfcheck; auth owner_go=false |
| 02 | `02_mock_204_no_network` | **PASS** executed=204 | `preflight/MOCK_204_SUMMARY.json` + `MOCK_204_CALLS.jsonl` |
| 03 | `03_leak_audit_all_14` | **PASS** sequences=14 | `preflight/LEAK_AUDIT_14.json` |
| 04 | `04_ac_model_input_comparability` | **PASS** | `preflight/ac_compare/COMPARABILITY_MODEL_INPUT.json` |
| 05 | `05_scoring_formalized` | **PASS** | `SCORING_RUBRIC.json` + `SCORING_FORMAL.md` |
| 06 | `06_forced_limits` | **PASS** | `BUDGET_PLAN.json` limits_forced + auth |
| 07 | `07_model_params_pinned` | **PASS** | `MODEL_PARAMS.json` |
| 08 | `08_sha256sums_corpus_and_package` | **PASS** | `SHA256SUMS` + corpus_dev/SHA256SUMS (+ eval relocated) |

## Жёсткие лимиты

- planned_calls = **204**
- hard_max_calls = **204**
- hard_max_usd = **10.0**
- retries = **0**

## Модель

- `deepseek-flash` · thinking enabled · reasoning_effort=max · temperature=0 · stream=false

## STOP

LIVE не запускался. Ожидание Owner GO.
