# J-029 — EXPERIENCE-INTERFACE-04 LP05 FINAL PATCH & LIMITED LIVE SMOKE

- Дата UTC: 2026-12-02
- Exact BASE: `05c76e2cf0ac83a90e7da62218b5fdf83bcd6820`
- Branch: `cursor/experience-interface-04-2584`
- Owner decision: **APPROVED — LIMITED LIVE SMOKE TEST**
- Full 408 LIVE matrix: **NOT AUTHORIZED** (requires separate Owner GO)

## Patch

- Token reserve: UTF-8 bytes/1 + overhead (replaces chars/1).
- Thinking: **enabled**, `reasoning_effort=high` (LP04 parity direction; max_tokens covers reasoning+output, no double-count).
- Validate usage / model ID / finish_reason; actual spend vs caps.
- Models: `deepseek-flash`, `deepseek-v4-pro` (official docs 2026-12-02).

## Caps (smoke)

- Calls ≤ 24 · Tokens ≤ 1_000_000 · USD ≤ 5 · retries = 0
- Configs: A+C · both models · synthetic DEVELOPMENT corpus (D01 chain)

## DLEA (design only — NOT implemented)

Flash dialogue → Pro retrospective → Soul admit/store/revise → Flash reuse.

## Status flags

- LIVE_AUTHORIZATION for full matrix: still **CLOSED** without separate GO
- This smoke: Owner-approved one-shot bound to published HEAD
- SCIENTIFIC_VALIDATION: **NOT_CLAIMED**
- CORE / MERGE / HOLDOUT / NEW ARCHITECTURE: **NOT DONE**

## Artifacts

- `sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts/lp05_limited_smoke.py`
- `sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/<run_id>/`
