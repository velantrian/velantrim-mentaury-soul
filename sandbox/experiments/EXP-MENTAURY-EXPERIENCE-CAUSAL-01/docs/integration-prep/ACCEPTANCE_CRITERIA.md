# ACCEPTANCE CRITERIA — CAUSAL-01 × EA3 Integration Prep → Wire Gate

**MODE:** READ-ONLY plan · AUTH CLOSED · NO IMPLEMENTATION in this milestone  
Pins: B.1 seal `c3080dc7…` · Draft PR #234 @ `d9e52a55…` · app `a8c41f83…`

Этот документ задаёт **объективные** критерии: (A) принятия самого integration-prep пакета; (B) будущего offline wire; (C) запреты / non-acceptance.  
Offline PASS ≠ causal proof. LIVE требует отдельный Owner GO.

---

## A. Acceptance of this prep package (docs-only milestone)

| ID | Criterion | Owner | Done when |
|----|-----------|-------|-----------|
| AP-01 | Four docs present under `docs/integration-prep/` | CURSOR_ROUTE | `INTEGRATION_PLAN.md` · `RESPONSIBILITY_MATRIX.md` · `CONTROL_CONDITION_IMPACT.md` · `ACCEPTANCE_CRITERIA.md` on branch |
| AP-02 | Each planned change has need · P0–P2 · owner · done criterion | CURSOR_ROUTE | IP-* / R-* / CI-* / AC-* tables complete |
| AP-03 | Connection points C1–C9 mapped without core change | CURSOR_ROUTE | Table in INTEGRATION_PLAN §1 |
| AP-04 | Open questions listed (incl. B1-06, semantic change, lesson+evidence, SWAP, FIXED_REP, child restore, transport) | CURSOR_ROUTE | INTEGRATION_PLAN §3 ≥10 Qs |
| AP-05 | MAIN no-hint + five-field separation + lab≠Soul stated | METHODOLOGY | CONTROL_CONDITION_IMPACT §§0–1,3 |
| AP-06 | No duplicate of Claude EA3 fixes proposed as Cursor rewrite | INTEGRATION | RESPONSIBILITY_MATRIX §4 |
| AP-07 | Published: GitHub package docs · Notion journal · Context stamp | CURSOR_ROUTE | Links in STOP report |
| AP-08 | STOP flags | — | NO IMPLEMENTATION · NO LIVE · NO MERGE · NO CORE · NO NEW ARCHITECTURE · NO MATRIX EXPANSION · AUTH CLOSED · CAUSAL_EFFECT=NOT_TESTED |

**Prep milestone is accepted when AP-01…AP-08 hold.** Implementation still **unauthorized**.

---

## B. Gate before offline wire (future auth)

### B0 — Independent EA3 acceptance

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-01 | Do not wire unverified patch | **P0** | OWNER / independent | Written accept of EA3 offline suite **42/42 + mutation** on SHA `d9e52a55…` (or successor pin); Draft #234 may stay unmerged |
| AC-02 | App baseline unchanged | **P0** | OWNER | `a8c41f83…` still pinned; no ClaimScope core work in wire milestone |

### B1 — Binding & identity

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-03 | Active path uses EA3 for C1–C5 | **P0** | CURSOR_ROUTE | No legacy `durable_cycle` persist/snapshot/restore/memory in active runner path; smoke A+C acquire→restore→probe offline green |
| AC-04 | Cell identity includes polarity (+ agreed keys) | **P0** | INTEGRATION | Schema documented; H1 snap → H2 identity = `WRONG_CELL` / reject; foreign/corrupt = no delivery (answers open Q B1-06) |
| AC-05 | Do not reimplement Claude WA/verify/provenance/render | **P0** | CURSOR_ROUTE | Diff shows thin bind only; `ea3_*` remains package of record |

### B2 — Delivery honesty & methodology

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-06 | `content_changed` = revision-field delivery | **P0** | CURSOR_ROUTE | C without new lesson/applicability text ≠ CONTENT_CHANGED; counter-only delta ignored |
| AC-07 | Revision context includes prior lesson + contradicting evidence | **P0** | METHODOLOGY · CURSOR_ROUTE | Revision-phase audit shows both; no sealed oracle; no S1 dump |
| AC-08 | Five fields recorded separately | **P0** | CURSOR_ROUTE · METHODOLOGY | Evidence schema: lesson · status · applicability · persist · delivery |
| AC-09 | MAIN no-hint | **P0** | METHODOLOGY · CURSOR_ROUTE | MAIN conditions 0 FORBIDDEN_HINT; EA3 preamble = data framing |
| AC-10 | Lab applicability ≠ Soul truth | **P1** | METHODOLOGY · OWNER | Protocol + scoring forbid Soul-confirmed claims from lab journal alone |
| AC-11 | E01 ContextFacts auto-drop | **P0** | METHODOLOGY · OWNER | Default **OFF**; ON only with separate auth |

