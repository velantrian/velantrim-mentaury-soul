# NEXT LIVE EXPERIMENT PROPOSAL — DESIGN ONLY

**EXPERIMENT_STATUS = NOT_RUN**  
NO OWNER GO · NO API · NO LIVE in this package.

## Goal

Сравнить structural conformance и durable experience path при **идентичном** контракте опыта на разных моделях.

## Conditions (single-model)

| ID | Instrument | Notes |
|---|---|---|
| **F** | DeepSeek Flash | verify exact provider model id before auth |
| **P** | DeepSeek Pro | verify exact provider model id before auth |
| **X** | Another compatible LLM (optional) | only if provider id confirmed |

Identical across conditions:

- Dialogue input (same corpus turns / synthetic adaptation schedule)
- Experience contract (`experience_prompt_contract`)
- Adapter (`experience_adapter_02` — no weakened admission)
- Admission policy
- Evaluation criteria (frozen before LIVE)
- Retention boundaries

## Metrics to compare

- Structural conformance (marker/parsed/schema)
- Experience relevance (human/blind rubric — separate)
- Grounding quality
- Preservation of uncertainty / exceptions
- Revision quality
- Durable admission / persist / restore / transfer
- Cost and latency

## Separate condition (do not mix)

**Split-role:** Model D conducts dialogue; Model E proposes experience from transcript.  
Не смешивать со single-model F/P/X в одном анализе без явной стратификации.

## Preconditions before any authorization

1. Exact provider model identifiers verified.  
2. New Owner GO + LIVE_AUTHORIZATION OPEN for that experiment only.  
3. Blind mapping sealed offline.  
4. Budget / call ceilings fixed.  
5. EXPERIENCE-INTERFACE-01 contract frozen as input.  
6. No Crystal/Titan/C0–C6 unless separately authorized.

## What this package does **not** authorize

Any LIVE call, API spend, unblinding, merge, or core change.
