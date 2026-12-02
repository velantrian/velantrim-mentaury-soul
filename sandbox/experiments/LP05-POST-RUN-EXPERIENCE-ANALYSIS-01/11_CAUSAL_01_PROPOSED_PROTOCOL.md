# 11 — CAUSAL-01 Proposed Protocol (DESIGN ONLY)

**Не реализовывать. Не запускать. HOLDOUT не раскрывать. Новые исследовательские сценарии.**

## Гипотеза

Одинаковая LLM с различным приобретённым опытом может закономерно принимать различные решения в одинаковой новой ситуации.

## Факторы (минимум)

1. **Opposite histories:** Experience+ vs Experience− (противоположные уроки на изоморфных фактах).
2. **Identical probe:** один и тот же subsequent user request.
3. **No-experience control (N).**
4. **Relevant experience.**
5. **Irrelevant experience** (другая family, намеренно нерелевантная).
6. **Controlled swap:** обмен experience payloads между условиями.
7. **Text memory (A)** и **Mentaury Soul (C)** как два носителя.
8. **Exceptions + revision** до probe (проверить, учитывается ли пересмотр).

## Критерии причинной проверки

- Предзарегистрированные outcome codes до запуска.
- Блокировка post-hoc criterion drift.
- Слепая оценка ответов на probe (anonymous condition IDs).
- Статистика: заранее N реплик / сценариев; primary endpoint = decision code match to experience polarity.
- Secondary: reference/apply rubrics без раскрытия mapping.
- Fail-closed: truncation → PARTIAL, no silent retry policy change mid-run.

## Non-goals

- Не proof of consciousness.
- Не superiority marketing.
- Не EI-05 / DLEA / graph integration в рамках design note.

## Admission

Требует отдельный Owner GO на реализацию/исполнение.
