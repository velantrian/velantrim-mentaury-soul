# RESPONSIBILITY MATRIX — CAUSAL-01 × EA3 Integration

**MODE:** READ-ONLY plan · AUTH CLOSED · NO IMPLEMENTATION  
**REVIEW:** `ACCEPTED_WITH_CORRECTIONS`

Pins: B.1 seal `c3080dc7…` · PR #234 @ **`e481611…`** · app `a8c41f83…`  
EA3 claimed: **47/47** · **17/18** mutation · **NEUTRAL_PROFILE IMPLEMENTED_OFFLINE** · Codex accept **PENDING**

Lanes: **CURSOR_ROUTE** · **ADAPTER** · **INTEGRATION** · **METHODOLOGY** · **OWNER**

---

## 1. Lane definitions

| Lane | Owns | Must not |
|------|------|----------|
| CURSOR_ROUTE | `stage_b_runner`, CAUSAL audits, transport, durable_seq, FIXED_REP/SWAP orchestration, error records, journals | Rewrite EA3; change Soul core; parent restore fallback |
| ADAPTER | `ea3_*` at pin `e481611…`, provenance, WA, verified snaps, neutral/annotated render | Edit CAUSAL matrix; merge without Owner |
| INTEGRATION | Binding, identity schema, payload contract with CAUSAL builder | Parallel architecture; switch to `assemble_request` without Owner |
| METHODOLOGY | Contrasts, MAIN no-hint, field separation, ORACLE class, assigned/delivered/decision | Silent protocol changes mid-LIVE |
| OWNER / Codex | Auth gates, independent accept, app baseline, LIVE GO, PR merge | — |

---

## 2. Compatibility / responsibility grid

| Topic | CURSOR_ROUTE | ADAPTER | INTEGRATION | METHODOLOGY | Status |
|-------|--------------|---------|-------------|-------------|--------|
| Neutral profile MAIN no-hint (Owner #1) | Wire `profile="neutral"` | Provides neutral render | Contract check | MAIN invariant | EA3 IMPLEMENTED_OFFLINE; CAUSAL not wired |
| B1-06 reject + error record (Owner #2) | **Must record** | `WRONG_CELL`/hash reject | Map codes | Fail-closed valid | Open until wire |
| No parent restore fallback (Owner #3) | **Must ban** fallback | Child uses `restore_verified` | Docs/env | Independence | Planned |
| Revision = prior + new evidence (Owner #4) | Build revision msgs | N/A | Audit | Protocol | Planned |
| SWAP/FIXED_REP provenance bind (Owner #5) | Orchestrate + shared origin | Provenance classes | Schema | FIXED_REP≠e2e | B.1 partial; EA3 needed |
| Split content/status/applicability/delivery (Owner #6) | Metrics | Render fields | Evidence schema | Scoring | Planned |
| Assigned / delivered / model decision (Owner #7) | Log all three | Delivery facts | Schema | Scoring | Planned |
| ORACLE ≠ user testimony (Owner #8) | Audit label | Bind/override class if needed | — | Control only | Planned (EA3 note: lab_predefined still CURRENT_USER_TESTIMONY — CAUSAL must not treat as user evidence) |
| Keep CAUSAL builder (Owner #9) | `build_probe_messages` | Optional assemble unused | Payload contract | — | Decided |
| No core for applicability (Owner #10) | — | Lab journal | — | Lab≠Soul | Decided STOP |
| H1/H2 isolation | **Done** B.1 | Slot ownership | Keys | Polarity factor | B.1 fixed |
| C revision delivery | Metric honesty | **P0** render | — | — | Gap until wire |
| Draft PR #234 merge | — | Author | — | — | Owner only |
| Independent Codex accept | — | Evidence pack | — | — | **PENDING** on `e481611…` |
| LIVE | Gates | — | — | — | CLOSED |

---

## 3. Changes with need / priority / owner / done criterion

### R-01 Identity key alignment + reject recording

- **Need:** EA3 ownership + B.1 polarity + Owner #2  
- **P0** · **Owner:** INTEGRATION · CURSOR_ROUTE  
- **Done:** Key tuple documented; mismatch/foreign/corrupt → reject **and** error row

### R-02 Wire C1–C5 to EA3 pin `e481611…`

- **Need:** Legacy lacks delivery/verify/neutral  
- **P0** · **Owner:** CURSOR_ROUTE · ADAPTER  
- **Done:** Active path EA3 only for those ops; after Codex accept + Owner GO

### R-03 Neutral MAIN + field-split metrics

- **Need:** Owner #1/#6  
- **P0** · **Owner:** CURSOR_ROUTE · METHODOLOGY  
- **Done:** MAIN uses neutral; separate change flags; no counter-only CONTENT_CHANGED

### R-04 Provenance bind SWAP/FIXED_REP + ORACLE class

- **Need:** Owner #5/#8  
- **P0** · **Owner:** CURSOR_ROUTE · METHODOLOGY  
- **Done:** Shared acquisition ids; ORACLE not scored as user evidence

### R-05 No Claude rewrite; keep CAUSAL builder

- **Need:** Owner #9 + non-duplication  
- **P0** · **Owner:** CURSOR_ROUTE · INTEGRATION  
- **Done:** Thin bind only; `build_probe_messages` retained under contract

### R-06 Codex acceptance before wire

- **Need:** Unverified patch risk  
- **P0** · **Owner:** Codex · OWNER  
- **Done:** Written accept 47/47 · 17/18 · NEUTRAL_PROFILE on `e481611…`

### R-07 No core ClaimScope / no parent fallback

- **Need:** Owner #3/#10  
- **P0** · **Owner:** CURSOR_ROUTE · OWNER  
- **Done:** Lab-only applicability; regression proves no parent memory rewrite after child

---

## 4. Explicit non-duplication rule

| Claude Code already owns (`e481611…`) | Cursor must not redo |
|--------------------------------------|----------------------|
| WA journal, reconcile | New journal format |
| Verified snapshots + WRONG_CELL | Alternate snapshot crypto |
| Provenance MODEL_INTERPRETATION | Alternate evidence taxonomy |
| Revision version render + **neutral profile** | Parallel renderer |
| Budget assemble/receipts | Second budget stack (builder stays CAUSAL) |

Cursor may: bind, identity, CAUSAL audits, MAIN no-hint, FIXED_REP/SWAP orchestration, transport, metrics, error records, assigned/delivered/decision logging, journals, seals.
