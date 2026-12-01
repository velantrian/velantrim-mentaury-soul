# PROTOCOL — LIVE-PILOT-02 · Cognitive Diversity & Continuity

Дата UTC: 2026-12-01  
Исполнитель: Cursor Cloud Agent  
Ветка: `research/portable-sandbox-01`  
Baseline Soul: `a8c41f83697fb281c051012260319b921cf2bde8`  
Предшественник: LIVE-PILOT-01

## Разрешение и лимиты

Владелец утвердил задание LIVE-PILOT-02: ≤300 запросов, ≤5 000 000 токенов, ≤$10, без автоповторов. Crystal/Titan DISABLED. Только DEVELOPMENT / synthetic.

## Модель

- ID: `deepseek-flash` (V4.1 Flash)
- thinking: enabled; reasoning_effort: max
- max_tokens: **адаптивный** (8192 / 16384 / 32768) с потолком авторизации 131072 (офиц. thinking+max до 128K; abs max 384K)
- stream: false; retries: 0

## Корпус

Пакет `VELANTRIM_MENTAURY_SOUL_RESEARCH_01` (SHA zip `783ef3cb…9e5d`); внутренние SHA256SUMS OK.  
HOLDOUT и EVALUATION holdout keys **не** передавались модели и **не** публикуются в этом пакете.

## Этапы

1. **I Diversity:** 12 DEVELOPMENT кейсов × A/B/C (изолированные state)
2. **II Mixed growth:** SYNTHETIC ADAPTATION 50 user-turns × A/B/C; checkpoints 10/25/50 (100 пропущен для бюджета)
3. **III Revision:** Observation Lab T04 A/B/C
4. **IV Continuity:** snapshot/restore C + «Продолжай» + fresh A/B control + R01 crash/resume

## Адаптер

Workroot Lab unpack: DEFAULT_PARAMS thinking/max, ceiling 65536 (runner lowers adaptively). Soul core unchanged.
