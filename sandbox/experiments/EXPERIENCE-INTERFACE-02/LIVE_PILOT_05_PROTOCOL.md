# LIVE-PILOT-05 PROTOCOL (PREP ONLY)

`EXPERIMENT_STATUS=NOT_RUN` · `LIVE_AUTHORIZATION=CLOSED` · `owner_go=false`

## Research question

How does the intellectual capability of the LLM affect the formation, revision and application of experience under an identical Soul architecture?

## Conditions

| Code | Model id (docs) | Notes |
|---|---|---|
| **F** | `deepseek-flash` | Verified in LP04 |
| **P** | `deepseek-v4-pro` | Docs-resolved; reconfirm before GO |

Memory architectures (identical prompts for A/C experience contract):

| Code | Meaning |
|---|---|
| **N** | Ordinary LLM, no durable experience |
| **A** | LLM + text experience memory (notes envelopes) |
| **C** | LLM + Mentaury Soul |

## Matrix

See `EXPERIMENT_MATRIX.json`: F-N, F-A, F-C, P-N, P-A, P-C.

## Identical across cells

- DEVELOPMENT corpus `VELANTRIM-DIALOGUE-CORPUS-01` SHA `138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c`
- Experience contract (EI-02 prompt)
- Admission policy (`experience_adapter_02`)
- Evaluation criteria (frozen before LIVE; see `EVALUATION_PROTOCOL.md`)
- Retention boundaries
- Restore checkpoints (D: before T05; M: before T14)

## Call plan

Same schedule as LP04: **204 calls per model** → **408 total** (F+P).

D: 12×3×3=108; M: 2×16×3=96; ×2 models = 408.

## Unavoidable provider differences (document, do not erase)

- Pricing / latency / concurrency limits differ (Flash vs Pro).
- Vision support differs (Flash yes; Pro docs: not supported) — unused in this text corpus.
- Provider may route/retire Pro; execution must verify returned `model` field.

## Experience instruction routing (EI-02)

- D proposal → proposal contract  
- D T06_revision → revision contract  
- M T13 → proposal contract  
- M T16 → revision contract  
- Intermediate continuous turns (incl. T06) → no experience envelope forced  

## Blind evaluation

Randomized blind pack; mapping **outside GitHub**.  
LP04 blind evaluation remains a **separate** task (not replaced).

## Non-claims

DEVELOPMENT corpus — no independent generalization claim from previously inspected scenarios.
No consciousness claims. No Canon promotion.

## Authorization

New template: `auth_templates/LIVE_AUTHORIZATION_LIVE-PILOT-05_TEMPLATE.json`  
Previous Owner GO CONSUMED. Do not activate here.
