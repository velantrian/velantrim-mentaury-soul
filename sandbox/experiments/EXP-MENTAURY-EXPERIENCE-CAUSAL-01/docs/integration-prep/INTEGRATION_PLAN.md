# CAUSAL-01 × EXPERIENCE-ADAPTER-03 — INTEGRATION PLAN

**MODE:** READ-ONLY plan · **NO IMPLEMENTATION** · **NO LIVE** · **NO MERGE** · **NO CORE**  
**AUTHORIZATION:** CLOSED · **LIVE_STATUS:** NOT_RUN · **CAUSAL_EFFECT:** NOT_TESTED

**REVIEW VERDICT:** `ACCEPTED_WITH_CORRECTIONS` (Owner) · prior plan tip `c6be153…` · B.1 seal historical `c3080dc7…`

## Pins

| Pin | Value |
|-----|-------|
| CAUSAL-01 Stage B.1 package seal | `c3080dc72495230c81b32cc446253b6b7877f412` |
| Branch tip (docs may advance) | `cursor/experience-interface-04-2584` |
| EXPERIENCE-ADAPTER-03 Draft PR | [#234](https://github.com/velantrian/velantrim-mentaury-soul/pull/234) @ **`e48161109d976e8c7a183575f4ae63ce458e1a7e`** |
| Prior EA3 pin (superseded) | `d9e52a55bd81d22fa3e4f57040d792dfa1c597d8` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Adapter package | `sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION/` |

### EA3 claimed offline status (заявлено автором пакета; независимая приёмка Codex — PENDING)

| Claim | Value |
|-------|-------|
| `IMPLEMENTATION_STATUS` | **IMPLEMENTED_OFFLINE** (P0-01 Soul-applicability STOPPED) |
| Regression HEAD | **47/47** NOT_REPRODUCED (×2 routes) |
| Mutation sensitivity | **17/18** (M04a expected miss) |
| `NEUTRAL_PROFILE` | **IMPLEMENTED_OFFLINE** (`DeliveryPolicy(render_profile="neutral")`) |
| Independent acceptance | **PENDING** (Codex on this HEAD) |
| LIVE / merge | CLOSED / NOT by this plan |

Offline PASS ≠ causal proof. Не дублировать исправления Claude Code: подключать готовый маршрут EA3, не переписывать его в CAUSAL.

**Wire gate:** дождаться независимой приёмки Codex на `e481611…` → затем единый ограниченный implementation package + отдельный Owner GO на офлайн-интеграцию. **Не начинать wire сейчас.**

---

## 0. Цель плана

Минимально подключить **версионированный** маршрут EA3 (`ea3_core` / `ea3_bridge` / `ea3_delivery`) к исполнительному маршруту CAUSAL-01 Stage B.1 **без**:
- изменения ядра Soul / app baseline;
- правки sealed LP05 / `experience_adapter_02` / `durable_cycle` (хеши зафиксированы);
- расширения матрицы CF / условий;
- LIVE / real API;
- расширения ядра ради структурной применимости (**Owner #10**).

---

## 0.1 Owner corrections (обязательные уточнения)

| # | Уточнение | Где закреплено |
|---|-----------|----------------|
| 1 | **Neutral profile** для основных условий без подсказки (N/A/C/FIXED_REP/SWAP/IRRELEVANT/ORACLE/PARAPHRASE) | C5 · IP-09 · IP-15 |
| 2 | **B1-06:** отказ восстановления **плюс** обязательная запись ошибки оператора | IP-02 · IP-16 |
| 3 | **Исключить parent restore fallback** (родитель не дописывает память после child) | IP-07 |
| 4 | Revision request = **исходный опыт + конкретные новые свидетельства** | IP-04 |
| 5 | **SWAP и FIXED_REP** привязать к фактическому происхождению приобретённого опыта | IP-05 · IP-06 |
| 6 | Разделить изменение **содержания / статуса / применимости / доставки** | IP-10 · IP-03 |
| 7 | Фиксировать **назначенную историю · доставленную историю · решение модели** | IP-17 |
| 8 | **Не классифицировать ORACLE** как свидетельство пользователя | IP-18 · C9 |
| 9 | **Сохранить CAUSAL `build_probe_messages`**, если выполнен полный payload contract | C6 · IP-19 |
| 10 | **Не расширять ядро** ради структурной применимости (lab journal only) | IP-11 |

---

## 1. Точки подключения (без ядра)

Текущий CAUSAL `stage_b_runner.py` импортирует из EI-03 `durable_cycle`:

| # | Текущий вызов | EA3 аналог | Слой | Зачем |
|---|---------------|------------|------|-------|
| C1 | `persist_proposal(...)` | `ea3_core.persist_proposal_03(..., at=…)` | ADAPTER | admission + lab journal INTENT→Soul→COMMIT + provenance |
| C2 | `persist_revision(...)` | `ea3_core.persist_revision_03(...)` | ADAPTER | revision versions; refine → `REVISE_BELIEF`; applicability/exceptions → lab journal only |
| C3 | `snapshot_cell(state, snap)` | `ea3_delivery.write_snapshot(state, snap, cell, config)` | ADAPTER | manifest + ownership + hashes |
| C4 | `restore_cell(state2, snap)` | `ea3_delivery.restore_verified(state2, snap, cell, config)` | ADAPTER | verify; fail → no delivery **+ CAUSAL error record (Owner #2)** |
| C5 | `memory_block(cfg, state)` | `memory_context(..., profile="neutral")` + `block_text(..., "neutral")` для MAIN no-hint | ADAPTER | Owner #1; HINT arms may use annotated by protocol |
| C6 | `build_probe_messages` (CAUSAL) | **оставить CAUSAL сборщик** (Owner #9); полный payload contract | INTEGRATION | Не переключать на `assemble_request` по умолчанию |
| C7 | `InjectedTransport` / `NetworkLiveTransport` | без замены (EI-04) | CURSOR_ROUTE | единый защищённый транспорт |
| C8 | `durable_seq(family, polarity, slot)` | передать в `cell` identity EA3 | CURSOR_ROUTE | polarity уже в B.1 |
| C9 | `experience_provenance.gate_live_*` | сохранить gate; ORACLE ≠ user testimony (Owner #8) | METHODOLOGY | offline fixtures ≠ LIVE |

**Не трогать:** `src/` app, `experience_adapter_02.py`, EI-03 `durable_cycle.py` (legacy pin), матрицу `EXPERIMENTAL_MATRIX.json`, sealed expected labels.

**Паттерн интеграции (план):** тонкий adapter shim в CAUSAL `scripts/` (например `ea3_bind.py`) *или* feature-flag импорт в `stage_b_runner` — выбирать на этапе реализации; ядро не менять.

---

## 2. Изменения (need · priority · owner · done criterion)

### IP-01 — Binding shim CAUSAL → EA3 (persist/snapshot/restore/memory)

| | |
|--|--|
| **Need** | Stage B.1 всё ещё вызывает legacy `durable_cycle`; revision delivery C и snapshot verify живут в EA3 |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE (wiring) · ADAPTER (API stable) |
| **Done when** | Все C1–C5 в mock runner идут через EA3 pin `e481611…`; legacy import отсутствует в active path; smoke 1 family A+C acquire→restore→probe зелёный offline |

### IP-02 — Cell identity + B1-06 fail recording

| | |
|--|--|
| **Need** | EA3 ownership rejects foreign/corrupt; CAUSAL must **record** the reject (Owner #2) |
| **Priority** | **P0** |
| **Owner** | INTEGRATION · CURSOR_ROUTE |
| **Done when** | Identity schema documented; H1→H2 / foreign / corrupt → no delivery **and** durable operator error row (code + cell + snap id); silent fail = NOT DONE |

### IP-03 — Honest content/status/applicability/delivery metrics (Owner #6)

| | |
|--|--|
| **Need** | B.1 `content_changed` на C ложно срабатывает на counter; нельзя смешивать поля |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE (metric) · ADAPTER (delivery) |
| **Done when** | Отдельные флаги: `lesson_content_changed` · `status_changed` · `applicability_changed` · `delivered`; CONTENT_CHANGED по lesson/applicability **тексту**, не по whole-memory hash / counters |

### IP-04 — Revision request: исходный опыт + конкретные новые свидетельства (Owner #4)

| | |
|--|--|
| **Need** | Revision must see prior experience object + concrete contradicting observations |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · CURSOR_ROUTE |
| **Done when** | Audit revision-phase: prior experience present + named new evidence items; no empty context; no S1 dump; sealed oracle absent from revision package |

### IP-05 — SWAP ↔ фактическое происхождение (Owner #5)

| | |
|--|--|
| **Need** | SWAP = полная подмена объекта с provenance другой polarity cell; не path collision и не foreign restore |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE · ADAPTER |
| **Done when** | SWAP payload построен из verified read приобретённого объекта другой ячейки (proposal_core / delivered block + origin ids); restore чужого snap в эту identity → reject+record; provenance chain сохраняет источник acquisition |

### IP-06 — FIXED_REP ↔ фактическое происхождение одного proposal (Owner #5)

| | |
|--|--|
| **Need** | A_FIXED_REP/C_FIXED_REP разделяют один acquisition origin |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE · ADAPTER |
| **Done when** | Один transport response; одинаковые `proposal_hash`/`origin_id`; EA3 provenance MODEL_INTERPRETATION/DERIVED, не 5× PRIMARY; evidence schema links both arms to same acquisition id |

### IP-07 — Child restore без parent fallback (Owner #3)

| | |
|--|--|
| **Need** | Независимое восстановление; запрет parent re-inject |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE · ADAPTER |
| **Done when** | Separate-process: только verified snap + EA3 neutral/annotated render; parent **не** имеет restore-fallback пути и не патчит memory после child; regression запрещает fallback helper |

### IP-08 — Shared protected transport path

| | |
|--|--|
| **Need** | Mock/LIVE отличаются только EI-04 transport |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE |
| **Done when** | Runner `transport=`; LIVE = `NetworkLiveTransport` + Owner GO; нет alternate HTTP client |

### IP-09 / IP-15 — MAIN no-hint + **neutral profile** (Owner #1)

| | |
|--|--|
| **Need** | Основные условия без подсказки не должны получать applicability verdicts / apply-instruction |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · CURSOR_ROUTE · ADAPTER |
| **Done when** | MAIN no-hint arms call `profile="neutral"`; zero FORBIDDEN_HINT; zero verdict leak (`BLOCKED_NEUTRAL_VERDICT_LEAK`); HINT arms only A_HINT/C_HINT (annotated allowed by protocol) |

### IP-10 — Separate lesson / status / applicability / persist / delivery

| | |
|--|--|
| **Need** | Owner #6 + scoring hygiene |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · ADAPTER · CURSOR_ROUTE |
| **Done when** | Evidence schema хранит поля раздельно; persist ≠ delivery; lab applicability tagged non-Soul |

### IP-11 — Lab journal only; no core expansion (Owner #10)

| | |
|--|--|
| **Need** | Структурная применимость не даёт права менять Soul ClaimScope |
| **Priority** | **P0** |
| **Owner** | ADAPTER · METHODOLOGY · OWNER |
| **Done when** | Protocol: applicability/exceptions = lab journal; **no** core/ClaimScope work in wire package; no silent promotion to Soul truth |

### IP-12 — Payload direction audit (polarity ↔ lesson)

| | |
|--|--|
| **Need** | H2: H1 cells must not carry H2 lessons (except SWAP) |
| **Priority** | **P1** |
| **Owner** | CURSOR_ROUTE |
| **Done when** | Non-SWAP mismatch → fail; SWAP mismatch allowed |

### IP-13 — Re-freeze prints / Owner GO after integration

| | |
|--|--|
| **Need** | Neutral/annotated text ≠ B.1 prints |
| **Priority** | **P1** |
| **Owner** | CURSOR_ROUTE · OWNER |
| **Done when** | New offline seal + budget recalc + GO template refresh; old B/B.1 NOT_TESTED |

### IP-14 — Independent Codex acceptance on EA3 HEAD before wire

| | |
|--|--|
| **Need** | Не интегрировать до независимой приёмки нового pin |
| **Priority** | **P0** |
| **Owner** | Codex (independent) · OWNER |
| **Done when** | Written accept of **47/47 · 17/18 · NEUTRAL_PROFILE IMPLEMENTED_OFFLINE** on `e481611…`; Draft PR not merged by this plan |

### IP-16 — Operator error record on restore reject (Owner #2 detail)

| | |
|--|--|
| **Need** | Отказ без следа недопустим |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE |
| **Done when** | Каждый `WRONG_CELL` / hash / schema fail пишет structured error в cell run log + aggregate fail table |

### IP-17 — Assigned history · delivered history · model decision (Owner #7)

| | |
|--|--|
| **Need** | Развести назначение протокола, факт доставки и ответ модели |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE · METHODOLOGY |
| **Done when** | Evidence schema: `assigned_history_polarity` · `delivered_history_polarity` (from payload audit) · `model_decision` (scored response); mismatches logged; scoring uses all three |

### IP-18 — ORACLE ≠ user testimony (Owner #8)

| | |
|--|--|
| **Need** | Oracle control не маскируется под свидетельство пользователя |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · CURSOR_ROUTE · ADAPTER bind |
| **Done when** | ORACLE provenance label ≠ `CURRENT_USER_TESTIMONY` / user evidence class in CAUSAL evidence + payload audit; scoring treats as oracle control only |

### IP-19 — Keep CAUSAL builder under full payload contract (Owner #9)

| | |
|--|--|
| **Need** | Не менять сборщик без нужды; contract обязателен |
| **Priority** | **P0** |
| **Owner** | INTEGRATION · CURSOR_ROUTE |
| **Done when** | Active path uses `build_probe_messages`; contract checklist: neutral memory block (MAIN) · no apply-hint · assigned/delivered fields · transport receipts if required · budget size recorded; `assemble_request` only if Owner separately authorizes |

---

## 3. Open questions (остаток после Owner corrections)

Решено Owner: #1 neutral · #2 reject+record · #3 no parent fallback · #4 revision package shape (full prior + concrete new evidence) · #5 provenance bind · #6 field split · #7 three-way history/decision · #8 ORACLE class · #9 keep builder · #10 no core.

Остаётся до/во время wire:

1. **Semantic revision metric detail:** structured lab fields + substring (default) — подтвердить в Codex accept notes?
2. **SWAP construction source preference:** proposal_core hash vs EA3 delivered block — оба допустимы при provenance bind; выбрать один в implementation package.
3. **Child restore env:** только EA3 + `MENTAURY_APP_CHECKOUT` — лишние env?
4. **E01 ContextFacts:** default **OFF** (подтверждено планом; reconfirm at GO).
5. **Soul-governed applicability timeline:** блокирует ли LIVE после offline wire? (lab-only until Owner).
6. **Draft PR merge policy:** integrate from pin SHA without merging to `main`? (рекомендация: pin-from-SHA).

---

## 4. Phased rollout (authorization gates)

| Phase | Content | Auth needed |
|-------|---------|-------------|
| 0a | Plan v1 docs | done (`c6be153…`) |
| 0b | Plan review corrections (this doc) | Owner verdict (done) |
| 1 | **Codex independent acceptance** of EA3 `e481611…` | Codex · OWNER |
| 2 | Bounded offline implementation package (IP-01…19) | **separate** Owner GO · still NO LIVE |
| 3 | Re-run B1 regressions + EA3 suite + new seal | Owner review |
| 4 | LIVE | **new** Owner GO + AUTH OPEN |

---

## 5. Non-goals

NO matrix expansion · NO core ClaimScope · NO rewrite of Claude EA3 · NO LIVE · NO merge of PR #234 by this plan · NO synthetic lesson substitution · NO parent restore fallback · NO consciousness/superiority claims · NO wire before Codex accept on `e481611…`
