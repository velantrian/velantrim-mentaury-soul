# STAGE A.1 PREFLIGHT CORRECTION REPORT

**Mode:** OFFLINE ONLY · LIVE HOLD  
**AUTHORIZATION_STATUS:** CLOSED · **CAUSAL_EFFECT:** NOT_TESTED  
**Baseline tip:** `6a90cef7e729940815888e6cd7eac7c6cf3d22c0`

## Defects reproduced on 6a90cef

See `offline/DEFECT_REPRODUCTION_6a90cef.json`.

1. **P0-01 ORACLE LEAKAGE** — поле `lesson_direction_for_offline_oracle_tests_only` попадало в model-visible experience и в полный messages JSON; T08 проверял только секцию после `ЗАДАЧА:`.
2. **P0-02 SWAP INTEGRITY** — частичный merge `{**exp, overrides}` оставлял grounds H1 при history_id H2.
3. **P0-03 REAL EXPERIENCE PATH** — запись `experience.json` + одинаковый JSON dump для A/C; JSON-файл не отличался от Soul proof.

## Fixes

| Fix | Mechanism |
|-----|-----------|
| P0-01 | `EXPERIENCE_FIELD_ALLOWLIST.json` + sealed `offline/sealed_expected/EXPECTED_LABELS.json` + T08 full payload scan + negative N1/N2 |
| P0-02 | `full_object_swap` only; task identity check; negative N3 mixed swap |
| P0-03 | EI-04 `persist_proposal` + `memory_block` + snapshot/restore; A marker `СОХРАНЁННЫЙ ОПЫТ` vs C `SOUL CONTEXT`; mock JSON labeled `soul_proof=false` |

Natural-language lesson may describe a preferred approach; sealed strategy codes / expected labels are researcher-only and must not appear as oracle metadata fields in payloads.

## Test results (this correction)

| Suite | Result |
|-------|--------|
| T01–T20 | **20/20 PASS** |
| Negative regressions | **True** (4 cases) |
| Matrix payload audit | **88/88 OK** |

## Remaining limitations

- Selective activation still limited (no new graph engine).
- Revision behavioral LIVE chain still NOT_RUN.
- Offline PASS ≠ causal effect.
- T16 documents capability limitation rather than proving rich retrieval.
- Confirmatory sample size still exploratory (4 families).

## Independent review

Updated `INDEPENDENT_REVIEW_HANDOFF.md` — reviewer must verify allowlist + sealed separation + A/C markers on payloads, not executor self-description.
