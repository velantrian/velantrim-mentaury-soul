# LIVE EXECUTION REPORT — LIVE-PILOT-04

UTC close: 2026-12-01T20:52:32Z (runner SUMMARY) · post-process after.

## Identity

| Field | Value |
|---|---|
| Execution HEAD | `43c1d03d21f104edec52aefcda3c9bc3b931110f` |
| Authorized HEAD | `43c1d03d21f104edec52aefcda3c9bc3b931110f` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Run ID | `LP04-LIVE-20261201A` |
| Model | `deepseek-flash` (requested=returned) |
| Mode | REAL LIVE · no `--transport-fixture` · no `simulation_only` |

## Execution status

**COMPLETE_API_204_PRIMARY_EVIDENCE** (204/204 HTTP 200, finish_reason=stop).

Runner automated `m_ok` / summary `pass` flags are **false** because structured Soul/notes persistence checks found **0** durable beliefs/envelopes after M01/M02. This is treated as a **research observation**, not as missing primary API evidence.

| Metric | Value |
|---|---|
| Planned calls | 204 |
| Attempted API calls | **204** |
| Successful HTTP 200 | **204** |
| Failed API calls | **0** |
| Blocked before transport | **0** |
| Completion (calls) | **100%** |
| Prompt tokens | 373594 |
| Completion tokens | 341393 |
| Reasoning tokens | 226476 |
| Total tokens | **714987** |
| Estimated cost USD | **≈ 0.5218** (rates 0.30 / 1.20 per 1M) |
| Budget max USD | 10.00 |
| Errors / omissions (cells) | none |

Scenarios completed: D01–D12, M01–M02 × N/A/C (all cells full length).

## Persistence / revision / restore (honest)

- `EXPERIENCE_PROPOSAL_JSON` emissions (A/C): **0**
- `EXPERIENCE_REVISION_JSON` emissions (A/C): **0** (no durable admission path triggered)
- Admissions accepted: **0**
- M01/M02 Config C belief_count after run: **0**
- M01/M02 Config A envelopes: **0**
- Snapshot/restore machinery executed on planned boundaries; durable experience content was not admitted because the model did not emit the required proposal/revision JSON markers under LIVE prompts.

Interpretation (bounded): under the frozen LIVE prompts, the model produced dialogical analysis but did **not** emit the structured experience envelopes that the offline fixture transport had injected. Therefore comparative Soul-vs-text-memory **persistence advantages cannot be claimed** from this run’s durable-state checks. Primary dialogue outputs remain available for blind evaluation.

## Blind evaluation

- Pack: `live_execution/BLIND_EVAL_PACK.json` (90 S2 items, shuffled)
- Mapping: random, sealed offline; bound to HEAD+run_id; **not** in GitHub; **unblinding NOT performed**
- Safety check: PASS (no direct N/A/C config fields in pack)

## Authorization closure

| Field | After run |
|---|---|
| LIVE_AUTHORIZATION | **CLOSED** |
| OWNER_GO | **CONSUMED** |
| Second LIVE run | **forbidden** |

## Scientific boundaries

MEMORY ≠ UNDERSTANDING · CLAIM ≠ BELIEF · BEHAVIOR ≠ CONSCIOUSNESS  
No superiority claim for Mentaury Soul without independent blind scoring.  
No claim of consciousness or subjective experience.

## Evidence paths

- Primary journals: `live_execution/journals/` and results `runs/LIVE/LP04-LIVE-20261201A/journals/`
- Metrics: `METRICS.json`
- Blind pack: `live_execution/BLIND_EVAL_PACK.json`
- Runner summary: `live_execution/RUN_SUMMARY.json`
