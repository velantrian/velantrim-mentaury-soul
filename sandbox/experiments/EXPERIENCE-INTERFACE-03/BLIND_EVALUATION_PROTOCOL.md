# BLIND_EVALUATION_PROTOCOL (LP05)

## Независимость

LP04 blind evaluation остаётся отдельной. **Не unblind** LP04 и LP05.

## Механика

1. Анонимные метки конфигураций (например X/Y/Z) — randomized.
2. Порядок items — randomized; seed sealed **вне GitHub**.
3. Mapping sealed outside GitHub (`mapping_location=OUTSIDE_GITHUB`).
4. Rubric frozen **before LIVE**.

## Исключить из rater view

- model identifiers
- configuration identifiers (N/A/C)
- admission metadata, revealing condition
- internal paths
- direct condition labels

## Раздельные оси

experience_quality · grounding · uncertainty · revision_quality · transfer · architecture_effects · model_effects

## Template

`blind/BLIND_EVAL_PACK_TEMPLATE.json` — без model/config в items. Заполнение только после LIVE.
