# PORTABLE SANDBOX 01 — Component Integration Feasibility Review · RESEARCH VIEW

Режим: READ-ONLY · ARCHITECTURAL ANALYSIS · RESEARCH ONLY. Код проектов не менялся, PR/merge/внешние API/эксперименты не выполнялись, ничего из изучаемого кода не запускалось.
Статусы: `IMPLEMENTED` · `PARTIALLY_IMPLEMENTED` · `SPEC_ONLY` · `NOT_IMPLEMENTED` · `NOT_VERIFIED` · `INCOMPATIBLE`. Метки происхождения: **[я]** прочитано/проверено мной по коду · **[агент]** из отчёта подагента (читал код, цитаты путь:строка), мной выборочно перепроверено только там, где помечено «перепроверено» · **[вывод]** вывод аудитора.

## 0. Изученные версии (точные SHA)

| Проект | Commit SHA | Как получен |
|---|---|---|
| Mentaury Soul | `main` = `179ca3776137cb840b5599925346b8fc54f578e9` (docs-коммит); **код = `a8c41f83697fb281c051012260319b921cf2bde8`** | `git ls-remote`; деревья `src/`, `tests/`, `pyproject.toml` на обоих SHA **идентичны** (tree `5958712f…`, `9c7ca5cc…`, `c1daf66c…`) [я] |
| Crystal | `383926ec7981462e60bad62c8334f1d5a5ede4e0` (main, 2026-11-30) | shallow clone, scratchpad |
| Titan | `155f20ddecdadca3591cdcbcfcbe6c216ac77ab1` (main, 2026-11-30) | shallow clone, scratchpad |
Контекст владельца: рабочий журнал Drive (`MENTAURY — Journal · START HERE`, прочитан только на чтение): порядок испытаний 1) Soul+LLM(FIXTURE) 2) +Crystal 3) отдельно +Titan 4) совместная — только после проверки интерфейсов; SQLite — согласованными снимками; секреты не в Drive. Совместимость Crystal/Titan в журнале = `NOT_VERIFIED`.

**Ключевой факт:** ни в одном из трёх репозиториев нет кода, ссылающегося на другой (`import mentaury`, `velantrim_titan`, `velantrim_memory.db` в Titan и т. п. — grep по `.py`, 0 совпадений) [я]. **Готовой интеграции нет ни в одной паре**; всё ниже — оценка осуществимости через существующие внешние интерфейсы.

---

## 1. Карта существующих возможностей

### 1.1 Mentaury Soul (код `a8c41f83…`; ~17 тыс. строк Python, 0 runtime-зависимостей, Python **только 3.13**: `requires-python >=3.13,<3.14`) [я]

