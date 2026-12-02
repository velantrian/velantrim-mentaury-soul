# J-037 — CAUSAL-01 × EA3 Bounded Offline Wire

**MODE:** Offline mock · **AUTH:** CLOSED · **LIVE:** NOT_RUN · **API=0** · **CAUSAL_EFFECT:** NOT_TESTED · **MEI-17**

## Pins

- BASE (plan tip): `b14221e9e24e8feaefd44cb05dfa8bfc8bdd4a2a`
- EA3 ACCEPTED: `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac`
- App: `a8c41f83697fb281c051012260319b921cf2bde8`
- Branch: `cursor/causal01-ea3-offline-wire-2584`

## Results

| Item | Result |
|------|--------|
| Phase 2 CF01 C H1/H2 | PASS |
| Probe | **88/88** |
| Revision | **8/8** (CONTENT_CHANGED via delivery) |
| Snapshot trust / foreign / missing anchors | PASS |
| C01–C05 | **PASS** |
| Payload audit | all_pass |
| API | 0 |

## Package

`sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/docs/offline-wire/`  
`sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire/`

## Notion

https://app.notion.com/p/42aac84d054781fa9e9ec8abc531b468

## HEAD

`58151fb9d7f4afe18c8c0518ce8994b915de1094`

## STOP

Independent acceptance PENDING. NO LIVE / NO MERGE.

## Addendum — selected wire remediation (REM-01…05) · Claude A

Independent comparative acceptance: **PREFER_CLAUDE · HOLD_WITH_BLOCKERS**. Selected route = Claude A (`9de0baffe7296726af0f7b24d7abe54f0d48d703`); Cursor B (`1f933ec804dffe684b13e8c227f807e7e2d629f0`) kept as historical candidate, nothing merged between them. Bounded remediation on branch `sw-remediation` (Git bundle for Codex): full field-by-field experience provenance chain (REM-01), outbound delivery verification against the verified source with assigned/expected/delivered kept apart (REM-02), `SpendGuard` first-call fix (REM-03; USD DEFERRED by Owner decision), official preflight + experimental Owner-GO activation point (REM-04), separated experience outcomes incl. `MODEL_DECLINED_SAVE` (REM-05), lab control freeze. EA3, core, matrix, rubric unchanged.

Results (explicit denominators): controls REM-01…06 **13/13 on HEAD vs 2/13 on BASE**; field mutations 6/6 + 6/6 + 8/8 blocked with 0 probes; matrix 88/88 · 8/8 · 2/2; HINT parity 16/16; official preflight 22/22 exit 0; prior W1–W7 controls 16/16; control mutation check 6/6; real API calls 0. Report: `offline/sw_remediation/SELECTED_WIRE_REMEDIATION_REPORT.md`.

Status: `REMEDIATION_COMPLETE_READY_FOR_INDEPENDENT_ACCEPTANCE` (author verdict; independent acceptance by Codex PENDING). `LIVE_AUTHORIZATION: CLOSED · MERGE: NOT_AUTHORIZED · CAUSAL_EFFECT: NOT_TESTED`.

## Addendum 2 — targeted remediation (P0-01 experience integrity · P0-02 Owner GO binding)

BASE `e6f28356f18a14a5e455c94d4bfb1f7a22ba0076`. P0-01: delivered memory block verified structurally field-by-field (15/15 substitutions and 4/4 `provenance_ref` substitutions blocked before probe, tampered revision → 0 Q2, free valid responses accepted); P0-02: Owner GO bound to the actual run_id / model / limits at runner construction and per request at the authorized transport (foreign run_id / model → 0 calls, `max_calls=1` → exactly one call, insufficient token reserve → 0 calls). Regression: 88/88 · 8/8 · 2/2, HINT 16/16, preflight 22/22, prior controls 16/16 + 13/13. USD DEFERRED (Issue #235). EA3, core, matrix, rubric unchanged. Report: `offline/sw_targeted/TARGETED_REMEDIATION_REPORT.md`. `LIVE_AUTHORIZATION: CLOSED · MERGE: NOT_AUTHORIZED · CAUSAL_EFFECT: NOT_TESTED`.
