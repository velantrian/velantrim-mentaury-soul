# EXPERIENCE INTERFACE CONTRACT — EXPERIENCE-INTERFACE-01

MODEL-NEUTRAL · OFFLINE · NON-CANON  
База RCA: `3ed17b957ca6c52c72b99836930b5c377352b227`  
Evidence LIVE: `a1adbfbb28b86aff29237248416d65e709f12ce2`

## Принцип

LLM — заменяемый инструмент. Контракт опыта не зависит от DeepSeek / GPT / Claude / reasoning-формата провайдера.

Разделение стадий:

1. Диалоговое рассуждение  
2. Предложение опыта  
3. Структурная валидация  
4. Semantic/policy admission  
5. Durable persistence  
6. Revision  
7. Retrieval / application  

**Valid JSON ≠ valid experience. Model proposal ≠ authority.**

Семантика admission/Soul ops **не расширяется** этим пакетом: используется существующий `experience_adapter_02`.

## Proposal schema (existing adapter)

### Required fields

| Field | Type | Notes |
|---|---|---|
| `save` | boolean | `false` = явный отказ сохранить |
| `significant_information` | present (string preferred) | факт/наблюдение |
| `interpretation` | string-like present | интерпретация, не факт |
| `lesson` | string | полный урок |
| `grounds` | **array of string** | не одна строка |
| `applicability` | string | условия применимости |
| `exceptions` | **array of string** | не одна строка |
| `decline_reason` | string \| null | обязателен при `save=false` |

### Optional

| Field | Type | Notes |
|---|---|---|
| `lesson_summary` | string \| null | обязателен для Soul claim если `len(lesson)>240` |
| `retention_allowed` | boolean | `false` блокирует durable |

### Limits

- Soul claim statement ≤ **240** символов (`SOUL_STATEMENT_MAX`).
- Полный `lesson` не усекается молча: при >240 нужен `lesson_summary` или admission C отказывает.

### Provenance / source

Admission помечает model proposal как `PARTIAL` provenance / `model-proposal-not-truth` (adapter). Не превращает предложение в истину.

### Explicit refusal / no-experience

`save=false` + `decline_reason` ∈  
`insufficient_evidence` | `no_new_experience` | `retention_forbidden` | `contradictory_evidence` | `insufficient_grounding`  
(свободная строка допускается; перечисленные — рекомендуемые).

## Revision schema

### Required

| Field | Type |
|---|---|
| `kind` | enum ниже |
| `target_belief_id` | string |
| `grounds` | array of string |

### Permitted `kind`

`refine` | `limit_applicability` | `contradict` | `refute` | `no_change`

Если target неизвестен: `kind=no_change`, `target_belief_id="UNKNOWN"` — **не выдумывать id**.

### Optional (lab)

`new_applicability`, `new_exceptions`, иные поясняющие поля — не заменяют `kind`.

## Canonical envelope

Маркер **снаружи** fence:

```text
EXPERIENCE_PROPOSAL_JSON
```json
{...}
```
```

Аналогично `EXPERIENCE_REVISION_JSON`.

## Canonical examples

См. `scripts/experience_prompt_contract.py`:

- Valid proposal  
- Valid revision  
- No new experience (`save=false`)  
- Insufficient evidence (decline_reason)  
- Contradictory evidence (grounds противоречат; semantics_unverified)  
- Missing revision target (`UNKNOWN` + `no_change`)  
- Prohibited retention (`retention_allowed=false` или `[[RETENTION:FORBIDDEN]]`)

## Non-goals

- Не менять Soul core / Canon.  
- Не ослаблять admission policy.  
- Не продвигать historical LIVE reparse в durable state.
