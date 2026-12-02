# 10 — Research Limitations

## Design

- Нет причинного контроля опыта (нет counterfactual swap / opposite histories).
- N/A/C — разные memory routes, но одна и та же LLM-семья Flash; Pro матрица **INCOMPLETE**.
- Blind independent content scoring ещё не выполнен на этом пакете (подготовлен handoff).
- `APPLIED` / `DECISION_DIFFERENCE` в файле 05 — исполнительские эвристики, не слепая разметка.

## Measurement

- TTFT NOT_MEASURED.
- Retrieval/persistence/restore latency NOT_MEASURED.
- Behavioral effect after revision NOT_TESTED.
- Cross-scenario interference NOT_TESTED.

## Epistemic

- Novelty vs LLM pretraining NOT_TESTED.
- Не утверждается scientific superiority / consciousness.
- Surface decision difference ≠ causal influence of experience.

## Operational

- PARTIAL_STOP на Pro из-за `finish_reason=length` @ max_tokens=8192.
- Owner: Flash sufficient — Pro resume запрещён этим ТЗ.
