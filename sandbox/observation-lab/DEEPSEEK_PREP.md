# DeepSeek — подготовка к Observation Lab (без LIVE)

Статус: **PREPARED · NOT INTEGRATED · LIVE FORBIDDEN без отдельного разрешения владельца**

## Уже подтверждено (отдельный диагностический запрос)

- HTTP 200
- model ID ответа: `deepseek-flash` (запрошен `deepseek-chat`)
- total tokens: 15
- время: ~579 мс
- `DEEPSEEK_CONNECTION_STATUS = VERIFIED`

## Правила этой песочницы

1. Ключ только в переменной окружения `DEEPSEEK_API_KEY` на хосте агента.
2. Не писать ключ в Git, Notion, журналы, снимки, логи, архивы.
3. Не выполнять LIVE-запросы без отдельного разрешения владельца.
4. Не менять ядро Soul. Не запускать C0–C6. Не подключать Crystal/Titan.

## Как подключать после появления архива Observation Lab

1. Распаковать `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` в workroot.
2. Экспортировать `MENTAURY_APP_CHECKOUT` на закреплённый SHA `a8c41f83…`.
3. Использовать существующий интерфейс лаба (FIXTURE/REPLAY по умолчанию).
4. LIVE-режим — только после явного разрешения и лимита запросов; provenance: provider, model_id, prompt/response hashes, token_usage, timestamp.

## Проверка готовности (без сетевого вызова)

```bash
test -n "$DEEPSEEK_API_KEY" && echo DEEPSEEK_API_KEY_PRESENT=yes || echo DEEPSEEK_API_KEY_PRESENT=no
```

`LLM_INTEGRATION_STATUS` остаётся `PREPARED_NOT_INTEGRATED`, пока Live/FIXTURE-интеграция Soul через Lab не будет фактически проверена на этом хосте.
