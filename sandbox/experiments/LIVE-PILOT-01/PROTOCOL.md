# PROTOCOL — LIVE-PILOT-01

Дата UTC: 2026-12-01  
Исполнитель: Cursor Cloud Agent  
Ветка: `research/portable-sandbox-01`  
Baseline Soul: `a8c41f83697fb281c051012260319b921cf2bde8`  
Lab: Observation Lab 01 v1.1.0 (Continuity ZIP)

## Разрешение

Владелец подтвердил LIVE-пилот с лимитами: ≤30 запросов, ≤8192 output tokens/call (включая reasoning), ≤500000 total tokens, ≤$2, без автоповторов. Crystal/Titan/search DISABLED. Только синтетические данные.

## Модель

- Запрошено: `deepseek-flash` + `thinking.enabled` + `reasoning_effort=max` + `max_tokens=8192` + `stream=false`
- Сверка с docs: https://api-docs.deepseek.com/guides/thinking_mode/ и Models & Pricing
- Фактически возвращено: `deepseek-flash` на всех 27 вызовах
- Скрытой смены модели/уровня рассуждения не было

## Лабораторный адаптер

В stock Lab `DEFAULT_PARAMS` имел `thinking.disabled` и `max_tokens=256`.  
Минимальный адаптер (только workroot unpack, не ядро Soul): см. `ADAPTER_CHANGE.md`.

## Порядок

1. L0 `live-check` (без сети)  
2. L1 `ask` config A (1 вызов)  
3. `compare` T03, T01, T02, T05 (по 6 вызовов)  
4. `episode compare R01 --crash-at after_action_started` (2 вызова)  
5. STOP: T04 не запускался (нужно 15 вызовов A/B/C при остатке 3)

## Изоляция

A/B/C — отдельные state names. Usage/budget — общий `state/BUDGET/live_usage.json`.  
Ключ только из `DEEPSEEK_API_KEY`. `reasoning_content` в публичных артефактах редактирован.
