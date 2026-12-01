# J-007 — Cursor: подготовка Portable Sandbox 01

- Дата UTC: 2026-12-01
- Исполнитель: Cursor Cloud Agent
- Run ID: `bc-c83b697c-ef08-492a-ba19-f959fd7a2584`
- Ветка: `research/portable-sandbox-01`
- Baseline Soul: `a8c41f83697fb281c051012260319b921cf2bde8` (чистый detached checkout)
- Python: 3.13.18 · Git 2.43.0 · SQLite 3.45.1
- Режим: offline/FIXTURE prep · LIVE: 0 новых запросов · C0–C6: не запускались

## Исследовательский вопрос

Можно ли получить воспроизводимое окружение и продолжение лаборатории без повторной сборки, опираясь на sandbox-ветку?

## Фактические результаты

| Шаг | Результат |
|---|---|
| Клон ветки sandbox | OK |
| Bootstrap Python 3.13.18 + venv + workroot | OK |
| Pin Soul SHA | OK, dirty=0 |
| Runner zip SHA-256 | MATCH `28e8eb7b…63fcbac6`; секрет-скан — только fake credentials |
| Observation / Continuity / Preflight archives | MISSING |
| Google Drive | DECLINED владельцем |
| DeepSeek connectivity | ранее VERIFIED; новых вызовов нет |
| Smoke / R0/R1 / snapshot restore | NOT_RUN (нет Continuity ZIP) |
| Crystal / Titan | refs verified, NOT_CONNECTED |
| Notion | доступен; запись синхронизируется |

## Ошибки / пропуски

- Нет оригинального Observation Lab архива → restore/smoke заблокированы.
- Именованный Cursor Environment для Soul в этом run отсутствует (компенсация: `bootstrap_env.sh`).

## Следующая точка продолжения

Передать Continuity ZIP → сверить SHA → HANDOFF_RUNBOOK §2 → независимый snapshot/restore → только потом рассматривать LIVE.
