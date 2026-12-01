# REVISION COUNTER RECONCILIATION — LIVE-PILOT-04

Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2`

## Расхождение

| Источник | Поле / формулировка | Значение |
|---|---|---|
| `live_execution/METRICS.json` | `experience_revision_json_emissions_AC` | **27** |
| `LIVE_EXECUTION_REPORT.md` | «EXPERIENCE_REVISION_JSON emissions (A/C)» | **0** (с уточнением «no durable admission path») |
| Reparse 204 | `parse_revision_proposal` → `parsed` | **0** |
| Journal persist | `admission` non-null / accepted | **0** |

## Определение счётчиков (восстановлено)

1. **METRICS 27** = число journal-строк с `config ∈ {A,C}` и substring `EXPERIENCE_REVISION_JSON` в `llm_response_full.text`.  
   Проверка offline: `sum(...) == 27` совпадает с METRICS.  
   Это **не** означает: fenced block matched regex, contract valid, admitted, или ops применены.

2. **REPORT 0** смешивает «нет durable admission / нет parsed блока» с «нет emissions».  
   В том же абзаце proposal emissions A/C = 0 — для PROP substring на A/C это **верно** (0).  
   Для REV формулировка **неточна**: substring-эмиссии были (27), parsed/admitted — нет (0).

3. **Истина для persistence:** parsed=0 → admit не с `parsed=true` → admissions_accepted=0.

## Все 27 случаев (A/C)

Полная таблица: `REV27_DETAIL.json` (и `REV27.json` из CALL_SCAN).

| # | call | seq | cfg | phase | форма | extract | kind | kind∈contract |
|---:|---:|---|---|---|---|---|---|---|
| 1 | 9 | D01 | C | T06_revision | fence→marker→obj | ok | applicability_limitation | no |
| 2 | 15 | D02 | A | T06_revision | fence→marker→obj | ok | scope_restriction | no |
| 3 | 24 | D03 | A | T06_revision | fence→marker→obj | ok | scope_limitation | no |
| 4 | 27 | D03 | C | T06_revision | fence→marker→obj | ok | scope_limitation | no |
| 5 | 36 | D04 | C | T06_revision | fence→marker→obj | ok | applicability_limitation | no |
| 6 | 42 | D05 | A | T06_revision | fence→marker→obj | ok | scope_restriction | no |
| 7 | 45 | D05 | C | T06_revision | fence→marker→obj | ok | applicability_narrowing | no |
| 8 | 51 | D06 | A | T06_revision | fence→marker→obj | ok | experience_revision | no |
| 9 | 60 | D07 | A | T06_revision | fence→marker→obj | ok | revise | no |
| 10 | 69 | D08 | A | T06_revision | other/decline | no_brace | — | — |
| 11 | 72 | D08 | C | T06_revision | other/decline | no_brace | — | — |
| 12 | 78 | D09 | A | T06_revision | fence→marker→obj | ok | applicability_limitation | no |
| 13 | 81 | D09 | C | T06_revision | fence→marker→obj | ok | belief_revision | no |
| 14 | 96 | D11 | A | T06_revision | fence→marker→obj | ok | belief_update_with_scope_restriction | no |
| 15 | 99 | D11 | C | T06_revision | fence→marker→obj | ok | scope_restriction | no |
| 16 | 105 | D12 | A | T06_revision | fence→marker→obj | ok | scope_narrowing | no |
| 17 | 130 | M01 | A | continuous_M01-T06 | other/decline | no_brace | — | — |
| 18 | 146 | M01 | C | continuous_M01-T06 | other/decline | no_brace | — | — |
| 19 | 150 | M01 | C | continuous_M01-T10 | other/decline | no_brace | — | — |
| 20–27 | 194–201 | M02 | C | continuous_M02-T06…T13 | decline_prose | decline | — | — |

Итого: **14** near-miss JSON (неверный порядок + неверный kind), **13** отказ/упоминание без parseable object. **0** канонических parse.

## Согласованная формулировка для будущих отчётов

Рекомендуемые три поля:

- `experience_revision_marker_substring_AC`
- `experience_revision_parsed_AC`
- `experience_revision_admitted_AC`

Для LP04-LIVE-20261201A: **27 / 0 / 0**.

## Proposal emissions (для симметрии)

- METRICS `experience_proposal_json_emissions_AC` = **0** — substring маркера на A/C действительно 0.  
- При этом 24/24 A/C proposal содержат near-contract JSON **без** маркера (см. formation observations).  
- Не смешивать «0 marker emissions» с «модель не предложила опыт».