| Возможность | Статус | Основание (путь:строка) | Примечание |
|---|---|---|---|
| Сохранение состояния (файловая SQLite, события+payload) | IMPLEMENTED | `src/mentaury/storage/sqlite_store.py:249 SQLiteEventPayloadStore`, `connect :266`, `initialize_schema :304`, `append_one :425`, `load_event :509`, `load_payload :518`, `list_stream :581` | `PRAGMA journal_mode = WAL` (стр. 90) → при живой БД есть `-wal/-shm` |
| Атомарные пакеты, идемпотентность | IMPLEMENTED | `storage/atomic_batch.py`, `storage/idempotency.py` | |
| История событий, хэш-цепочка | IMPLEMENTED | `storage/sealing.py`, `contracts/envelopes.py` | |
| Восстановление/проверка: R0 целостность, R1 replay | IMPLEMENTED | `storage/integrity.py:117 R0IntegrityVerifier`, `replay/engine.py:94 R1ReplayVerifier`, `:71 make_replay_snapshot` | мной упражнялось через лаб (FIXTURE-тесты, 29/29) |
| Резервное копирование/перенос БД | **NOT_IMPLEMENTED** | в `storage/` нет backup/restore/export | снимок = внешний `sqlite3.Connection.backup` (вывод) |
| Происхождение утверждений (PCR), claim→belief (CBP) | IMPLEMENTED | `claims/representation.py:141 represent_provenance_claim`, `claim_belief_binding/lifecycle.py:44` | |
| Пересмотр убеждений | PARTIALLY_IMPLEMENTED | `beliefs/lifecycle.py:37 BeliefLifecycle`, `beliefs/evidence_gate.py:33` | терминальные статусы (`supported/contradicted/superseded`) не пересматриваются; terminal reconsideration `NOT_IMPLEMENTED` (V1.1/V2 backlog) |
| Неопределённость | PARTIALLY_IMPLEMENTED | статусы `hypothesis…unresolved`; исходы гейта `inconclusive/conflict`; `INIT-01` — SPEC | типизированная неопределённость (Native A7) — SPEC_ONLY |
| Допуск по свидетельствам | IMPLEMENTED | `evidence/gate.py:43 EvidenceGate`; политика `mentaury-evidence-contextual-v1` | только тип `contextual`; независимость `source_group` не проверяется |
| Ограничения/полномочия | PARTIALLY_IMPLEMENTED | `capabilities/lease/resolver.py:31 resolve_capability_lease` (чистая функция); `AuthorityRef` не валидируется; runtime/action NOT_AUTHORIZED | |
| Удаление | IMPLEMENTED | `storage/redaction.py:223 SQLiteRedactionExecutor` (редакция в том же потоке) | не связана с удалением в других системах |
| Точки взаимодействия с LLM | **NOT_IMPLEMENTED** | в `src/` нет сетевого/LLM кода (grep) [я] | LLM-слой — только в лабе (`obslab/llm.py`) |
| Точки взаимодействия с внешней памятью | NOT_IMPLEMENTED как интерфейс; **возможны через данные** | `EvidenceRecord` (`evidence/contracts.py`: `source_group`, `provenance_ref`, `content_digest`, `observed_at`, `reliability_milli`, `relevance_milli`), `ProvenanceSource.source_ref`, `non_projection` `provider_ref` | Soul принимает внешний результат только как *claim/evidence-запись* от вызывающего кода |
| Восстановление после прерывания | IMPLEMENTED на уровне хранилища | атомарные батчи + R0/R1 | уровень «дела/решения/действия» в Soul отсутствует (журнал дел — в лабе) |
| CLI / сервис | NOT_IMPLEMENTED | в `pyproject` нет scripts; есть `scripts/validate.py`, `check_doc_freshness.py` | |
| Контейнер | NOT_IMPLEMENTED | нет Dockerfile/compose; CI: `ci.yml`, `typecheck.yml`, `python314-compat.yml` | |

### 1.2 Crystal (`383926ec…`; stdlib-only, Python ≥3.11, CI 3.11+3.12, **AGPL-3.0**, 172 test-файла, покрытие 100% по CI-гейту) [агент; пункты «перепроверено» — мной]

