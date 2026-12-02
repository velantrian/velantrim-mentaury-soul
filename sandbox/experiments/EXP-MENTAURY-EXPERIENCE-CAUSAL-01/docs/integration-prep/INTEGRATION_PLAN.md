# CAUSAL-01 × EXPERIENCE-ADAPTER-03 — INTEGRATION PLAN

**MODE:** READ-ONLY plan · **NO IMPLEMENTATION** · **NO LIVE** · **NO MERGE** · **NO CORE**  
**AUTHORIZATION:** CLOSED · **LIVE_STATUS:** NOT_RUN · **CAUSAL_EFFECT:** NOT_TESTED

## Pins

| Pin | Value |
|-----|-------|
| CAUSAL-01 Stage B.1 package seal | `c3080dc72495230c81b32cc446253b6b7877f412` |
| Branch tip (docs may advance) | `cursor/experience-interface-04-2584` |
| EXPERIENCE-ADAPTER-03 Draft PR | [#234](https://github.com/velantrian/velantrim-mentaury-soul/pull/234) @ `d9e52a55bd81d22fa3e4f57040d792dfa1c597d8` |
| Adapter evidence code HEAD | `6723a3a175e0cce4160a87063ae45031f84e9ed0` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Adapter package | `sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION/` |

Offline PASS ≠ causal proof. Не дублировать исправления Claude Code: подключать готовый маршрут EA3, не переписывать его в CAUSAL.

---

## 0. Цель плана

Минимально подключить **версионированный** маршрут EA3 (`ea3_core` / `ea3_bridge` / `ea3_delivery`) к исполнительному маршруту CAUSAL-01 Stage B.1 **без**:
- изменения ядра Soul / app baseline;
- правки sealed LP05 / `experience_adapter_02` / `durable_cycle` (хеши зафиксированы);
- расширения матрицы CF / условий;
- LIVE / real API.

Реализация — только после отдельной авторизации Owner.

---

## 1. Точки подключения (без ядра)

Текущий CAUSAL `stage_b_runner.py` импортирует из EI-03 `durable_cycle`:

| # | Текущий вызов | EA3 аналог | Слой | Зачем |
|---|---------------|------------|------|-------|
| C1 | `persist_proposal(...)` | `ea3_core.persist_proposal_03(..., at=...)` | ADAPTER | admission + lab journal INTENT→Soul→COMMIT + provenance |
| C2 | `persist_revision(...)` | `ea3_core.persist_revision_03(...)` | ADAPTER | revision versions; refine → `REVISE_BELIEF`; applicability/exceptions → lab journal only |
| C3 | `snapshot_cell(state, snap)` | `ea3_delivery.write_snapshot(state, snap, cell, config)` | ADAPTER | manifest + ownership + hashes |
| C4 | `restore_cell(state2, snap)` | `ea3_delivery.restore_verified(state2, snap, cell, config)` | ADAPTER | verify before swap; fail → no delivery |
| C5 | `memory_block(cfg, state)` | `ea3_delivery.memory_context(...)` + `block_text(...)` | ADAPTER | lesson/status/applicability/version render |
| C6 | `build_probe_messages` (CAUSAL) | сохранить CAUSAL сборщик **или** опционально `ea3_delivery.assemble_request` | INTEGRATION | MAIN no-hint; budget/receipts если Owner GO на EA3 assemble |
| C7 | `InjectedTransport` / `NetworkLiveTransport` | без замены (EI-04) | CURSOR_ROUTE | единый защищённый транспорт |
| C8 | `durable_seq(family, polarity, slot)` | передать в `cell` identity EA3 | CURSOR_ROUTE | polarity уже в B.1; EA3 требует полный identity key |
| C9 | `experience_provenance.gate_live_*` | сохранить CAUSAL gate + не ослаблять EA3 provenance | METHODOLOGY | offline fixtures ≠ LIVE |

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
| **Done when** | Все C1–C5 в mock runner идут через EA3; legacy import отсутствует в active path; smoke 1 family A+C acquire→restore→probe зелёный offline |

### IP-02 — Cell identity contract (run, family, polarity, condition, acquisition, revision)

| | |
|--|--|
| **Need** | EA3 ownership rejects foreign snap; B.1 already has `durable_seq`; must align keys with EA3 `cell` |
| **Priority** | **P0** |
| **Owner** | INTEGRATION |
| **Done when** | Written schema of identity keys documented + unit assert: H1 snap restore into H2 identity → `WRONG_CELL`; foreign/corrupt → no delivery |

### IP-03 — Honest revision content metric (lesson/applicability text, not whole-memory hash)

| | |
|--|--|
| **Need** | B.1 `content_changed` on C fires on `evidence_against` counter while applicability text absent (confirmed in Adapter addendum + local evidence: 1550→1550 chars) |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE (metric) · ADAPTER (delivery of revision text) |
| **Done when** | `CONTENT_CHANGED` iff delivered payload contains revised lesson **or** new applicability/exception text; else `NO_CHANGE` or `BLOCKED_BY_ADAPTER`; A/C comparable |

### IP-04 — Pass original lesson + contradicting evidence into revision turn

| | |
|--|--|
| **Need** | Methodology: revision must see prior lesson + contradicting observations, not empty context |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY + CURSOR_ROUTE |
| **Done when** | Revision-phase messages audit shows: system + contradicting evidence user text + **allowed** prior experience object (or explicit lab reference); no S1 transcript dump; sealed oracle absent |

### IP-05 — SWAP of acquired experience objects (not path collision)

| | |
|--|--|
| **Need** | SWAP must substitute full acquired object from other polarity cell; EA3 `restore_verified` must **not** restore foreign snap into wrong cell |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE (SWAP construction) · ADAPTER (reject wrong-cell restore) |
| **Done when** | SWAP builds payload from **verified read** of other cell’s delivered block / proposal core; attempt to restore other snap into this cell identity fails closed; polarity direction audit passes |

### IP-06 — FIXED_REP single proposal preserved under EA3

| | |
|--|--|
| **Need** | B.1 already shares origin_id/hash; EA3 must not fork provenance into 5 evidence groups for one model output |
| **Priority** | **P1** |
| **Owner** | ADAPTER (P0-04 already) · CURSOR_ROUTE (keep single transport call) |
| **Done when** | FIXED_REP still one transport response; A/C same `proposal_hash`/`origin_id`; EA3 provenance = MODEL_INTERPRETATION/DERIVED, not 5× PRIMARY |

### IP-07 — Child-process restore without parent compensation

| | |
|--|--|
| **Need** | Open Q: independent restore must not rely on parent re-injecting memory |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE (process boundary) · ADAPTER (`restore_verified`) |
| **Done when** | Separate-process restore using only verified snap + EA3 render; parent does not rewrite memory_block after child; B1-14-style check green |

### IP-08 — Shared protected transport path

| | |
|--|--|
| **Need** | Mock/LIVE differ only by EI-04 transport; no alternate HTTP client |
| **Priority** | **P0** |
| **Owner** | CURSOR_ROUTE |
| **Done when** | Runner still takes `transport=`; LIVE path = `NetworkLiveTransport` + Owner GO; no new network stack in CAUSAL/EA3 |

### IP-09 — MAIN no explicit “apply experience” hint

| | |
|--|--|
| **Need** | Owner/protocol: MAIN arm must not order model to apply stored experience |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · CURSOR_ROUTE |
| **Done when** | Payload audit: MAIN conditions have zero FORBIDDEN_HINT; EA3 memory preamble is “data not instructions”; HINT arms only for A_HINT/C_HINT |

### IP-10 — Separate lesson / status / applicability / persist / delivery

| | |
|--|--|
| **Need** | Confound A/C if status only on C; applicability lab-only must be labelled |
| **Priority** | **P0** |
| **Owner** | METHODOLOGY · ADAPTER render · CURSOR_ROUTE scoring |
| **Done when** | Evidence schema records five fields separately; scoring rubrics forbid treating persist flags as delivery; lab-journal applicability tagged as non-Soul |

### IP-11 — Exceptions & structural applicability in lab journal (not Soul core)

| | |
|--|--|
| **Need** | Core has no mutable ClaimScope; Owner STOP on Soul-governed applicability |
| **Priority** | **P1** (policy already decided in EA3: lab journal) |
| **Owner** | ADAPTER (already) · METHODOLOGY (CAUSAL interpretation) · Owner (future core contract) |
| **Done when** | CAUSAL protocol explicitly treats applicability/exceptions as lab-journal until Owner authorizes core scope revision; no silent promotion to Soul truth |

### IP-12 — Payload direction audit (polarity ↔ lesson)

| | |
|--|--|
| **Need** | Adapter H2: Stage B audit missed H1 cells carrying H2 lessons |
| **Priority** | **P1** |
| **Owner** | CURSOR_ROUTE |
| **Done when** | `audit_probe_payload` (or successor) fails if non-SWAP cell’s delivered lesson polarity mismatches history_polarity |

### IP-13 — Re-freeze prints / Owner GO after integration

| | |
|--|--|
| **Need** | EA3 changes memory text (status/UNKNOWN banners) → Stage B.1 prints stale |
| **Priority** | **P1** |
| **Owner** | CURSOR_ROUTE · Owner |
| **Done when** | New offline readiness seal + budget recalc + explicit Owner GO template refresh; old Stage B/B.1 causal claims remain NOT_TESTED |

### IP-14 — Independent acceptance of Draft PR #234 before wire

| | |
|--|--|
| **Need** | Do not integrate unverified patch |
| **Priority** | **P0** |
| **Owner** | Owner / independent reviewer |
| **Done when** | Written acceptance of EA3 offline suite (42/42 + mutation) on pinned SHA; Draft PR still not merged to main without separate decision |

---

## 3. Open questions (must answer before / during wire)

1. **B1-06 foreign/corrupt:** достаточно ли EA3 `WRONG_CELL` / hash fail, или CAUSAL нужен дополнительный operator-level fail recording?
2. **Semantic revision change:** metric = exact applicability substring / structured lab fields / LLM judge? (recommend: structured lab fields + substring; no LLM judge offline)
3. **Revision context package:** include full prior lesson object always, or summary + grounds only?
4. **SWAP:** build from proposal_core hash vs from EA3 delivered block of other cell?
5. **FIXED_REP under EA3:** persist twice (A and C) from one text — confirm EA3 journal does not assign conflicting origin groups
6. **Child restore:** must child import EA3 only, with `MENTAURY_APP_CHECKOUT` — any extra env?
7. **Transport:** keep CAUSAL `build_probe_messages` vs switch to `assemble_request` (budget/receipts) for probes?
8. **E01 auto-drop on confirmed exception:** enable ContextFacts in CAUSAL? Default **OFF** (would change experiment meaning)
9. **Soul-governed applicability:** Owner decision timeline — block LIVE until decided?
10. **Draft PR merge policy:** integrate from PR head SHA without merging to `main`?

---

## 4. Phased rollout (authorization gates)

| Phase | Content | Auth needed |
|-------|---------|-------------|
| 0 | This plan (docs only) | none (done) |
| 1 | IP-14 acceptance of EA3 SHA | Owner / independent |
| 2 | Offline wire IP-01…IP-08,IP-10,IP-12 on mock | Owner GO for **implementation** (still no LIVE) |
| 3 | Re-run B1 regressions + EA3 compat + new seal | Owner review |
| 4 | LIVE | **new** Owner GO + AUTH OPEN |

---

## 5. Non-goals

NO matrix expansion · NO core ClaimScope implementation in this plan · NO rewrite of Claude EA3 · NO LIVE · NO merge of PR #234 by this plan · NO synthetic lesson substitution · NO consciousness/superiority claims
