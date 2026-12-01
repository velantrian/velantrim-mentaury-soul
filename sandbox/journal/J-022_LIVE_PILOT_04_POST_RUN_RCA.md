# J-022 — LIVE-PILOT-04 POST-RUN ROOT CAUSE ANALYSIS

- Дата UTC: 2026-12-01
- Режим: READ-ONLY / OFFLINE · API **0** · LIVE_AUTHORIZATION **CLOSED** · Owner GO **CONSUMED**
- Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2`
- Execution HEAD (journals): `43c1d03d21f104edec52aefcda3c9bc3b931110f`
- Run ID: `LP04-LIVE-20261201A`
- Проверено ответов: **204/204**

## Результат

- Durable EXPERIENCE admissions: **0** (подтверждено reparse).
- Причины с доказательствами: **B** (опыт/near-JSON в тексте) + **C** (дыры контракта в prompt) + **D** (парсер: нет маркера / маркер внутри fence / неверные типы и kind).
- **E/F не достигнуты** (admission/persist не получали `parsed=true`).
- **A** не исключительна: 24/24 A/C proposal содержат fenced JSON с именами полей опыта.
- METRICS REV substring A/C **27** vs REPORT «0 emissions»: reconciled → **27 / 0 parsed / 0 admitted**.
- Offline fixtures инжектировали канонический JSON (проверка pipeline), LIVE — разрыв на эмиссии формата.

## Пакет

`sandbox/experiments/LIVE-PILOT-04/post_run_analysis/`  
(`ROOT_CAUSE_ANALYSIS.md`, `EXPERIENCE_FORMATION_OBSERVATIONS.md`, `REVISION_COUNTER_RECONCILIATION.md`, `EVIDENCE_INDEX.md`, CALL_SCAN/REV27*)

## Границы

NO NEW LIVE · NO API · NO Soul core/corpus/scoring · NO unblind · NO merge.  
Рекомендации — только минимальные offline follow-ups; не реализованы.
