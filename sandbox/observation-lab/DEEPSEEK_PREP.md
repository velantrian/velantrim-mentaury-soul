# DeepSeek — Observation Lab

Статус после LIVE-PILOT-01: **LIVE_OBSERVED** (27 вызовов; см. `sandbox/experiments/LIVE-PILOT-01/`).

## Правила

1. Ключ только в `DEEPSEEK_API_KEY` на хосте.
2. Не писать ключ в Git/Notion/логи/снимки.
3. Дополнительные LIVE-запросы — только с новым разрешением владельца и лимитами.
4. Не менять ядро Soul. Не запускать C0–C6. Crystal/Titan отдельно.

## Диагностика connectivity (ранее)

HTTP 200 · `deepseek-flash` · 15 tokens · ~579 ms.

## Lab stock vs pilot adapter

Stock Lab defaults: thinking disabled, max_tokens 256.  
LIVE-PILOT-01 workroot adapter: thinking enabled, reasoning_effort=max, max_tokens=8192 (`ADAPTER_CHANGE.md`).