| Возможность | Статус | Основание | Интерфейс / примечание |
|---|---|---|---|
| Долговременная память L1 (SQLite) | IMPLEMENTED | `core/memory.py:190 SQLITE_PATH = env VELANTRIM_DB, default ./data/velantrim_memory.db` (перепроверено) | путь читается **при импорте**, относительный к cwd |
| Граф L3 | IMPLEMENTED (sqlite по умолчанию); Ladybug/Neo4j `pragma: no cover` | `core/l3_graph.py` | профиль хранилища пишется в `~/.velantrim/velantrim-storage-profile.json` (вне каталога данных) |
| Факты и свидетельства | IMPLEMENTED | `facts`, `evidence_spans`; `core/evidence.py:65 attach_evidence` | **прикрепление evidence недоступно через CLI/API/MCP — только Python** |
| Происхождение, чеки, цепочки | IMPLEMENTED | `core/provenance.py:90 build_receipt`, `provenance_chain.py`, `audit_log` | CLI `receipt`, `verify-receipt`, `audit`, `audit-verify`; API `GET /receipt` |
| Связь утверждение↔источник | IMPLEMENTED | spans: `source_uri, source_sha256, claim_sha256, lineage_id, independence_class` (без текста источника) | |
| Изменение записей | PARTIALLY_IMPLEMENTED | `memory.update_fact:1175` (CAS), `reconcile.supersede:299` | CLI «править claim» нет |
| Удаление / ограничение | IMPLEMENTED | `core/erasure.py:87 erase_fact`, `compliance.restrict_processing`; CLI `erase/restrict/session-erase` | не через API/MCP; не доходит до бэкапов |
| Резервное копирование / восстановление | **PARTIALLY_IMPLEMENTED** | `core/storage_backup.py:86` (sqlite backup API), `storage_restore.py:28`; `SQLITE_TABLES = (nodes, vectors, edges, entities, mentions, meta)` (перепроверено) | **только L3**; L1 (факты, evidence, audit, erasure) **не покрыт** («L1 operational memory is not exported»: `docs/architecture/SQLITE_LOGICAL_EXPORT.md:137`, перепроверено) |
| Извлечение для внешнего потребителя | IMPLEMENTED | MCP (stdio, **только чтение, 6 tools**: `search, memory_report, get_fact, fact_history, find_conflicts, verify_receipt` — перепроверено), CLI `ask`, REST `POST /ask` | поиска/списка фактов по REST нет |
| Поиск | IMPLEMENTED | `core/pipeline.py:476` (косинус + spreading activation, RRF `:702`); `core/embedding.py` | по умолчанию `HashingEmbedder`; `VELANTRIM_EMBEDDER=auto` пытается `sentence-transformers` и при сбое откатывается на Hashing (`embedding.py:236-260`, перепроверено) → при установленном extra возможна загрузка модели из сети; **FTS/BM25 нет** |
| Противоречия | IMPLEMENTED (эвристика) | `core/contradiction.py:125` (отрицание/антонимы/числа; EN+RU) | по умолчанию advisory |
| Устаревание | PARTIALLY_IMPLEMENTED | `applicability.select :306` (`as_of`), `consolidate.py:38` не подключён | |
| Допуск записи | IMPLEMENTED | `ingest.py:408-410` Guardian → `truth_gate.py:23` (фикс. порог 0.05) → ESM | библиотечная граница, не сетевая |
| LLM | PARTIALLY_IMPLEMENTED (опционально) | `core/generation.py:75 AnthropicGenerator` | только Anthropic; по умолчанию extractive |
| Идентичность/«self» | SPEC_ONLY | `docs/PERSONAL_OVERLAY_RFC.md`, `ESSENCE_ROUTES_RFC.md`, `SPARK_RFC.md` | |
| Лицензия | — | **AGPL-3.0** | |

### 1.3 Titan (`155f20dd…`; 842 `.py`, ядро — stdlib, Python ≥3.11, CI 3.11, образ `python:3.11.15-slim@sha256…`, **MIT**, 387 test-файлов) [агент; «перепроверено» — мной]

