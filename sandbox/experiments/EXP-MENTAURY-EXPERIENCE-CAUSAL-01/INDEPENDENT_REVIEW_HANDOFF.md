# INDEPENDENT_REVIEW_HANDOFF — CAUSAL-01 Stage B

## What to review

Stage B **execution readiness** (mock transport). Not LIVE results.

## Exact pins

- Application baseline: `a8c41f83697fb281c051012260319b921cf2bde8`
- Prior tip before Stage B work: `87c5741bb6ed3a2d048ac2635ec8894a3581eed6`
- Package: `sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/`

## Must verify

1. B01–B15 all PASS in `EXECUTION_PREFLIGHT_RESULTS.json`
2. 88/88 probe cells + revision/selective in `STAGE_B_RUN_SUMMARY.json`
3. `LIVE_ROUTE_ISOLATION_NEGATIVE.json` rejects offline fixtures by provenance
4. `CONTEXT_PAYLOAD_AUDIT.json` — no history replay / oracle / main-arm hint leaks
5. API real calls = 0
6. Historical Stage A/A.1 archives untouched
7. Live Experience Lab not implemented (pointer only)

## Non-goals

NO causal effect claim · NO LIVE · NO merge · NO core · NO graph · NO unblind
