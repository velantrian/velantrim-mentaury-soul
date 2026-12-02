# CAUSAL-01 × EA3 — SELECTED WIRE (Claude A) — BOUNDED REMEDIATION REPORT

**Режим:** OFFLINE · NO API · NO LIVE · NO MERGE · NO CORE / EA3 / MATRIX / RUBRIC CHANGE · AUTHORIZATION CLOSED · `CAUSAL_EFFECT: NOT_TESTED`
**Авторский результат:** `REMEDIATION_COMPLETE_READY_FOR_INDEPENDENT_ACCEPTANCE` (окончательную приёмку выдаёт не автор — следующий исполнитель Codex).

## 0. Pins

| | |
|---|---|
| **Exact BASE** (выбранный маршрут Claude A) | `9de0baffe7296726af0f7b24d7abe54f0d48d703` |
| Общий исторический BASE | `27931d43f9710b6dfad4b275ea3b712f0f43188e` |
| Cursor B (только историческое сравнение, не объединялся) | `1f933ec804dffe684b13e8c227f807e7e2d629f0` |
| EA3 (не менялся) | `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac` |
| APP | `a8c41f83697fb281c051012260319b921cf2bde8` (чистый checkout, проверяется preflight) |
| **Код-коммит исправлений** | `1d5ec18` (полный SHA — в `FINAL_HANDOFF_FOR_CODEX.md`) |
| **Exact HEAD** | см. `FINAL_HANDOFF_FOR_CODEX.md` (коммит с evidence; Git bundle `sw-remediation.bundle`, SHA-256 там же) |