| Возможность | Статус | Основание | Интерфейс / примечание |
|---|---|---|---|
| Лексический поиск без зависимостей | IMPLEMENTED | `core/pipeline.py:499 class BM25`, `:641`, `core/ngram_index.py:54` (SQLite FTS5 trigram) | `pipeline.retrieve(...)` `:730` |
| Гибридный поиск (BM25+dense+RRF) | PARTIALLY_IMPLEMENTED | `core/hybrid_retriever.py:125,191,385,478`; режим по умолчанию `hybrid` | без `rank-bm25` скатывается на **наивный TF** (`:148-182`, перепроверено); dense без extras пуст; **`HybridRetriever(facts)` строится без reranker** (`pipeline.py:152`, перепроверено) |
| Семантический (dense) | PARTIALLY_IMPLEMENTED (опционально) | `hybrid_retriever.py:54,283-300` (`SentenceTransformer`) | офлайн-защиты нет (загрузка из HF при первом использовании — вывод) |
| Cross-encoder rerank | SPEC_ONLY в продукте | `hybrid_retriever.py:429` | не подключён |
| «BM25 zero score» | IMPLEMENTED (обработано) | `hybrid_retriever.py:162-176`, `tests/test_bm25_small_corpus.py` | членство — по пересечению токенов, не по знаку IDF |
| Отбор свидетельств и контекст для LLM | IMPLEMENTED | `core/facts_pack.py:282 FactsPackBuilder`, `:214 to_llm_prompt_section`, `pipeline.py:799 build_facts_pack` | чистый Python, без сервера и LLM, но читает факты из БД |
| Модель-независимое чтение | IMPLEMENTED (не подключено) | `core/model_free_core.py:179 ModelFreeCore.query` (перепроверено) | лучшая точка входа «только чтение»; вызывается лишь тестами |
| Поиск по истории деятельности | PARTIALLY_IMPLEMENTED | `core/conversation_consolidation.py:77` (`LIKE`), `core/continuity/*` (disabled), `audit_chain.py:478` | серверного вызова нет |
| Аудит / TRACE | IMPLEMENTED | `core/audit_chain.py` (`memory_events`, `verify_chain`) | TRACE запроса не сохраняется |
| Противоречия | PARTIALLY_IMPLEMENTED | `core/contradiction_resolver.py:107,160` (флаг off), `truth_maintenance.py:370` (ручной), `contradiction_registry.py` (NLI, **в памяти**) | в prod-compose почти всё отключено |
| Устаревшие сведения | PARTIALLY_IMPLEMENTED | `fsrs.py`, `decay_orchestrator.py` (флаг off, действует на Velum-синапсы), `fact_decayer.py` (нет вызовов, нет тестов) | на факты в основном пути не действует |
| Хранилище | IMPLEMENTED | `core/memory.py:75 VELANTRIM_DB_PATH` (`./data/velantrim.db`), WAL; Ladybug опц.; Postgres **NOT_IMPLEMENTED** | **`_GLOBAL_STORE = SQLiteGraphStore(SQLITE_PATH)` создаётся при импорте** (`memory.py:4592`, перепроверено) → импорт создаёт/меняет файлы БД |
| Миграции | IMPLEMENTED | `migrations/008..022`, `scripts/apply_migrations.py` | авто-копия БД перед миграцией |
| Резерв/восстановление | PARTIALLY_IMPLEMENTED | `scripts/prod_volume_backup_restore.py` | холодный `tar` каталога данных; ≥3 независимых SQLite; атомарного снимка нет |
| Удаление | IMPLEMENTED | `core/erasure_coordinator.py` (durable saga), `forgetting.py` | через MCP admin; HTTP-маршрута нет |
| API агентов | IMPLEMENTED | `server.py` (91 маршрут, ключ `VELANTRIM_API_KEY`), `api/mcp_gateway.py` (17 tools с capability-уровнями reader→admin) | сервер требует extra `server` (FastAPI) |
| LLM-провайдеры | PARTIALLY_IMPLEMENTED | `core/llm_router.py:639` (**openai, deepseek, openrouter, gemini, anthropic** — перепроверено; в диспетчере нет `qwen`/локальных) | **mock/replay/fixture провайдера нет** (перепроверено: grep пуст); офлайн = `LLM_PROVIDER=none` |
| Лицензия | — | **MIT** | |

---

## 2. Матрица совместимости и четыре конфигурации

**Принцип, из которого следует всё остальное [вывод]:** Soul остаётся единственным владельцем убеждений, решений и журнала дел; Crystal и Titan — *источники свидетельств/контекста*. Их выводы входят в Soul только как claim/evidence-записи с происхождением (`tool output ≠ belief`, `retrieval ≠ evidence`); статусы Crystal (ESM) и Titan (ESM) в статусы Soul не переносятся.

