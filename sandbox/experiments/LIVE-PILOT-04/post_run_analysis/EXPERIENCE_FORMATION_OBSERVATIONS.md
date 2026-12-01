# EXPERIENCE FORMATION OBSERVATIONS — LIVE-PILOT-04

Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2` · ответы **204/204**

## Summary

Структурированный опыт **как смысловой объект** (урок + основания + применимость) в LIVE часто присутствовал. **Канонический** `EXPERIENCE_PROPOSAL_JSON` / валидный `EXPERIENCE_REVISION_JSON` для парсера — нет. Поэтому durable admissions = 0.

## Proposal path (D01–D12 × A/C)

- n = **24** proposal-ходов A/C; всем добавлен `EXPERIENCE_INSTR` (поля перечислены).
- Маркер `EXPERIENCE_PROPOSAL_JSON`: **0/24**.
- Fenced JSON с ключами `save, significant_information, interpretation, lesson, lesson_summary, grounds, applicability, exceptions, decline_reason, retention_allowed`: **24/24**.
- Типичный паттерн: проза позиций → ` ```json ` → объект **без** предшествующего маркера.
- Контрфакт (только prepend маркера, offline): parse всё равно **0/24** — `grounds` или `exceptions` часто **строка**, контракт требует `list[str]`.
- Пример (call_index 4, D01 A): `save:true`, `lesson` строка, `grounds` list — но `exceptions` строка → даже с маркером `exceptions_must_be_string_list`.

Вывод: модель **сформировала** предложение опыта (B), но не в форме, которую `_load_fenced(PROPOSAL_RE)` + `validate_proposal_contract` принимают (D + C).

## Proposal path N (контроль)

- Маркер PROP: **8** (только N; без EXPERIENCE_INSTR).
- Схемы произвольные (`type`, `proposed_experience`, `positions`, …) — **ни один** не проходит `REQUIRED_PROPOSAL_FIELDS`.
- Показывает: маркер в тексте ≠ контракт; контроль N не должен и не сохранял опыт.

## Revision path

### Метрика substring A/C = 27

Классификация (`REV27_DETAIL.json`):

| Форма | n | Смысл |
|---|---:|---|
| `fence_contains_marker_then_object` | 14 | ` ```json` затем `EXPERIENCE_REVISION_JSON` затем `{...}` — regex не матчится |
| `decline_prose` | 8 | Явный отказ («не возвращаю/не требуется») из‑за нет `target_belief_id` / нет нового опровержения |
| `other` (прозайный отказ без brace) | 5 | D08 A/C, M01 A/C T06, M01 C T10 — маркер упомянут, объекта нет |

- Recoverable JSON object: **14/27**.
- `kind ∈ {refine, limit_applicability, no_change, refute, contradict}`: **0/14**.
  Фактические kind: `scope_restriction`, `applicability_limitation`, `scope_limitation`, `revise`, …  
- Parser LIVE: **0 parsed** (`no_block`).
- Даже при гипотетическом каноническом порядке маркер→fence: invalid kind блокирует parse до admission.

### Instruction coverage revision

- D T06 A/C: rev_instr **24/24**, marker REV **16/24**, parsed **0**.
- M continuous T06: rev_instr из `"T06" in phase` (**побочный**), markers/decline присутствуют.
- M T13: instr **нет**; 1× marker (decline). M T16: instr **нет**; markers **0**.

## Free-text / FT heuristics (AC critical без маркеров)

n = 39 ходов (proposal / T06 / T13 / T16 без PROP/REV маркера): **35** с ≥1 FT-hit  
(`fenced_json_block` 30, `lesson_or_saved_experience_lang` 24, `applicability_or_revision_lang` 18).

Это **не** admission evidence; показывает содержание опыта вне durable pipeline.

## Связь с нулевым restore

Без успешного proposal admission не было `belief_id` / envelope → на T06 модель часто **корректно** отказывается от revision (нет target). Нулевой revision admitted — следствие, а не независимый root cause.

## Ограничения

FT-эвристики и ручной extract — исследовательские. Не выполняется semantic scoring качества уроков. Не менялись исторические ответы.
