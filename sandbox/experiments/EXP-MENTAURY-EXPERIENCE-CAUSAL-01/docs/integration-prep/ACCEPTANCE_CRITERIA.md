# ACCEPTANCE CRITERIA — CAUSAL-01 × EA3 Integration

**MODE:** READ-ONLY · AUTH CLOSED · NO IMPLEMENTATION in this milestone  
**REVIEW VERDICT:** `ACCEPTED_WITH_CORRECTIONS`

Pins: B.1 seal `c3080dc7…` · Draft PR #234 @ **`e48161109d976e8c7a183575f4ae63ce458e1a7e`** · app `a8c41f83…`  
Prior plan tip: `c6be153…` · Prior EA3 pin (superseded): `d9e52a55…`

EA3 **claimed** (author pack; not yet Codex-accepted): **47/47** regression · **17/18** mutation · **NEUTRAL_PROFILE IMPLEMENTED_OFFLINE**

Offline PASS ≠ causal proof. LIVE requires separate Owner GO. **Wire blocked until Codex independent acceptance on `e481611…`.**

---

## A. Acceptance of plan review corrections (this milestone)

| ID | Criterion | Owner | Done when |
|----|-----------|-------|-----------|
| AP-R1 | Verdict + new EA3 pin recorded in all four docs + README | CURSOR_ROUTE | Pin `e481611…`; claimed 47/47 · 17/18 · NEUTRAL_PROFILE |
| AP-R2 | Owner corrections #1–#10 embedded (not orphaned chat notes) | CURSOR_ROUTE | Tables in INTEGRATION_PLAN §0.1 + mirrored criteria below |
| AP-R3 | Wire explicitly gated on Codex accept | OWNER | Phase 1 = Codex; Phase 2 = Owner GO implementation |
| AP-R4 | Published GitHub · Notion · Context | CURSOR_ROUTE | Links in STOP report |
| AP-R5 | STOP flags | — | NO IMPLEMENTATION · NO LIVE · NO MERGE · NO CORE · NO MATRIX EXPANSION · AUTH CLOSED · CAUSAL_EFFECT=NOT_TESTED |

---

## B. Gate before offline wire

