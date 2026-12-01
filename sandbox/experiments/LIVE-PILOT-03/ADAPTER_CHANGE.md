# ADAPTER_CHANGE — LIVE-PILOT-03

## Что добавлено (лаборатория, не ядро Soul)

1. `scripts/experience_adapter.py` — парсинг `EXPERIENCE_PROPOSAL_JSON`, правила допуска, `NotesLessonStore`, lab-predefined ops для P03-B.
2. `scripts/pilot03_runner.py` — runner P03-A/B/C/CTRL-NEG поверх Observation Lab Continuity (thinking/max сохранён из LP02 unpack).
3. Auth: `LIVE_AUTHORIZATION_LIVE-PILOT-03.json` (вне Git). До GO: `owner_go=false`; на LIVE: `owner_go=true`, `max_calls=169`.

## Что не сделано

- Новый движок памяти / параллельные beliefs — нет.
- Автоматическое повышение proposal → truth/supported — нет.
- Обход terminal belief / gate — нет.
- Изменения `src/mentaury` — нет.

## Допуск P03-C

Только существующий `claim` → `hypothesis` через `MentauryBridge.apply`. Evidence/gate не выставляются автоматически из текста модели.

## LIVE GO

`owner_go=true`; runner `MAX_CALLS=169` согласован с auth.
