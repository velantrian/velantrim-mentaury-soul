# MODEL NEUTRALITY REVIEW — EXPERIENCE-INTERFACE-01

## Claim

Интерфейс опыта остаётся **model-neutral**: контракт и admission не кодируют поведение конкретного LLM-провайдера.

## Checks performed

| Check | Result |
|---|---|
| Prompt block без DeepSeek/GPT/Claude/provider reasoning tips | **PASS** |
| A/C identical experience instructions | **PASS** (test 17) |
| Parser/admission = existing adapter schema | **PASS** (no Soul core change) |
| Offline fixtures provider-independent | **PASS** |
| Historical LIVE used deepseek-flash — documented as instrument, not dependency | **PASS** |

## Separations enforced in docs/code

1. Dialogical reasoning (free text)  
2. Experience proposal (marked JSON)  
3. Structural validation (adapter)  
4. Policy admission (adapter; not weakened)  
5. Persistence (notes/Soul ops)  
6. Revision  
7. Retrieval (out of scope for this package)

## Residual risks

- Модели могут игнорировать контракт (LIVE-PILOT-04 показал это).  
- Neutrality контракта ≠ равная conformance всех моделей.  
- Сравнение моделей — только future design (`NEXT_LIVE_EXPERIMENT_PROPOSAL.md`), **NOT_RUN**.

## Verdict

Интерфейс **остаётся model-neutral**. Готовность к multi-model LIVE не равна выполнению эксперимента.