| | A: Soul+LLM | B: Soul+Crystal+LLM | C: Soul+Titan+LLM | D: Soul+Crystal+Titan+LLM |
|---|---|---|---|---|
| Осуществимость | **IMPLEMENTED** (Observation Lab 01 v1.1.0: FIXTURE/REPLAY протестированы, LIVE не запускался) | осуществимо без изменения ядер через адаптер вне проектов; адаптер **NOT_IMPLEMENTED**, запуском **NOT_VERIFIED** | осуществимо через адаптер; адаптер **NOT_IMPLEMENTED**, запуском **NOT_VERIFIED** | **требует дополнительного компонента** (адаптер между хранилищами; **INCOMPATIBLE** без него); без решения об источнике истины не рекомендуется |
| Зависимости | Python 3.13, stdlib | Python 3.11/3.12 (Crystal CI) отдельным интерпретатором; stdlib | Python 3.11 (Titan CI/образ); stdlib для библиотечного режима, extra `server` для REST/MCP | оба интерпретатора + мост между хранилищами |
| Существующие интерфейсы | `obslab` CLI, библиотека Soul | CLI `velantrim ingest/ask/receipt/audit/erase`; MCP `search/get_fact/fact_history/find_conflicts/verify_receipt` (stdio, read-only); REST `/ingest /ask /receipt /evidence/{id}` (extra `api`) | библиотека `core.pipeline.retrieve / run`, `core.model_free_core.ModelFreeCore.query`, `core.facts_pack.FactsPackBuilder`; REST `POST /query`, MCP `search_facts` (server extra) | как B и C |
| Направление данных | сценарий → Soul (claim/evidence/gate) → текст → LLM | синтетические факты → Crystal (`ingest`, Guardian+TruthGate) ; запрос → Crystal (`ask`/MCP `search`) → факты+чек → адаптер → **Soul claim + EvidenceRecord** (`source_group="crystal:…"`, `provenance_ref` = digest чека, `content_digest` = хэш claim) → Gate Soul → контекст LLM | синтетический корпус → Titan (`store_fact`/`POST /facts`, собственный ESM) ; запрос → Titan retrieval → `FactsPack` → адаптер → **Soul claim + EvidenceRecord** → Gate Soul → контекст LLM (`to_llm_prompt_section` + рендер состояния Soul) | два хранилища фактов → два владельца ESM → адаптер Crystal→Titan (копия-индекс) или Titan над данными Crystal (читателя Crystal-БД в Titan нет: grep) |
| Владелец состояния | Soul: убеждения/события; лаб: журнал дел, лог исследователя | Soul: убеждения/решения; **Crystal: факты, spans, чеки, стирание**; лаб: журнал дел | Soul: убеждения/решения; **Titan: факты, индекс, retrieval**; лаб: журнал дел | риск двух конкурирующих источников истины (Titan сам заявляет: «не второй trusted-evidence Canon рядом с Crystal») |
| Ограничения | Soul не хранит статусы дел; терминальные убеждения; нет LLM-слоя внутри Soul | evidence-spans только через Python (`core.evidence`); L1 без backup-инструмента; AGPL; erase только CLI; `~/.velantrim` вне данных | импорт `core.memory` создаёт БД; hybrid без extras = naive TF; dense без офлайн-защиты; нет mock-LLM; контрадикции/устаревание в основном пути выключены | всё из B и C + дублирование (§4) |
| Минимальный запуск | готовый ZIP лаба + checkout Soul `a8c41f83…` | `VELANTRIM_DB=<sandbox>/crystal/l1.db`, `VELANTRIM_L3_PATH`, `VELANTRIM_STORAGE_PROFILE_PATH`, `VELANTRIM_EMBEDDER=hashing`, `HOME=<sandbox>`; запуск CLI подпроцессом | `VELANTRIM_DB_PATH=<sandbox>/titan/velantrim.db` **до импорта**; изолированный cwd; режим `lexical`; extras не ставить | не определён |
| Исследовательская польза | базовая линия (RESUME-A/B, T01–T05, R01–R06) | проверка границы «retrieval ≠ evidence», кругового пути происхождения, стирания, воспроизведения чека | проверка отбора релевантного/контекста, «нулевой BM25»-класса случаев, поиска по синтетическому корпусу | сравнение двух хранилищ — но только после решения об источнике истины |

---

## 3. Перечень интерфейсов с путями

**Soul:** `src/mentaury/storage/sqlite_store.py:249` (store), `storage/integrity.py:117` (R0), `replay/engine.py:94` (R1), `evidence/gate.py:43`, `beliefs/lifecycle.py:37`, `claims/representation.py:141`, `claim_belief_binding/lifecycle.py:44`, `capabilities/lease/resolver.py:31`, `storage/redaction.py:223`. Лабораторные адаптеры (вне ядра, Observation Lab 01): `obslab/bridge.py` (владельцы Soul), `obslab/llm.py` (FIXTURE/REPLAY/LIVE), `obslab/work.py` (журнал, инспектор, RESUME), `obslab/episode.py`.

**Crystal (`console_scripts` в `pyproject.toml`):** `velantrim=core/cli.py:main` (~55 подкоманд), `velantrim-mcp=core/mcp_server.py:main` (регистрации `:116…177`), `velantrim-api=core/api.py:main`, `velantrim-storage=core/storage_ops.py:main` (`backup/verify/restore/status/export-logical`), `velantrim-doctor`. Python: `core.query_pipeline.search/query`, `core.ingest.ingest`, `core.memory.store_fact/get_fact`, `core.evidence.attach_evidence`, `core.provenance.build_receipt/verify_receipt`, `core.erasure.erase_fact`.