### B0 — Independent Codex acceptance (hard gate)

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-01 | Do not wire unverified HEAD | **P0** | **Codex** · OWNER | Written accept of **47/47 · 17/18 · NEUTRAL_PROFILE IMPLEMENTED_OFFLINE** on SHA **`e481611…`** (or successor pin + re-review); Draft #234 not merged by this plan |
| AC-02 | App baseline unchanged | **P0** | OWNER | `a8c41f83…` pinned; **no** ClaimScope core (Owner #10) |

### B1 — Binding, identity, fail recording

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-03 | Active path C1–C5 → EA3 @ pin | **P0** | CURSOR_ROUTE | No legacy durable_cycle in active path; smoke A+C offline green |
| AC-04 | Identity + B1-06 reject **and** error record (Owner #2) | **P0** | INTEGRATION · CURSOR_ROUTE | WRONG_CELL/foreign/corrupt → no delivery **+** durable error row |
| AC-05 | Thin bind only | **P0** | CURSOR_ROUTE | Diff shows no Claude rewrite |

### B2 — Owner methodology corrections

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-06 | Field-split change metrics (Owner #6) | **P0** | CURSOR_ROUTE | Separate lesson/status/applicability/delivery flags; no counter-only CONTENT_CHANGED |
| AC-07 | Revision = prior experience + concrete new evidence (Owner #4) | **P0** | METHODOLOGY · CURSOR_ROUTE | Revision audit shows both; no oracle; no S1 dump |
| AC-08 | Neutral profile MAIN no-hint (Owner #1) | **P0** | CURSOR_ROUTE · ADAPTER | `profile="neutral"`; 0 hint; 0 verdict leak |
| AC-09 | Lab applicability only (Owner #10) | **P0** | METHODOLOGY · OWNER | No core expansion; lab tags |
| AC-10 | E01 ContextFacts auto-drop | **P0** | METHODOLOGY · OWNER | Default **OFF** |
| AC-11 | Assigned · delivered · model decision (Owner #7) | **P0** | CURSOR_ROUTE · METHODOLOGY | All three in evidence schema per probe |
| AC-12 | ORACLE ≠ user testimony (Owner #8) | **P0** | METHODOLOGY · CURSOR_ROUTE | Label/scoring not user-evidence class |

### B3 — Condition plumbing

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-13 | SWAP provenance bind (Owner #5) | **P0** | CURSOR_ROUTE · ADAPTER | From other acquired object + origin; foreign restore fails+records |
| AC-14 | FIXED_REP shared acquisition (Owner #5) | **P0** | CURSOR_ROUTE · ADAPTER | One response; shared hash/origin; no 5× PRIMARY |
| AC-15 | Child restore; **no parent fallback** (Owner #3) | **P0** | CURSOR_ROUTE · ADAPTER | Child verified snap + EA3 only; parent cannot rewrite memory after; fallback helper absent |
| AC-16 | Shared EI-04 transport | **P0** | CURSOR_ROUTE | `transport=`; no alt client |
| AC-17 | Keep CAUSAL `build_probe_messages` (Owner #9) | **P0** | INTEGRATION · CURSOR_ROUTE | Builder retained; full payload contract checklist green |
| AC-18 | Payload polarity direction audit | **P1** | CURSOR_ROUTE | Non-SWAP mismatch fail; SWAP allowed |

### B4 — Post-wire seals

| ID | Need | P | Owner | Done when |
|----|------|---|-------|-----------|
| AC-19 | B1+B0 regressions green | **P0** | CURSOR_ROUTE | Documented counts on post-wire tip |
| AC-20 | EA3 suite re-check on same pin | **P0** | ADAPTER · CURSOR_ROUTE | 47/47 class still holds |
| AC-21 | New offline seal | **P1** | CURSOR_ROUTE · OWNER | New seal; historical archives kept |
| AC-22 | CAUSAL_EFFECT NOT_TESTED | **P0** | ALL | No causal claim from offline |

---

## C. LIVE gate (out of this review)

| ID | Criterion | Status |
|----|-----------|--------|
| LV-01 | AUTH OPEN + Owner GO LIVE | **CLOSED** |
| LV-02 | API budget approved | not executable by this review |
| LV-03 | NetworkLiveTransport only delta | planned |
| LV-04 | Causal scoring under frozen rubric | NOT_TESTED |

LIVE before AC-01…AC-22 + LV-01 → **non-acceptance**.

---

## D. Non-acceptance / stop

1. Wire before Codex accept on `e481611…`  
2. Cursor rewrite of `ea3_*`  
3. Core ClaimScope / matrix expansion  
4. Parent restore fallback  
5. MAIN annotated verdicts / apply-hint  
6. ORACLE treated as user testimony  
7. Silent E01 ContextFacts ON  
8. Synthetic lesson substitution  
9. Offline PASS as causal proof  
10. PR #234 merge without separate Owner decision  
11. Overwrite A.1/B/B.1 seals  

---

## E. Owner corrections → acceptance map

| Owner # | Blocks |
|---------|--------|
| 1 Neutral MAIN | AC-08 |
| 2 Reject + error record | AC-04 |
| 3 No parent fallback | AC-15 |
| 4 Revision package | AC-07 |
| 5 SWAP/FIXED_REP provenance | AC-13 · AC-14 |
| 6 Field split | AC-06 |
| 7 Assigned/delivered/decision | AC-11 |
| 8 ORACLE class | AC-12 |
| 9 Keep CAUSAL builder | AC-17 |
| 10 No core applicability | AC-02 · AC-09 |

---

## F. This-run STOP checklist

- [x] Docs updated under `docs/integration-prep/`  
- [x] EA3 pin → `e481611…` + claimed 47/47 · 17/18 · NEUTRAL_PROFILE  
- [x] Owner #1–#10 embedded  
- [x] No runner/app/matrix implementation  
- [x] No LIVE / API / merge  
- [x] Publish GitHub + Notion + Context  
- [x] Await Codex on new HEAD before any wire  

**AUTHORIZATION=CLOSED · IMPLEMENTATION=NOT_STARTED · LIVE=NOT_RUN · CAUSAL_EFFECT=NOT_TESTED · CODEX_ACCEPTANCE=PENDING**
