# COMPARABILITY_REPORT

Следующий пилот должен разделять:

1. интеллектуальные возможности LLM;
2. качество отбора опыта (что предложено сохранить);
3. качество представления опыта (envelope / claim+evidence packing);
4. хранение/восстановление Soul;
5. эффекты лабораторного адаптера (ledger, privacy guards, prompts).

## Сопоставимость TEXT vs Soul

- Одинаковый смысловой envelope: lesson, grounds, applicability, exceptions, origin.
- TEXT хранит envelope целиком в lab notes.
- Soul хранит claim≤240 + evidence; полные тела evidence — в lab content ledger для restore/render.
- Промпты извлечения опыта должны быть симметричны для сравниваемых конфигураций (не подсказывать одной сильнее).
- Ресурсные лимиты API/токенов — одинаковые.

`render_comparable_experience()` даёт paired view для аудита.

## Диалоговые последовательности

Готовность принимать jsonl с author/time/source/text/context для будущего корпуса Notion — без автозагрузки секретных диалогов.
