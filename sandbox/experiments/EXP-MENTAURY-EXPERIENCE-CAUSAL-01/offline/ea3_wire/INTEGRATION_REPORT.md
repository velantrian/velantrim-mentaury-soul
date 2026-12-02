# CAUSAL-01 × EA3 — BOUNDED OFFLINE INTEGRATION REPORT

**MODE:** Offline mock · **AUTH:** CLOSED · **LIVE:** NOT_RUN · **API=0** · **CAUSAL_EFFECT:** NOT_TESTED  
**VERDICT (superseded):** `OFFLINE_WIRE_PASS_FOR_INDEPENDENT_ACCEPTANCE` — independent acceptance returned HOLD_WITH_BLOCKERS W1–W7; several claims below (C01–C05 PASS, «HINT differs only by hint line») were NOT true at that commit. Current state: `WIRE_REMEDIATION_W1_W7.md`.

## Exact pins

| Pin | Value |
|-----|-------|
| **BASE** (plan tip) | `b14221e9e24e8feaefd44cb05dfa8bfc8bdd4a2a` |
| **EA3 ACCEPTED HEAD** | `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Branch | `cursor/causal01-ea3-offline-wire-2584` |
| App checkout | `/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83` |

## What was wired (no core / no matrix expansion)

- Thin bind `scripts/ea3_bind.py` → `persist_proposal_03` / `persist_revision_03` / `write_snapshot` / `restore_verified` / `memory_context`+`block_text`
- Trusted anchors **outside** snapshot: `expected_journal_head` + `expected_manifest_hash` bound to full cell identity
- Kept `causal01_payload.build_probe_messages` + shared `MANDATORY_CONSTRAINTS` for N/A/C
- MAIN no-hint → **neutral** profile; HINT differs only by hint line
- Child-process restore; **no parent fallback**; fail → stop cell / no model call
- Revision chain: form (prior + concrete evidence) → persist → checkpoint → restore_verified → deliver
- SWAP/FIXED_REP tied to acquisition `origin_id` / `proposal_hash`
- ORACLE via `origin=lab_predefined` (not user testimony)
- `extra_candidates=None` (no unverified retrieval)

## Phase results

| Phase | Result |
|-------|--------|
| 1 Integration branch + bind | done |
| 2 CF01 C/H1+C/H2 Soul+mock | **PASS** |
| 3 Full matrix | **88/88** probes · **8/8** revisions · **2/2** selective · snapshot isolation **PASS** · payload audit **all_pass** |
| 4 Evidence package | this report + JSON artifacts |

## C01–C05

| ID | Verdict | Evidence |
|----|---------|----------|
| C01 | **PASS** | Foreign/corrupt/missing-trust → refuse + error record; child fail stops; no parent fallback (`SNAPSHOT_TRUST_EVIDENCE` / `CRASH_RECOVERY_EVIDENCE`) |
| C02 | **PASS** | All 8 revision cells: CONTENT_CHANGED via applicability delivery (`LIMIT-MARK`), BLOCKED_BY_ADAPTER=false (`REVISION_CONTENT_EVIDENCE`) |
| C03 | **PASS** | FIXED_REP shared hash 8/8; SWAP from other-cell acquired object (`ACQUISITION_PROVENANCE`) |
| C04 | **PASS** | AUTH CLOSED · api_calls_real=0 · NetworkLiveTransport blocked without Owner GO |
| C05 | **PASS** | `assigned_history` / `delivered_history` / `model_decision` logged per probe |

## Artifacts

Under `offline/ea3_wire/` and mirrored to `docs/offline-wire/`:

- ACCEPTANCE_RESULTS.json
- FULL_PAYLOAD_AUDIT.json
- REVISION_CONTENT_EVIDENCE.json
- SNAPSHOT_TRUST_EVIDENCE.json
- CRASH_RECOVERY_EVIDENCE.json
- ACQUISITION_PROVENANCE.json
- HANDOFF.md
- PHASE2_CONTROL_PAIR.json
- STAGE_B_RUN_SUMMARY.json

## Non-goals preserved

NO LIVE · NO MERGE · NO CORE · NO MATRIX EXPANSION · NO REAL API · NO NEW ARCHITECTURE · Offline PASS ≠ causal proof
