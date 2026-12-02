# EXPERIENCE-ADAPTER-03-REMEDIATION

**P0 remediation of memory → LLM context delivery integrity.** OFFLINE · no API · no LIVE · no merge · core untouched.

Versioned successor of the audited route (`experience_adapter_02` + `durable_cycle` + the memory part of `prompt_build`).
The audited files are **not modified** (LP05 evidence and CAUSAL-01 Stage B pin their hashes); the fixed route lives here:

| File | Role |
|---|---|
| `scripts/ea3_core.py` | admission, provenance (P0-04), write-ahead journal INTENT→Soul→COMMIT, revision versions (P0-01), inspection/reconcile (P0-03) |
| `scripts/ea3_bridge.py` | Observation Lab bridge + one declared op `revise` = existing P0-014 `REVISE_BELIEF` |
| `scripts/ea3_delivery.py` | verified snapshots (P0-02), tri-state applicability, render (profiles `annotated` default / `neutral` for no-hint arms), final-payload budget, receipts (P1) |
| `scripts/ea3_env.py` | import environment (reuses the existing track modules unchanged) |
| `tests/` | one regression suite run on BOTH routes (`regression.py`), mutation audit, CAUSAL-01 compatibility evidence |
| `audit_baseline/` | ETR-01 audit harness (unchanged except a SHA-pin parameter) |
| `evidence/` | base reproduction, regression results, mutation audit, compat evidence, payload before/after |
| `reports/` | decision report, CAUSAL-01 compatibility matrix + Cursor handoff, limitations, CONTEXT-ACTIVATION-01 design note |

Reproduce: `MENTAURY_APP_CHECKOUT=<clean a8c41f83…> bash run_all.sh <empty_dir>`.

`LIVE_AUTHORIZATION: CLOSED` · `INDEPENDENT_ACCEPTANCE: PENDING` · `CAUSAL_EFFECT: NOT_TESTED`
