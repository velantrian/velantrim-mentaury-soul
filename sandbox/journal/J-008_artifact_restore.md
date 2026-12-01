# J-008 — Cursor: artifact restore + Observation Lab verification

- Дата UTC: 2026-12-01
- Исполнитель: Cursor Cloud Agent
- Run ID: `bc-c83b697c-ef08-492a-ba19-f959fd7a2584`
- Ветка: `research/portable-sandbox-01`
- Baseline Soul: `a8c41f83697fb281c051012260319b921cf2bde8` (dirty=0)
- Python: 3.13.18
- Режим: FIXTURE · LIVE: 0 · C0–C6: не запускались

## Исследовательский вопрос

Достаточно ли переданных оригинальных архивов для ENVIRONMENT_READY и RESTORE_VERIFIED на Cursor-хосте?

## SHA-256

| Файл | SHA | vs MANIFEST |
|---|---|---|
| CONTEXT-CONTINUITY.zip | `8e700f26…27678` | MATCH |
| EXP…PREFLIGHT…tar.gz | `2a46cfb2…593cb6` | MATCH |
| OBSERVATION-LAB-01.zip | `c0dbdcb8…dfa63eb` | новый outer; дерево = Continuity |
| Preflight v0.4.4.zip | `9626b287…402d02` | не в старом списке; internal SUMS OK; содержит Continuity |
| HANDOFF.zip expected | `24c7c028…0bb323` | NOT MATCHED by upload name |

Секрет-скан: PASS.

## Результаты restore

| Проверка | N/total | Статус |
|---|---|---|
| Smoke | 29/29 | OK |
| R0/R1 | all_ok | PASS |
| R01 crash/recovery | RC=0 | PASS |
| Snapshot/restore hash | same `c876669c…` | PASS |

Доказательства: `sandbox/experiments/restore-20261201T124156Z/`

## Вывод

ENVIRONMENT_READY · RESTORE_VERIFIED. Формальный эксперимент и LIVE не открыты.

## Следующая точка

Save Cursor Environment; LIVE/C0–C6/Crystal/Titan только по отдельному разрешению.
