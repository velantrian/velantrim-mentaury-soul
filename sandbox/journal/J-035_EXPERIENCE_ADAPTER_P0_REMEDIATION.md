# J-035 — EXPERIENCE ADAPTER · P0 REMEDIATION (memory → LLM context delivery integrity)

**MODE:** bounded implementation · OFFLINE ONLY · **LIVE_AUTHORIZATION:** CLOSED · **CAUSAL_EFFECT:** NOT_TESTED
**Change class (AGENTS.md):** `EVIDENCE_ONLY` — sandbox research; no architecture, state meaning or Canon change; `src/`, `tests/`, CAUSAL-01 and historical archives untouched.
**API_CALLS_REAL:** 0 · NO MERGE · NO CORE · NO NEW CONTEXT CONTROLLER · NO PERPLEXITY PROTOTYPE

## Baseline

- BASE (Cursor tip): `8d588133d48597c2580aca00eecc9902288738b8` · audited HEAD: `6a90cef7e729940815888e6cd7eac7c6cf3d22c0` · application: `a8c41f83697fb281c051012260319b921cf2bde8`
- Code HEAD (evidence): `4b49a43b17ea827a06b06a02adffd47957f1f26a` · branch HEAD at PR creation: `18007efc107bdbc7a13ad25d37cd7cceedc66a7b` (later commits only stamp this entry) · Draft PR: https://github.com/velantrian/velantrim-mentaury-soul/pull/234
- Branch: `ccr-0f346ab0-mzoup8` (from BASE). The Cursor branch `cursor/experience-interface-04-2584` was **not modified**.

## Result

| Item | Result |
|---|---|
| Base reproduction (audit harness on exact BASE) | 27/27 verdicts identical to ETR-01 |
| Regression (one predicate set, both routes) | HEAD 47/47 NOT_REPRODUCED · 27 FIXED · 12 new · 5 controls · 3 unchanged |
| Historical defects | R02–R05, D01–D07, F01, CF-01/02/05/06 — REPRODUCED_ON_BASE → FIXED → NOT_REPRODUCED_ON_HEAD |
| Mutation audit | 18 mutants, 17 caught; M04a expected (second defense layer) |
| P0-01 | statement revision via existing `REVISE_BELIEF`; **Soul-governed applicability = architectural deficit, STOPPED** (owner decision) |
| New finding | Stage B state/snapshot slot keyed without polarity → `C_HINT` H1 cells received the H2 lesson (4/8 in their payload audit) |

## Deliverables

`sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION/` — `reports/P0_REMEDIATION_REPORT.md`, `reports/CAUSAL01_COMPATIBILITY.md`,
`reports/CONTEXT_ACTIVATION_01_DESIGN_NOTE.md` (design only), `reports/RESULTS_TABLE.md`, `reports/MUTATION_TABLE.md`, `NOTION_HANDOFF.md`,
`evidence/` (base reproduction, regression results, payload before/after, mutation audit, compat evidence), `run_all.sh`.

Reproduce: `MENTAURY_APP_CHECKOUT=<clean a8c41f83…> bash sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION/run_all.sh <empty_dir>` (~18 s, offline).

## Not done / stopped

Soul-governed applicability (owner decision) · integration into the EI-04 orchestrator / CAUSAL-01 (handoff only) · deletion/revocation contract (D08) ·
terminal reconsideration (core) · CONTEXT-ACTIVATION-01 (design note only). `sandbox/MANIFEST.json` intentionally not touched (Cursor-owned).

## Status

```text
IMPLEMENTATION_STATUS: IMPLEMENTED_OFFLINE (P0-01 Soul-governed applicability STOPPED)
REGRESSION_STATUS: 47/47 NOT_REPRODUCED ON HEAD
CAUSAL_COMPATIBILITY: AFFECTED (revision delivery, slot collision, arm asymmetry); latent (provenance, crash); handoff prepared, not applied
INDEPENDENT_ACCEPTANCE: PENDING
LIVE_AUTHORIZATION: CLOSED
```

## Note on numbering

Cursor's branch already contains `J-034_EXP_MENTAURY_EXPERIENCE_CAUSAL_01_STAGE_B1.md` (Stage B.1, `9de0322`). This entry was renamed from J-034 to J-035 to avoid a duplicate number; renumber again if a different J-035 appears.

## Addendum — neutral render profile

`DeliveryPolicy(render_profile="neutral")` added at owner request after the Codex/ChatGPT review (no applicability verdicts, no context-based selection, apply-instruction removed, fail-closed leak guard). Tests N01–N05, mutants M14–M17. Totals now: 47 tests (HEAD 47/47 NOT_REPRODUCED; 27 FIXED, 12 new, 5 controls, 3 unchanged), 18 mutants (17 caught; M04a expected). Evidence code commit `4b49a43b17ea827a06b06a02adffd47957f1f26a`.
