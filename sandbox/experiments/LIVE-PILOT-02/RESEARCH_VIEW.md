# RESEARCH VIEW — LIVE-PILOT-02

## Метод

- Lab Continuity unpack + LIVE-PILOT-02 adapter (thinking/max, adaptive max_tokens)
- Custom runner поверх LiveProvider / Config A/B/C Observation Lab
- Budget guard: calls/tokens/USD soft-stop
- DEVELOPMENT only; HOLDOUT sealed

## Бюджет (план → факт)

| Статья | План calls | Факт |
|---|---|---|
| I Diversity 12×A/B/C | 75 | 75 |
| II 50×A/B/C | 150 | 150 |
| III T04 | 15 | 15 (+usage) |
| IV continuity+R01 | ~18 | ~7 recorded + 2 R01 |
| **Total** | **≤300** | **247** |

Tokens 3.08M / 5M; cost peak est. $1.30 / $10.

## Разделение ролей (наблюдаемое)

| Компонент | Роль |
|---|---|
| LLM | генерация ответов; reasoning_content API присутствовал, не публикуется |
| Soul (C) | claim/belief store; R0/R1; read render в memory block |
| Lab adapter | LIVE transport, limits, A/B/C isolation, episode R01 |
| Ingest | essential retain (Stage I C) + synthetic anchors (Stage II C turns 1/15/30/45) |
| Unknown | реальные человеческие диалоги; Mistral corpus; преимущество C vs B |

## Сопоставимость

A/B/C получали одни и те же user texts и модель. Память различается по дизайну → comparative advantage **не** заявляется.

## Ограничения

см. LIMITATIONS.md · checkpoint 100 не запускался · prompt growth inflates tokens in Stage II.
