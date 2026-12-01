# EVIDENCE INDEX — LIVE-PILOT-04 POST-RUN RCA

Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2`  
Mode: READ-ONLY / OFFLINE · API calls this analysis: **0**

## Deliverables

| Файл | Содержание |
|---|---|
| `ROOT_CAUSE_ANALYSIS.md` | Цепочка, A–F, инструкции, fixtures, рекомендации |
| `EXPERIENCE_FORMATION_OBSERVATIONS.md` | 204-scan: proposal/revision/free-text |
| `REVISION_COUNTER_RECONCILIATION.md` | 0 vs 27 + таблица всех 27 |
| `EVIDENCE_INDEX.md` | этот индекс |
| `CALL_SCAN.json` | per-call markers/reparse/admission/ops/FT |
| `REV27.json` | subset CALL_SCAN с AC REV markers |
| `REV27_DETAIL.json` | форма/kind/contract flags по 27 |

## Primary evidence (не изменялись)

| Артефакт | Роль |
|---|---|
| `../live_execution/journals/CALLS.jsonl` | 204 полных ответа + proposal/revision/persist |
| `../live_execution/METRICS.json` | emissions counters, admissions, m_checks |
| `../LIVE_EXECUTION_REPORT.md` | human report (неточный REV emissions=0) |
| `../METRICS.json` | копия метрик на корне пакета |
| `../../../../journal/J-021_LIVE_PILOT_04_EXECUTION.md` | журнал исполнения |
| `../scripts/pilot04_runner.py` | `system_prompt` / `EXPERIENCE_INSTR` / `persist_experience` / `scripted_reply` |
| `../scripts/experience_adapter_02.py` | `PROPOSAL_RE`/`REVISION_RE`, validate, admit |
| `../OFFLINE_RESULTS.md` | offline 10/10 fixture suite |

## Key quantitative anchors

- Проверено: **204/204**
- A/C PROP marker: **0**; N PROP marker: **8**
- A/C REV marker substring: **27**; parsed: **0**; admitted: **0**
- A/C proposal near-contract fenced JSON без маркера: **24/24**
- Admissions accepted / ops: **0**

## Journal / Notion

- GitHub: `sandbox/journal/J-022_LIVE_PILOT_04_POST_RUN_RCA.md`
- Notion: запись J-022 на странице Portable Sandbox journal (отдельная запись)

## Запреты соблюдены

NO NEW LIVE · NO API CALLS · NO SOUL CORE · NO CORPUS · NO SCORING · NO UNBLINDING · NO MERGE
