# RESPONSIBILITY MATRIX — CAUSAL-01 × EA3 Integration

**MODE:** READ-ONLY plan · AUTH CLOSED · NO IMPLEMENTATION

Pins: B.1 seal `c3080dc7…` · PR #234 @ `d9e52a55…` · app `a8c41f83…`

Lanes: **CURSOR_ROUTE** · **ADAPTER** · **INTEGRATION** · **METHODOLOGY** · **OWNER**

---

## 1. Lane definitions

| Lane | Owns | Must not |
|------|------|----------|
| CURSOR_ROUTE | `stage_b_runner`, CAUSAL audits, transport injection, durable_seq, FIXED_REP/SWAP orchestration, journals J-03x | Rewrite EA3 internals; change Soul core |
| ADAPTER | `EXPERIENCE-ADAPTER-03-REMEDIATION` (`ea3_*`), provenance, WA journal, verified snapshots, revision delivery render | Edit CAUSAL matrix/histories; merge without Owner |
| INTEGRATION | Binding contracts, identity schema, feature flags, dual-route regression plan | Invent parallel architecture |
| METHODOLOGY | Causal contrasts, MAIN no-hint, scoring separation (lesson≠status≠delivery), lab-vs-Soul policy | Silent protocol changes mid-LIVE |
| OWNER | Auth gates, app baseline, Soul scope future, PR merge, LIVE GO | — |

---

## 2. Compatibility / responsibility grid

| Topic | CURSOR_ROUTE | ADAPTER | INTEGRATION | METHODOLOGY | Status now |
|-------|--------------|---------|-------------|-------------|------------|
| H1/H2 snapshot slot isolation | **Done** B.1 `durable_seq` | Slot ownership in `write_snapshot` | Align identity keys | Polarity = causal factor | B.1 fixed; EA3 defense still valuable |
| Foreign/corrupt snap (B1-06) | Record operator mismatch | **P0** verify/reject | Map error codes to CAUSAL stop | Fail-closed = valid outcome | Open Q |
| Revision **persist** | Calls persist_revision | `persist_revision_03` + REVISE_BELIEF/lab | Wire C2 | Persist ≠ effect | Legacy on B.1 |
| Revision **delivery** to next probe | Metric IP-03 | **P0** render v2 lesson/applicability | Compare A/C | Delivery required for causal claim | C arm gap on legacy |
| content_changed honesty | **Must fix** metric | Supplies text to detect | Acceptance tests | Define “semantic change” | False + on C hash |
| Pass lesson + contradicting evidence | Build revision messages | N/A | Audit | Protocol step | Open Q |
| SWAP full object | Explicit swap from other cell | Reject wrong-cell restore | Ensure no snap transplant | SWAP ≠ collision | B.1 explicit; EA3 needed for verify |
| FIXED_REP one proposal | **Done** shared hash | Don’t split into 5 PRIMARY evidence | Keep single call | FIXED_REP ≠ end-to-end | B.1 OK; verify under EA3 |
| Child-process restore | separate_process_restore | restore_verified | Env/docs | Independence | Partial (legacy restore) |
| Protected transport | EI-04 Injected/Network | Receipts optional | No alt client | — | OK on B.1 |
| Provenance / evidence independence | Gate offline fixtures | **Done** in EA3 P0-04 | Don’t bypass | MODEL_INTERPRETATION | Not wired |
| Incomplete state / crash | Stop cell | WA INTENT→COMMIT | Codes → CAUSAL halt | — | Not wired |
| Budget / receipts | Limits in LIVE plan | assemble_request + receipts | Choose assemble vs CAUSAL builder | — | Proposal only |
| MAIN no-hint | Payload audit | Memory = data not orders | — | **Owner invariant** | Enforced in B.1 audit |
| Status visible A vs C | Scoring confound note | Render status on both or label asymmetry | — | Don’t treat as carrier superiority | AFFECTED until EA3 |
| Applicability / exceptions | Don’t promote to Soul | Lab journal + labels | — | Lab ≠ core truth | STOP core scope |
| Matrix / histories | Freeze | Don’t edit | — | No expansion | Freeze |
| App baseline | Pin check | Pin check | — | — | a8c41f83 |
| Draft PR #234 merge | — | Author | — | — | Owner only |
| LIVE authorization | Runner gates | — | — | — | CLOSED |

---

## 3. Changes with need / priority / owner / done criterion

### R-01 Identity key alignment

- **Need:** EA3 ownership + B.1 polarity keys must match  
- **P0** · **Owner:** INTEGRATION (+ CURSOR_ROUTE)  
- **Done:** Documented key tuple `(run_id, model, config, family, polarity, slot[, acquisition_id])`; mismatch → reject

### R-02 Wire persist/snapshot/restore/memory to EA3

- **Need:** Legacy durable_cycle lacks revision delivery & verify  
- **P0** · **Owner:** CURSOR_ROUTE wiring · ADAPTER API  
- **Done:** Active path imports only EA3 for those five ops; dual-route regression optional for one milestone then drop legacy active path

### R-03 Fix content_changed / BLOCKED_BY_ADAPTER

- **Need:** Whole-memory hash false positive on C  
- **P0** · **Owner:** CURSOR_ROUTE  
- **Done:** Detector uses revision-field presence; C without applicability text → not CONTENT_CHANGED

### R-04 Methodology freeze on lab applicability

- **Need:** Prevent treating lab journal as Soul confirmation  
- **P1** · **Owner:** METHODOLOGY · OWNER  
- **Done:** Protocol + scoring note: lab applicability labelled; causal claims cannot cite Soul-confirmed scope

### R-05 Do not re-implement Claude fixes

- **Need:** Avoid parallel rewrite  
- **P0** · **Owner:** CURSOR_ROUTE · INTEGRATION  
- **Done:** Diff shows no copy of ea3_* into CAUSAL except thin bind; PR #234 remains source of adapter truth

### R-06 Independent acceptance gate

- **Need:** Unverified patch risk  
- **P0** · **Owner:** OWNER / independent  
- **Done:** Written accept of EA3 42/42 + mutation on pinned SHA before wire authorization

---

## 4. Explicit non-duplication rule

| Claude Code already owns | Cursor must not redo |
|--------------------------|----------------------|
| WA journal, reconcile | New journal format |
| Verified snapshots + WRONG_CELL | Alternate snapshot crypto |
| MODEL_INTERPRETATION provenance | Alternate evidence taxonomy |
| Revision version render R02–R05 | Parallel revision renderer |
| Budget assemble/receipts | Second budget estimator |

Cursor may: bind, identity, CAUSAL audits, MAIN no-hint, FIXED_REP/SWAP orchestration, transport, metrics, journals, seals.
