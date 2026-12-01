# ENVIRONMENT_STATUS — Portable Sandbox 01

Дата UTC: 2026-12-01  
Исполнитель: Cursor Cloud Agent (`bc-c83b697c-ef08-492a-ba19-f959fd7a2584`)  
Ветка: `research/portable-sandbox-01`  
Режим: FIXTURE/offline prep · LIVE не выполнялся · C0–C6 не запускались · main не изменялся

## Сводка статусов

| Ключ | Значение |
|---|---|
| ENVIRONMENT_STATUS | PARTIAL_READY |
| ARTIFACT_STATUS | PARTIAL |
| RESTORE_STATUS | BLOCKED_MISSING_ARCHIVE |
| SNAPSHOT_STATUS | NOT_RUN |
| DEEPSEEK_CONNECTION_STATUS | VERIFIED |
| LLM_INTEGRATION_STATUS | PREPARED_NOT_INTEGRATED |
| CRYSTAL_STATUS | NOT_CONNECTED (ref verified) |
| TITAN_STATUS | NOT_CONNECTED (ref verified) |
| NOTION_ACCESS_STATUS | AVAILABLE |
| FORMAL_EXPERIMENT_STATUS | NOT_TESTED · authorization CLOSED |
| BLOCKERS | Observation Lab / Continuity / Preflight archives missing; Google Drive declined |
| NEXT_STEP | Получить оригинальный `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip`, сверить SHA-256, выполнить HANDOFF_RUNBOOK smoke + snapshot/restore |

---

## ENVIRONMENT_STATUS — 70%

**Выполнено**
- Python **3.13.18** через `uv` (`python3.13` на PATH агента).
- Git 2.43.0, SQLite 3.45.1.
- Закрепленный checkout Soul: `a8c41f83697fb281c051012260319b921cf2bde8` (чистое дерево) в `/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83`.
- Изолированный workroot: `/home/ubuntu/mentaury-portable-sandbox-01` (`venvs`, `tmp-db`, `logs`, `results`, `restores`, `snapshots`, `archives`, `secrets-never-commit`).
- venv `obslab-py313` без сторонних пакетов (stdlib-only).
- Скрипт `sandbox/bootstrap_env.sh` для повторного использования новым агентом.
- Указатели в `sandbox/state/runtime-pointers/`.

**Осталось**
- Закрепить Cursor Environment/build для репозитория Soul (текущий run связан с временным проектом, не с именованным environment Soul).
- После появления архива Lab — полный прогон HANDOFF на этом хосте.

## ARTIFACT_STATUS — 40%

| Архив | Ожидаемый SHA-256 | Факт |
|---|---|---|
| `OBSERVATION-LAB-01-HANDOFF.zip` | `24c7c028…0bb323` | **MISSING** (Drive отклонён; оригинал не реконструирован) |
| `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` | `8e700f26…0f27678` | **MISSING** |
| `EXP-MENTAURY-CONTINUITY-01-PREFLIGHT-v0.4.4.tar.gz` | `2a46cfb2…593cb6` | **MISSING** |
| `MENTAURY-CURSOR-RUNNER-LAB-01.zip` | `28e8eb7b…63fcbac6` | **VERIFIED** · секрет-скан: только фиктивные credentials · размещён в `sandbox/runner-lab/` |

Текстовая часть sandbox в GitHub уже была. Бинарные Observation/Preflight — нет.

## RESTORE_STATUS — 0% (заблокировано)

Smoke / R0/R1 / crash-recovery по HANDOFF_RUNBOOK **не выполнены** на этом хосте: нет оригинального Observation Lab архива.  
Отчёт Cue 29/29 — ориентир, не замена собственному прогону.

## SNAPSHOT_STATUS — 0%

Снимок/восстановление демо-состояния не запускались (нет `tools/snapshot_state.py` без архива Lab).

## DEEPSEEK_CONNECTION_STATUS — 100% (connectivity only)

Ранее: HTTP 200 · model `deepseek-flash` · 15 tokens · ~579 мс · один запрос · ключ не раскрыт.  
Дополнительных LIVE-запросов в этой сессии не было.

## LLM_INTEGRATION_STATUS — 25%

Подготовлены: `DEEPSEEK_PREP.md`, правила provenance/worker из Runner Lab design, проверка наличия ключа без печати значения.  
Интеграция Soul↔Lab↔DeepSeek на этом хосте **не испытана**.

## CRYSTAL_STATUS — 15%

Reference SHA подтверждён на remote. Репозиторий не клонирован в активную лабораторию. NOT_CONNECTED.

## TITAN_STATUS — 15%

Reference SHA подтверждён через GitHub API. NOT_CONNECTED.

## NOTION_ACCESS_STATUS — 100% (доступ)

Страница журнала доступна: https://app.notion.com/p/429ac84d0547812a9a1ad1328c2b8e9b  
Запись J-007 дублируется в `sandbox/journal/` и Notion.

## FORMAL_EXPERIMENT_STATUS — 0%

C0–C6 не запускались. Authorization CLOSED. Runner Lab архив принят как инфраструктурный пакет, не как прогон эксперимента.

## BLOCKERS

1. **Критический:** отсутствуют оригинальные `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` / HANDOFF / PREFLIGHT; Google Drive auth отклонён владельцем.
2. Нет именованного Cursor Environment, привязанного к Soul, для автоматического reuse между агентами (есть bootstrap-скрипт как компенсация).
3. Snapshot/restore и smoke заблокированы пунктом 1.

## NEXT_STEP

1. Владелец передаёт оригинальный Continuity ZIP (или включает Drive) → сверка SHA-256 с MANIFEST.
2. `bash sandbox/bootstrap_env.sh` → распаковка → `HANDOFF_RUNBOOK.md` §2 (smoke 29, R0/R1, R01 crash).
3. Независимый snapshot → restore в отдельный каталог → сверка checksum/`state --verify`.
4. LIVE DeepSeek / C0–C6 / Crystal / Titan — только по отдельному разрешению.

## Доказательства на GitHub

- Ветка: https://github.com/velantrian/velantrim-mentaury-soul/tree/research/portable-sandbox-01/sandbox
- Runner zip: `sandbox/runner-lab/MENTAURY-CURSOR-RUNNER-LAB-01.zip`
- Bootstrap: `sandbox/bootstrap_env.sh`
- Этот отчёт: `sandbox/ENVIRONMENT_STATUS.md`
