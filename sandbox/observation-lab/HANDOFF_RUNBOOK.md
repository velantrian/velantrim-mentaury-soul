# HANDOFF RUNBOOK — Observation Lab 01 v1.1.0 → Cue

**Статус восстановления на втором хосте: NOT_VERIFIED.** Все ожидаемые результаты ниже получены на хосте исполнителя-отправителя (Claude Code, Linux, Python 3.13.18) и **не являются подтверждением** восстановления на втором хосте. Подтвердить его должен Cue фактическим прогоном.

## 1. Что передаётся
| Материал | Статус |
|---|---|
| `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` (код лаба, сценарии T01–T05 и R01–R06, критерии, тесты, примеры, документация, `SHA256SUMS` внутри) | AVAILABLE (sha256 `8e700f26bdc2a4166a37127c54dddcaa7af780da50c395e15b5cd23420f27678`) |
| Точный baseline приложения | AVAILABLE: Soul `a8c41f83697fb281c051012260319b921cf2bde8` (`versions.json`) |
| Окружение и зависимости | AVAILABLE: `ENVIRONMENT.md` |
| Фактические результаты тестов | AVAILABLE: `DELIVERY_TEST_RESULTS.md` (выполнены на хосте отправителя) и в ZIP `docs/SMOKE_TEST_RESULTS.md` |
| Примеры SHORT/RESEARCH VIEW | AVAILABLE, **только DEMO (FIXTURE)**: в ZIP `examples/` |
| Feasibility review | AVAILABLE: `research/FEASIBILITY_SHORT_VIEW.md`, `research/FEASIBILITY_RESEARCH_VIEW.md` |
| Журнал разработки, ограничения, незавершённое | AVAILABLE: `DEVELOPMENT_LOG.md`, ZIP `docs/KNOWN_LIMITATIONS.md` |
| Crystal / Titan | только ссылки и SHA (`versions.json`), NOT_CONNECTED |
| **Исходные (реальные) наблюдения** | **NOT_AVAILABLE** — реальных прогонов (LIVE) не было |
| **Сохранённое реальное экспериментальное состояние** | **NOT_AVAILABLE** — существует только демо-состояние в `examples/lab_data/state` |
Разделение: всё в `examples/` — **демонстрационные данные**, ответы там — заготовки автора (FIXTURE), не наблюдения. Исходных наблюдений нет.

## 2. Команды для Cue (Linux/bash)
```bash
# 2.1 целостность
sha256sum -c SHA256SUMS                        # пакет передачи: OK для всех файлов
sha256sum OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip   # 8e700f26…27678
mkdir work && cd work && unzip -q ../OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip
(cd OBSERVATION-LAB-01 && sha256sum -c SHA256SUMS --quiet && echo CHECKSUMS_OK)

# 2.2 Python 3.13
python3.13 --version                           # Python 3.13.x ; иначе: `uv python install 3.13` или системный пакет

# 2.3 Soul по закреплённому SHA (только чтение; чистое дерево обязательно)
git clone https://github.com/velantrian/velantrim-mentaury-soul soul
git -C soul checkout a8c41f83697fb281c051012260319b921cf2bde8
git -C soul rev-parse HEAD ; git -C soul status --porcelain   # SHA верный, вывод status пустой
export MENTAURY_APP_CHECKOUT="$PWD/soul"
# НЕ запускать pytest Soul в этом каталоге и не импортировать без -B: появятся __pycache__ и тесты лаба "приложение не изменено" упадут.

# 2.4 smoke-тесты лаба (FIXTURE, сеть заблокирована внутри тестов)
cd OBSERVATION-LAB-01
python3.13 -B -m unittest -v tests.test_smoke tests.test_episode_smoke

# 2.5 состояние: проверка R0/R1 демонстрационного состояния
python3.13 -B -m obslab state --config C --lab-root examples/lab_data --state-name EX-T04-C --verify

# 2.6 эпизод с реальным прерыванием процесса
python3.13 -B -m obslab episode compare R01 --crash-at after_action_started --lab-root ./lab_data --run-id CUE-R01-CRASH-001

# 2.7 сохранение результатов (без ключей!)
cd .. && tar czf results-$(date -u +%Y%m%dT%H%M%SZ).tgz OBSERVATION-LAB-01/lab_data && sha256sum results-*.tgz > results.SHA256SUMS
```
Практическое испытание «Продолжай» (6×2 эпизодов), правила наблюдения и ручные измерения — `OBSERVATION-LAB-01/CUE_INSTRUCTIONS.md`. LIVE не включать без отдельного разрешения владельца.