### B3 — Condition-specific plumbing

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-12 | SWAP = verified other-cell object, not foreign restore | **P0** | CURSOR_ROUTE · ADAPTER | Construction from other delivered block/proposal; restore foreign snap into this cell fails closed |
| AC-13 | FIXED_REP single proposal under EA3 | **P1** | CURSOR_ROUTE · ADAPTER | One transport response; shared origin/hash A↔C; no 5× PRIMARY |
| AC-14 | Child-process restore without parent rewrite | **P0** | CURSOR_ROUTE · ADAPTER | Separate process: verified snap + EA3 render only; parent does not patch memory after child |
| AC-15 | Shared EI-04 transport | **P0** | CURSOR_ROUTE | Still `transport=`; no alternate HTTP client |
| AC-16 | Payload polarity direction audit | **P1** | CURSOR_ROUTE | Non-SWAP mismatch → fail; SWAP mismatch allowed |
| AC-17 | Status symmetry A/C | **P1** | ADAPTER · METHODOLOGY | Both arms show status/UNKNOWN labels or asymmetry explicitly labelled non-causal |

### B4 — Regressions & seals after wire

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-18 | B1 + B0 regressions still green | **P0** | CURSOR_ROUTE | Documented pass counts on post-wire tip |
| AC-19 | EA3 regression / compat re-check | **P0** | ADAPTER · CURSOR_ROUTE | EA3 suite green on same pin; causal_compat addendum updated |
| AC-20 | New offline readiness seal | **P1** | CURSOR_ROUTE · OWNER | New seal SHA; Stage B/B.1 archives preserved historical; budget recalc |
| AC-21 | CAUSAL_EFFECT remains NOT_TESTED | **P0** | ALL | No document claims causal proof from offline wire |

---

## C. LIVE gate (explicitly **out of** this prep)

| ID | Criterion | Status now |
|----|-----------|------------|
| LV-01 | AUTH OPEN + Owner GO for LIVE | **CLOSED** |
| LV-02 | Real API budget approved | NOT proposed by this prep as executable |
| LV-03 | NetworkLiveTransport only difference from mock | Planned; not authorized |
| LV-04 | Causal scoring under frozen rubric | NOT_TESTED |

Any LIVE before AC-01…AC-21 + LV-01 → **non-acceptance**.

---

## D. Non-acceptance / stop conditions

Integration / wire / LIVE **must stop** if any of:

1. Proposed Cursor rewrite of `ea3_*` instead of bind  
2. App / Soul ClaimScope change without Owner STRUCTURAL auth  
3. Matrix expansion / new CF / new conditions  
4. ContextFacts E01 enabled silently  
5. MAIN hint language introduced  
6. Synthetic lesson substitution to “green” delivery metrics  
7. Treating offline PASS as causal proof  
8. Merge of PR #234 without separate Owner decision  
9. Overwriting Stage A.1 / B / B.1 sealed archives  

---

## E. Mapping open questions → acceptance blockers

| Open Q (INTEGRATION_PLAN §3) | Blocks |
|------------------------------|--------|
| B1-06 foreign/corrupt recording | AC-04 |
| Semantic revision metric definition | AC-06 |
| Revision context package shape | AC-07 |
| SWAP source (proposal vs delivered block) | AC-12 |
| FIXED_REP provenance under EA3 journal | AC-13 |
| Child restore env extras | AC-14 |
| assemble_request vs build_probe_messages | AC-15 (transport) + optional budget |
| E01 ContextFacts | AC-11 |
| Soul-governed applicability timeline | AC-10 · may block LIVE (LV-01) |
| Draft PR merge vs pin-from-SHA | AC-01 |

---

## F. Prep STOP checklist (this run)

- [x] Docs-only under CAUSAL-01 `docs/integration-prep/`  
- [x] No runner / app / matrix code edits for implementation  
- [x] No LIVE / API  
- [x] No PR merge  
- [x] Publish GitHub + Notion + Context  
- [x] Full emoji report for ChatGPT + Codex согласование  

**AUTHORIZATION=CLOSED · LIVE=NOT_RUN · CAUSAL_EFFECT=NOT_TESTED · IMPLEMENTATION=NOT_STARTED**
