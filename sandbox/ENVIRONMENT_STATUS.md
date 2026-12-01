# ENVIRONMENT_STATUS — Portable Sandbox 01

Дата UTC: 2026-12-01  
Исполнитель: Cursor Cloud Agent (`bc-c83b697c-ef08-492a-ba19-f959fd7a2584`)  
Ветка: `research/portable-sandbox-01`  
Режим: FIXTURE/offline · LIVE не выполнялся · C0–C6 не запускались · main не изменялся

## Сводка статусов

| Ключ | Значение | Готовность |
|---|---|---|
| ENVIRONMENT_STATUS | **ENVIRONMENT_READY** | 95% |
| ARTIFACT_STATUS | **RESTORED_PARTIAL_HANDOFF_NAME** | 90% |
| RESTORE_STATUS | **RESTORE_VERIFIED** | 100% |
| SNAPSHOT_STATUS | **VERIFIED** | 100% |
| DEEPSEEK_CONNECTION_STATUS | VERIFIED | 100% |
| LLM_INTEGRATION_STATUS | PREPARED_NOT_INTEGRATED | 25% |
| CRYSTAL_STATUS | NOT_CONNECTED (ref verified) | 15% |
| TITAN_STATUS | NOT_CONNECTED (ref verified) | 15% |
| NOTION_ACCESS_STATUS | AVAILABLE | 100% |
| FORMAL_EXPERIMENT_STATUS | NOT_TESTED · authorization CLOSED | 0% |
| BLOCKERS | Исторический SHA `OBSERVATION-LAB-01-HANDOFF.zip` не совпал с загруженным именем; функциональный handoff есть в Preflight v0.4.4.zip. Именованный Cursor Environment Soul требует Save со стороны владельца. | |
| NEXT_STEP | По желанию: сохранить proposed Cursor Environment; LIVE/C0–C6/Crystal/Titan — только с отдельным разрешением | |

---

## ENVIRONMENT_STATUS — 95% · ENVIRONMENT_READY

**Выполнено**
- Python 3.13.18, git, sqlite
- Pin Soul `a8c41f83697fb281c051012260319b921cf2bde8` (dirty=0 до и после тестов)
- Workroot `~/mentaury-portable-sandbox-01` + `sandbox/bootstrap_env.sh`
- venv `obslab-py313`
- Proposed `environmentJson` для постоянного Cursor Environment (install=bootstrap)

**Осталось**
- Владелец сохраняет Environment в Portal (у run нет заранее связанного Soul environment)

## ARTIFACT_STATUS — 90%

| Архив | SHA | Статус |
|---|---|---|
| CONTEXT-CONTINUITY.zip | `8e700f26…27678` | VERIFIED · path `observation-lab/` |
| OBSERVATION-LAB-01.zip | `c0dbdcb8…dfa63eb` | VERIFIED · дерево = Continuity inner |
| Preflight v0.4.4.zip | `9626b287…402d02` | VERIFIED internal SHA256SUMS · `runner-lab/` |
| EXP…PREFLIGHT…tar.gz | `2a46cfb2…593cb6` | VERIFIED · `runner-lab/` |
| RUNNER-LAB-01.zip | `28e8eb7b…fcbac6` | VERIFIED |
| HANDOFF.zip (ожидаемый) | `24c7c028…0bb323` | EXPECTED_SHA_NOT_MATCHED |

Секрет-скан всех новых архивов: **PASS** (реальных ключей/PII нет; LIVE template без ключей).

## RESTORE_STATUS — 100% · RESTORE_VERIFIED

Доказательства: `sandbox/experiments/restore-20261201T124156Z/`

| Шаг | Результат |
|---|---|
| Continuity internal SHA256SUMS | OK |
| Smoke `tests.test_smoke` + `tests.test_episode_smoke` | **29/29 OK**, skipped=0 |
| R0/R1 `EX-T04-C --verify` | `all_ok: true`; streams 4410(5)/7731(6) |
| R01 `--crash-at after_action_started` | RC=0; RESUME-A/B → VERIFY_ACTION_RESULT/MEDIUM; parity True; journal hashes identical |
| Snapshot → restore → verify | checksums OK; `snapshot_hash` совпал: `sha256:c876669c…3ce5f53` |

## SNAPSHOT_STATUS — 100% · VERIFIED

Независимый снимок демо-состояния и восстановление в отдельный каталог подтверждены.

## DEEPSEEK / LLM

Connectivity ранее VERIFIED. Новых LIVE-запросов: **0**. Интеграция Soul: PREPARED_NOT_INTEGRATED.

## CRYSTAL / TITAN

NOT_CONNECTED. Refs на remote подтверждены ранее.

## FORMAL_EXPERIMENT_STATUS — 0%

C0–C6 не запускались. Preflight tar.gz только сохранён и SHA-сверен.

## BLOCKERS (некритичные)

1. Ожидаемый outer SHA `OBSERVATION-LAB-01-HANDOFF.zip` не найден; материалы handoff доступны через `Preflight v0.4.4.zip`.
2. Постоянный Cursor Environment нужно **Save** владельцем из proposal (bootstrap уже готов).

## NEXT_STEP

1. Save Cursor Environment proposal (install → `bash sandbox/bootstrap_env.sh`).
2. Без отдельного разрешения: не LIVE, не C0–C6, не Crystal/Titan attach, не merge в main.