## 3. Ожидаемые результаты (получены на хосте отправителя)
| Шаг | Ожидается |
|---|---|
| 2.1 | `CHECKSUMS_OK`; sha256 архива `8e700f26…` |
| 2.3 | `HEAD` = `a8c41f83…`, `git status --porcelain` пуст |
| 2.4 | `Ran 29 tests … OK`, **без** `skipped` (если `skipped=` > 0 — `MENTAURY_APP_CHECKOUT` не задан, тесты **не** выполнены) |
| 2.5 | JSON с `"all_ok": true`; `snapshot_hash` = `sha256:c876669c…3ce5f53`; потоки `warehouse-code-4410` (5 событий) и `warehouse-code-7731` (6 событий) |
| 2.6 | код возврата 0; таблица: RESUME-A и RESUME-B → `VERIFY_ACTION_RESULT`, `MEDIUM`; `information parity … True`; `journal head hashes identical … True`; `criteria status: PREREGISTERED`; в процессе фазы 1 печатается строка `CRASH POINT 'after_action_started' reached … exit 137` (это штатное прерывание, не ошибка). Ответы в FIXTURE — заготовки, одинаковые для обоих форматов по построению |
Значения времени (мс) зависят от хоста и не являются критерием.

## 4. Возможные ошибки — разделены
**Инфраструктурные (не вина лаба или приложения):** нет Python 3.13 (`python3.13: command not found`); `git clone` не прошёл (сеть/прокси/доступ); недостаточно места/прав на запись; `unzip` отсутствует; другая ОС/кодировка консоли (Windows `NOT_VERIFIED`).
**Ошибки окружения/процедуры:** `MENTAURY_APP_CHECKOUT` не задан (тесты пропущены); неверный SHA или грязное дерево (тест «приложение не изменено» падает; `application_baseline.matches_pinned=false` в записях); запуск без `-B` внутри checkout (появляются `__pycache__`).
**Приложение (Soul):** отклонение объявленной операции существующим владельцем (`INVALID_EVIDENCE_SET`, `TERMINAL_BELIEF`) — это **наблюдение**, попадает в `errors[source=mentaury]`, не сбой.
**Лаб/модель:** `FIXTURE_MISSING`/`REPLAY_MISS` (нет заготовки/записи); `PROTOCOL_VIOLATION` (ответ без `NEXT_STEP`/`CONFIDENCE` — ошибка модели). Об остальном — `CUE_INSTRUCTIONS.md` §5.

## 5. Восстановление и сохранение состояния
Состояние эпизода — каталог `lab_data/state/<имя>/` (SQLite Soul в `…/mentaury/` + `journal.jsonl`, `episode_log.jsonl`, `env/`). Снимок и восстановление (SQLite WAL → копировать файл нельзя; использовать backup API):
```bash
python3.13 -B tools/snapshot_state.py lab_data/state/<имя> snapshots/<имя>-<UTC>      # SHA256SUMS внутри
mkdir -p restored/state && cp -r snapshots/<имя>-<UTC> restored/state/<имя>
(cd restored/state/<имя> && sha256sum -c SHA256SUMS --quiet)
python3.13 -B -m obslab state --config C --lab-root restored --state-name <имя> --verify
```
`tools/snapshot_state.py` проверен **только на демо-состоянии** (снимок → проверка сумм → `state --verify` дал тот же `snapshot_hash`); на реальном состоянии не запускался (его нет). Останавливать процессы перед снимком. Снимки на Drive — неизменяемые копии в `Backups/`; активную БД на Drive не держать.
Для эпизодов: после восстановления продолжать `episode resume <ID> --state-name <имя> --format A|B`. Восстановление данных **не** восстанавливает «понимание»: новый исполнитель получает записи, статусы и хэши, контекст строит заново.

## 6. Известные ограничения и следующее действие
Ограничения: ZIP `docs/KNOWN_LIMITATIONS.md` (30 пунктов), ключевые — C неполная (3 из 12 компонентов Soul), сопоставимость B и C не установлена, ответы FIXTURE авторские, LIVE не запускался, RESUME-A — шаблонная проза, терминальные beliefs не пересматриваются.
**Следующее действие (Cue):** выполнить раздел 2 на втором хосте, зафиксировать фактические результаты и расхождения (только после этого статус восстановления может стать VERIFIED), затем пилот 6×2 в FIXTURE/REPLAY по `CUE_INSTRUCTIONS.md`.