**Titan:** `core/pipeline.py:730 retrieve`, `:1262 run`, `:799 build_facts_pack`; `core/model_free_core.py:179`; `core/facts_pack.py:282`; `core/context_pack.py:817` (требует `WorkingMemoryPlan`/`KnowledgeCapsule`, только shadow-использование); `core/audit_chain.py:478`; REST `server.py` (`POST /query :2436`, `GET /facts :2736`, `POST /facts :2902`); MCP `api/mcp_gateway.py:127-225`, реестр `core/tool_registry.py`; `scripts/apply_migrations.py`, `scripts/prod_volume_backup_restore.py`.

---

## 4. Дублирующиеся функции (Crystal ∩ Titan ∩ Soul)

| Функция | Crystal | Titan | Soul | Комментарий |
|---|---|---|---|---|
| Машина эпистемических статусов + допуск записи | ESM + Guardian + TruthGate (`ingest.py:408`) | ESM + Guardian/TruthGate (`truth_gate.py`) | belief lifecycle + Evidence Gate | **три** независимые машины статусов — главный риск «нескольких источников истины» |
| Происхождение / цепочки | `provenance_chain.py`, чеки v2 | `provenance_chain.py` (**заголовок: портирован из Crystal**), `audit_chain.py` | события + хэш-цепочка + PCR | |
| Журнал/аудит/TRACE | `audit_log`, `trace.py` | `memory_events`, `trace.py` (не сохраняется) | событийная история | |
| Стирание | `erasure.py` (тумбстоуны) | `erasure_coordinator.py` (сага) | `redaction.py` | три несовместимых модели; кросс-системного протокола стирания нет |
| Противоречия | эвристика `contradiction.py` | резолвер (флаг off) + NLI-реестр (в памяти) | исходы гейта `conflict`, контрадикции в `BeliefLifecycle` | |
| Забывание/устаревание | `consolidate.py` (не подключён) | `fsrs/decay/fact_decayer` (в основном выключены) | — | |
| Гибридный поиск | вектор+граф+RRF | BM25+dense+RRF | — | Crystal-docs относят retrieval composition к Titan |
| Граф L3 / Ladybug | `l3_graph.py` | `core/backends/ladybug_graph.py` | — | два независимых адаптера Ladybug |
| MCP | 6 tools, read-only | 17 tools, capability-уровни | — | разные модели авторизации |
| Код, портированный между проектами | — | `provenance_chain, truth_maintenance, embedding_store, crypto, pii, compliance, entity_resolver, …`, `migrations/012_crystal_memory.sql` (заголовки в коде) | — | риск расхождения версий |
**Совместимость по данным:** схемы БД Crystal (`velantrim_memory.db`) и Titan (`velantrim.db`) разные; прямого читателя нет → **INCOMPATIBLE без адаптера** [вывод].

---

## 5. Реальные технические блокеры (не гипотезы)

1. **Нет интеграции ни в одной паре** (grep 0). Любая конфигурация B/C/D требует адаптера вне ядер (допустимо по решению владельца J-002).
2. **Версии Python:** Soul строго 3.13; Crystal CI 3.11/3.12 (3.13 `NOT_VERIFIED`), Titan CI 3.11 (образ 3.11.15). Единый интерпретатор для всех трёх не доказан → раздельные интерпретаторы/venv и подпроцессная граница. В этой среде есть 3.11/3.12/3.13.
3. **Лицензии:** Soul — proprietary, Crystal — AGPL-3.0, Titan — MIT. Импорт кода Crystal в процесс с кодом Soul и включение копий в передаваемый пакет — вопрос владельца/юриста (не юридическая консультация); безопасная форма — ссылки на репозитории + SHA вместо вендоринга и вызов Crystal как отдельного процесса.
4. **Согласованный снимок состояния:** у Soul нет backup-инструмента (WAL); у Crystal L1 (факты/evidence/audit/erasure) нет backup-инструмента — штатный `velantrim-storage` охватывает только L3; у Titan ≥3 независимых SQLite, штатно — холодный `tar`. Атомарного снимка «БД+индексы» нет ни у кого.
5. **Побочные эффекты при импорте:** `core.memory` (Titan) создаёт глобальное хранилище и файлы БД при импорте; Crystal читает `VELANTRIM_DB` при импорте и пишет профиль в `~/.velantrim`. Без переменных окружения изоляция состояния не гарантируется.
6. **Сетевые загрузки моделей:** Crystal `VELANTRIM_EMBEDDER=auto` и Titan dense пытаются загрузить `sentence-transformers` (если установлен extra); офлайн-флага нет.
7. **Качество поиска по умолчанию:** Titan hybrid без extras = наивный TF (не BM25); reranker не подключён; Crystal — нет лексического поиска вообще.
8. **Нет mock/replay LLM** в Titan и Crystal; Titan не поддерживает локальные модели; Crystal — только Anthropic. Единый FIXTURE/REPLAY слой существует только в лабе.
9. **Крайние места функциональности только в Python-библиотеке:** прикрепление evidence в Crystal; erase в Crystal/Titan вне сетевых интерфейсов.
10. **Контрадикции и устаревание** не работают в основном пути обоих проектов (флаги off / не подключено) — как «обнаружение устаревших сведений» пока непригодны.
11. **Несовпадение моделей полномочий** (Soul `AuthorityRef` без lease, Crystal Guardian/TruthGate + curator env, Titan capability-уровни/ключ): единого механизма авторизации нет.