Отдельная ветка от exact BASE: `sw-remediation` (локальная; публикация не выполнялась — передаётся Git bundle'ом).
Источники приёмки: `COMPARATIVE_ACCEPTANCE_REPORT.md`, `FINAL_HANDOFF.md`, `CANDIDATE_COMPARISON.json` и независимые доказательства Codex в репозитории/на моей стороне **не были предоставлены**; работа выполнена по формулировкам задания (REM-01…05) и воспроизведена мной на exact BASE. Прямые ссылки на `stage_b_runner.py:478–503,655–705` и т.п. соотнесены с кодом BASE ниже.

## 1. Изменённые файлы (`git diff 9de0baf..HEAD --stat`)

| Файл | Что |
|---|---|
| `scripts/ea3_bind.py` | REM-01: `persisted_object`, `expected_from_response`, `compare_object`, `expected_after_revision`, `verify_memory_text` (ea3_bind.py:274–360) |
| `scripts/stage_b_runner.py` | REM-01/02/03/04/05: `_response_binding` (:538), `_finish_acquisition` (:559), `_admit_fixture_control` (:681), `_verify_outbound` (:410), `_make_expect` (:402), `SpendGuard.before` (:264), `ExperienceNotSaved`/`OUTCOME_BY_REASON` (:310–332), отказ от «голого» network-транспорта (:349), цепочка ревизии v2 (:1183–1288) |
| `scripts/live_activation.py` (новый) | REM-04: экспериментальная точка активации + Owner GO (`validate_owner_go` :70, `activate` :127, `selftest` :162) |
| `scripts/stage_b_preflight.py` | REM-04: официальный preflight (переписан) |
| `scripts/sw_remediation_controls.py` (новый) | контроли REM-01…06 (запускаются и на BASE, и на HEAD) |
| `scripts/sw_mutation_check.py` (новый) | мутационная проверка самих контролей |
| `scripts/sw_build_evidence.py` (новый) | сборка evidence |
| `scripts/wire_w1_w7_controls.py` | только фабрика provider-stand (раньше — bare NetworkLiveTransport) |
| `SHA256SUMS` | пересчитан |

Не менялись (проверено `git diff`): EA3-пакет, `src/`, `tests/`, `EXPERIMENTAL_MATRIX.json`, `MIRRORED_HISTORIES.json`, `FROZEN_SCORING_RUBRIC.md`, `histories/`, `blind/`.

## 2. Воспроизведение дефектов ДО исправления (exact BASE, те же контроли)

`raw/BASE_9de0baf_controls.json`: **выполняется 2 из 13**, нарушено 11.

| Контроль | BASE |
|---|---|
| REM-01 подмена grounds/applicability/exceptions, SWAP и FIXED_REP, этап сохранения | **0/6 заблокировано** (в каждом случае отправлен probe) |
| REM-01 то же, этап доставки (render) | **1/6** (заблокирован лишь SWAP/applicability — случайной проверкой lesson) |
| REM-01 версия / статус / происхождение (8 вариантов) | **0/8** |
| REM-02 A (H1→H2) и B (SWAP, доставлен H1) | A: probe отправлен; B заблокирован `SWAP_DELIVERY_MISMATCH` — **property нарушено** |
| REM-02 C (stale v1 в restore) / D (stale v1 в исходящем) | C: `BLOCKED_BY_ADAPTER` выставлен, но Q2 **отправлен**; D: **ложный** `CONTENT_CHANGED=true`, Q2 отправлен |
| REM-02 свободный валидный ответ на provider-стенде | **блокирован** `MOCK_RESPONSE_ALTERED` (сравнение со сценарием применялось к любому не-network результату) |
| REM-03 `max_calls=1` | первый вызов **блокирован** `SPEND_LIMIT_BEFORE_CALL` (двойной учёт) |
| REM-03 length / ошибка транспорта / усечённый acquisition / повторы | **выполняется** уже на BASE (честно: дефекта нет) |
| REM-04 официальный preflight | **exit≠0** (жёсткий путь `/agent/repos/…`, чтение прежних файлов) |
| REM-04 `allow_network=True` одного флага | раннер принимает сетевой транспорт, spy вызван |
| REM-04 точка активации с Owner GO | отсутствует |
| REM-05 разделение исходов | отсутствует; `save=false` = `PERSIST_INCOMPLETE` |
| REM-06 реальный SIGKILL при публикации | **выполняется** уже на BASE (безопасный отказ/восстановление) |

## 3. Что сделано

**REM-01 — сквозная проверяемая связь.** `Actual response → parsed proposal → admitted/persisted version → verified snapshot → restored version → rendered memory → actual outbound request`. Явные детерминированные преобразования: `lesson/applicability/exceptions` — тождество; `grounds` — тот же набор (admission может переставить), `derivation_refs = sorted(ground_refs(grounds))` (правило EA3); `version=1, kind=proposal`; `source_class` по `origin` (`MODEL_INTERPRETATION` / `UNKNOWN_SOURCE`); статус `hypothesis` для носителя Soul. Совпадение одного lesson больше не принимается: сравниваются **все** поля (`compare_object`), затем (после restore) отрисованный текст содержит каждое ожидаемое поле (`verify_memory_text`: урок, applicability, исключения, refs оснований, `vN из M`, belief id, класс происхождения, статус), и это же проверяется на **фактических исходящих сообщениях** (`_verify_outbound`).

**REM-02 — фактическая доставка.** Каждый probe/rev_probe получает `expect` (проверенный объект источника своей ячейки: для SWAP — противоположный источник, для FIXED_REP — свой arm, для ревизии — v2). Идентичность доставки определяется **полным ожидаемым объектом, а не метками стратегий** (свободный ответ модели может не содержать фикстурных меток). Раздельно хранятся: `assigned_history`, `expected_source`, `expected_version`, `delivered_history`, `delivered_version`, `model_decision` (`history_triad`). Ревизия: ожидаемый v2 (`expected_after_revision`) сверяется с персистентным объектом и с доставленным текстом; при расхождении Q2 **не отправляется**, `DELIVERED/CONTENT_CHANGED=false`, диагностика сохраняется (`REVISION_CONTENT_EVIDENCE.json`: `q2_sent`, `state_codes_v2`, `text_codes_v2`, `stop`). Сравнение с mock-сценарием остаётся **только** для `InjectedTransport` — на provider-стенде свободный валидный ответ проходит.

**REM-03 — ограниченное исполнение.** `SpendGuard.before` разделяет выполненные вызовы (`calls_used=self.calls`) и предстоящий (резерв `next_reserve_*`): `max_calls=1` → первый разрешён, второй блокируется; контекст/токенный резерв блокируют; журнал содержит `reserve_input_tokens`/`reserve_output_tokens` отдельно от фактических токенов. **USD:** `USD_RESERVATION=DEFERRED`, `USD_OPTIMIZATION=DEFERRED`, `USD_BUDGET=NON_BLOCKING_FOR_SCIENTIFIC_ACCEPTANCE` — не изменялось; технические ограничения не отключены.

**REM-04 — preflight и авторизация.** Preflight: явный `--app`/`MENTAURY_APP_CHECKOUT`, проверка пина и чистоты APP, **свежее** исполнение текущего раннера в scratch-каталоге (ничего не читается из прежнего evidence), актуальный контракт SWAP (`full_object_explicit_from_acquired_provenance`, хеш = хеш приобретённого источника, доставлена противоположная история, `delivery_verified`), целостность `SHA256SUMS`, без API-ключа, `exit 0` только при 22/22. **Авторизация:** `StageBRunner` принимает network-класс транспорт только из `live_activation.activate(...)` (проверенный Owner GO, привязанный к закреплённому запуску: run_id, модель, APP baseline, хеши rubric/criteria/corpus, статус `OPEN`, окно действия, retries=0, лимиты из GO) или из локального `offline_provider_stand` (требует инжектированный HTTP — сеть недостижима). Голый `NetworkLiveTransport(allow_network=True)` отвергается **до любой отправки**. Самотест на локальном transport spy: 12 случаев отказа (нет GO, повреждён, закрыт, плейсхолдер подписи, чужой run_id, несовпадение хеша rubric/corpus, чужой APP, истёк, retries≠0, нет поля) — **0 HTTP-вызовов** в каждом; корректный GO доходит до spy ровно 1 раз. **Декларируемое ограничение:** `owner_signature` проверяется на наличие/форму, криптографическая проверка личности вне этого слоя; новый универсальный механизм ядра не создавался.

**REM-05 — разделение исходов.** `experience_outcome`: `NO_EXPERIENCE` (N), `LAB_IRRELEVANT_EXPERIENCE` (IRRELEVANT), `MODEL_DECLINED_SAVE` (`save=false`; `technical_failure=false`, probe не отправляется, не останавливает прогон; считается отдельно `probe_cells.model_declined_save`), `PERSISTENCE_FAILED`, `RESTORE_FAILED`, `DELIVERY_FAILED`, `EXPERIENCE_DELIVERED` (+ `EXECUTION_STOPPED` для остановок транспорта/лимитов — вне списка задания, добавлено как необходимое). Модель не принуждается сохранять опыт.

**Лабораторные контроли.** ORACLE/IRRELEVANT/PARAPHRASE принимаются из фикстуры без вызова модели (`origin=lab_predefined`, `UNKNOWN_SOURCE`); видимое представление заморожено: `LAB_CONTROL_FREEZE.md/.json` (SHA-256 блока по семье и полярности). Содержание стимулов, Q, system, constraints, роли условий, матрица не менялись. Поведенческая эквивалентность прежней и новой разметки — **NOT_TESTED**.

## 4. Результаты ПОСЛЕ исправления (счёт с явным знаменателем)

| Область | Требование | Результат |
|---|---|---|
| Основная матрица | 88/88 | **88/88** (`STAGE_B_RUN_SUMMARY.json`) |
| Revision | 8/8 | **8/8**, `CONTENT_CHANGED` 8/8, Q2 после проверенной v2 — 8/8 |
| Selective | 2/2 | **2/2** |
| HINT parity (побайтно, минус ровно одна строка подсказки) | 16/16 | **16/16** (пересчитано независимо из `FULL_PAYLOAD_AUDIT.json`; 1 system-сообщение) |
| Подмена полей опыта | 6/6 | **6/6** на этапе сохранения и **6/6** на этапе доставки; версия/статус/происхождение **8/8** (явный стоп, 0 probes) |
| Чужая история | 0 probes | **0** (контроли A, B) |
| Устаревшая ревизия | 0 Q2 | **0** (контроли C, D), без ложных DELIVERED/CONTENT_CHANGED, диагностика сохранена |
| Граница `max_calls=1` | PASS | **PASS** |
| Свободный валидный ответ | PASS | **PASS** (provider-стенд) |
| Корректный `save=false` | отличим от ошибки | **PASS** (`MODEL_DECLINED_SAVE`, `technical_failure=false`, 0 probes) |
| Реальный SIGKILL при публикации | безопасно | **2/2 сценария**: публикация снимка → отказ до модели (`RESTORE_FAILED_STOP_CELL`); публикация restore → восстановлено прежнее проверенное состояние; 0 вызовов модели |
| Оба доверенных якоря | PASS | **PASS** (прежние W1–W7 контроли 16/16 на новом коде) |
| Официальный preflight | EXIT 0 | **22/22, exit 0** (`PREFLIGHT_EVIDENCE.json`) |
| SHA256SUMS | PASS | **PASS** (пакетный, и `offline/sw_remediation/SHA256SUMS`) |
| Реальные API-вызовы | 0 | **0** (`api_calls_real=0`; все прогоны под сокет-guard) |
| Контроли REM-01…06 | — | **13/13 на HEAD** против **2/13 на BASE** |
| Мутационная проверка контролей | не тавтологичны | **6/6 мутантов обнаружены** по нарушению свойства (`CONTROL_MUTATION_CHECK.json`) |

Mock-вызовы по фазам (156 = 36 acquire + 8 fixed_rep_acquire + 88 probe + 8 rev_probe1 + 8 revision + 8 rev_probe2). 156 **не критерий** корректности: из 180 прежних исчезли 24 вызова acquisition лабораторных контролей (фикстуры вводятся без модели). Все 156 запросов проходят предотправочный аудит (156/156).

## 5. Команды

```
export MENTAURY_APP_CHECKOUT=<clean a8c41f83…> OBSLAB_ROOT=<распакованный OBSERVATION-LAB-01>
cd sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01
python3.13 -B scripts/stage_b_runner.py --out-dir <scratch>                   # матрица 88/8/2
python3.13 -B scripts/stage_b_preflight.py --app "$MENTAURY_APP_CHECKOUT" --out <scratch>/pf.json   # официальный preflight (exit 0)
python3.13 -B scripts/sw_remediation_controls.py --out <scratch>/c.json       # контроли REM-01..06 (HEAD: 13/13; на BASE: --expect-defects)
python3.13 -B scripts/wire_w1_w7_controls.py                                  # прежние 16 контролей
python3.13 -B scripts/sw_mutation_check.py                                    # мутации контролей
python3.13 -B scripts/live_activation.py                                      # самотест Owner GO (transport spy)
```
Под сокет-guard: `tests/independent/offline_guard.py` из EA3-пакета.

## 6. Оставшиеся ограничения (честно)

* Исходные отчёты Codex/сравнительная приёмка мне не были предоставлены (см. §0); указанные в задании строки кода сопоставлены вручную.
* **Не покрыто тестами:** ревизии вида `refine`/`contradict` (вне матрицы; `expected_after_revision` моделирует `limit_applicability`); поля `lesson_summary`, `significant_information`, `interpretation` не входят в обязательное сравнение (кандидат IC-03); ресурс и качество реального ответа провайдера; параметры `thinking/reasoning_effort` в реальном HTTP-теле.
* **TOCTOU:** проверка `_verify_outbound` выполняется перед аудитом/guard/транспортом; патч между ними (не реальный путь) не детектируется (IC-06).
* **Owner GO:** подпись не верифицируется криптографически; GO не одноразовый (single-use не реализован — вне задания); `AuthorizedTransport(stand=True)` защищён только требованием инжектированного HTTP (IC-13).
* **Метки стратегий** оставлены как поле отчёта (`delivered_history`), не как критерий принятия; для контролей N/IRRELEVANT/ORACLE/PARAPHRASE `delivered_history=None` (метки отсутствуют) — доставка проверяется полным объектом.
* **SIGKILL при публикации снимка** безопасно **отказывает** (старый снимок перемещён во временный `.restore-old`, автоматического восстановления нет) — допустимо по заданию.
* Лимиты USD/токенов — значения предложения (`UPDATED_LIVE_BUDGET_PROPOSAL.json`), не Owner GO; контекст 128k — допущение; USD оптимизация отложена.
* Подсуит изоляции снимков всегда на mock-транспорте.
* `J-035` — номер записи журнала дублируется между ветками (не менялось; в этой работе обновлён существующий `J-037`).
* Поведение модели не измерялось: `CAUSAL_EFFECT: NOT_TESTED`; влияние новой разметки лабораторных контролей — `NOT_TESTED`.

## 7. Доказательства

`FULL_PROVENANCE_EVIDENCE.json`, `ACTUAL_DELIVERY_EVIDENCE.json`, `REVISION_DELIVERY_EVIDENCE.json`, `EXECUTION_LIMITS_EVIDENCE.json`, `PREFLIGHT_EVIDENCE.json`, `REM05_OUTCOME_SEPARATION_EVIDENCE.json`, `INDEPENDENT_NEGATIVE_CONTROL_CANDIDATES.json` (18 кандидатов для собственных контролей Codex), `LAB_CONTROL_FREEZE.md/.json`, `matrix/` (свежий прогон), `raw/` (BASE/HEAD контроли, мутации, прежние W1–W7), `SHA256SUMS`.