---

## 6. Минимальная рекомендуемая конфигурация песочницы

**Базовая = конфигурация A (уже есть): Soul `a8c41f83…` + Observation Lab 01 v1.1.0 + FIXTURE/REPLAY**, без Crystal и Titan. Она покрывает цель «восстановить окружение, состояние, журнал, результаты». Затем, по порядку журнала J-002 и **по отдельности**: сначала **B (Crystal)** — его роль (свидетельства, происхождение, стирание, воспроизводимые чеки) ближе всего к границам Soul, CLI stdlib-only, БД переносимы; затем **C (Titan, библиотечный режим `lexical`)**; **D — отложить** до решения об источнике истины. Во всех вариантах: LLM только через лабораторный интерфейс (FIXTURE → REPLAY → LIVE по разрешению); внешние системы вызываются подпроцессом с изолированными путями и `HOME`; результат входит в Soul как claim+evidence.

## 7. Переносимость и восстановление (по существующим средствам)

Что уже есть: ZIP лаба с `SHA256SUMS`, журнал с хэш-цепочкой, `obslab state --verify` (R0/R1), `reset`, наблюдения JSONL, инструкция Cue, журнал Drive (человеческий). Чего нет: скрипта снимка/восстановления и манифеста окружения (малый, не новый движок).

Предлагаемая структура папки `Sandbox/` на Drive (только хранилище; не исполняемая и не синхронизируемая среда):
```
Sandbox/
  MANIFEST.json      # репозитории {url, SHA}; версии Python; хэши архивов; журнал: head hash; команды запуска; автор/время
  code/              # OBSERVATION-LAB-01-*.zip (+SHA256SUMS); ссылки на репозитории по SHA (git clone + checkout) или git bundle
  State/<UTC>/       # снимок: mentaury_state.sqlite3 (sqlite3 backup API), journal.jsonl, evidence_input_ledger.jsonl, [crystal L1+L3 snapshots], [titan *.db] + SHA256SUMS
  Experiments/runs/  # observations.jsonl, views, annotations
  Journal/           # человеческий журнал (Google Doc) + запись «точки продолжения»
  Backups/ Incoming/ Research/
```
Правила: рабочий каталог локальный; на Drive уходят **архивы** после остановки писателей и `PRAGMA wal_checkpoint(TRUNCATE)`; снимок БД — штатным `sqlite3.Connection.backup`; секреты — не в Drive; исторические архивы не перезаписываются. Контейнеры: для Soul+лаба не нужны (stdlib, Python 3.13); существующие Dockerfile Crystal (`python:3.12-slim`, без digest) и Titan (3.11.15 по digest) пригодны только для их собственных сервисов; оба слушают :8000 → конфликт портов при одновременном запуске. Новую инфраструктуру не создавать.

Передача исполнителю: скачать архив → `sha256sum -c` → `git checkout` Soul по SHA → Python 3.13 → `python3.13 -B -m unittest …` + `obslab state --verify` → сверить `journal head hash` с манифестом → прочитать последнюю запись журнала Drive.

## 8. Независимость от языковой модели

| Модель | Статус в экосистеме |
|---|---|
| FIXTURE / REPLAY (без API) | IMPLEMENTED в лабе (протестировано); в Titan/Crystal аналога нет |
| DeepSeek | лаб: LIVE-код есть, не запускался (PARTIALLY_IMPLEMENTED/NOT_VERIFIED); Titan `llm_router`: есть |
| OpenAI GPT | лаб: NOT_IMPLEMENTED (интерфейс небольшой; OpenAI-совместимый клиент покрыл бы и DeepSeek); Titan: есть |
| Claude | лаб: NOT_IMPLEMENTED; Titan: есть; Crystal: опциональный `AnthropicGenerator` |
| Локальные модели | лаб: NOT_IMPLEMENTED; Titan: нет кода (только комментарий) ; Crystal: нет |
Замена модели **не требует изменения ядра и не теряет состояние Soul**: в Soul нет LLM-кода; состояние лежит в SQLite и журнале; модель фиксируется только в записи наблюдения. Исключение: REPLAY привязан к хэшу запроса (включая `model_id`) — воспроизводит записи конкретной модели, а не подменяет её. Использовать **один** LLM-слой (лабораторный), не включать `/chat` Titan и `AnthropicGenerator` Crystal.

## 9. Непрерывность между ИИ (сценарий Claude Code → Cue)

Что работает **уже сейчас** [я, FIXTURE-проверено]: (1) журнал дел с хэш-цепочкой и fsync; (2) состояние Soul в SQLite с R0/R1 при восстановлении; (3) точка продолжения как производное представление и RESUME-A/B; (4) реальное прерывание процесса и восстановление новым процессом (3 точки); (5) ZIP с контрольными суммами и инструкция Cue. Чего не хватает: скрипта снимка/восстановления, манифеста, связи «человеческий журнал Drive ↔ журнал дел лаба» (сейчас вручную), проверки на втором хосте. **Восстановление данных ≠ восстановление понимания:** Cue получает записи, статусы и хэши; он перечитывает их и строит собственный контекст; пакет не переносит ни рассуждений предыдущей модели, ни «понимания», а проверка корректности продолжения — отдельное наблюдение (R-эпизоды, критерии).

## 10. Оценка усилий (оценки аудитора, не измерения)

| Работа | Оценка |
|---|---|
| Скрипт снимка/восстановления + MANIFEST (Soul+лаб), восстановление на втором интерпретаторе | 1–2 дня |
| Конфигурация B: подпроцессный адаптер Crystal (ingest/ask/receipt), маппинг в Soul claim/evidence, снимок L1+L3, тесты | 2–4 дня |
| Конфигурация C: адаптер Titan (библиотечный `lexical`, изоляция путей, маппинг), тесты | 2–4 дня |
| Конфигурация D: адаптер между хранилищами + решение об источнике истины | 3–5 дней и обязательное решение владельца; не рекомендуется сейчас |
| OpenAI-совместимый LLM-клиент в лабе (OpenAI/DeepSeek/локальные серверы) | 0.5–1 день |

## 11. Что не проверено

Ничего не запускалось: поведение при реальном старте, время импорта, загрузки моделей, прохождение тестов/CI конкретных коммитов, работа Ladybug/Neo4j/sbert/Anthropic путей, Windows/macOS, совместимость Crystal/Titan с Python 3.13, содержимое `uv.lock` (тянет ли torch), схемы REST-эндпоинтов Titan, запись при запросе `/query` (описана как read-only в коде/доках, мной не доказана). Утверждения «[агент]» без пометки «перепроверено» опираются на отчёты подагентов, читавших исходники.

## 12. Один ближайший практический шаг

**Пробное восстановление (restore drill) существующего пакета на втором хосте, без нового кода:** разместить `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` в `Sandbox/`, на другом компьютере/каталоге выполнить `sha256sum -c SHA256SUMS`, checkout Soul `a8c41f83…`, `MENTAURY_APP_CHECKOUT=… python3.13 -B -m unittest tests.test_episode_smoke tests.test_smoke`, затем `obslab episode compare R01 --crash-at after_action_started`. Это закрывает «следующий шаг» журнала J-002, даёт первое фактическое подтверждение переносимости и фиксирует матрицу окружений до любого нового кода.
