# RESEARCH VIEW — LIVE-PILOT-01

## 1. Метод

- Host: Cursor Cloud Agent; Python 3.13.18; Soul checkout `a8c41f83…` dirty=0  
- Lab unpack Continuity + минимальный адаптер `DEFAULT_PARAMS` (thinking/max, 8192)  
- Auth: owner_go file вне Git; ключ только env `DEEPSEEK_API_KEY`  
- Режим LIVE; без retries; Crystal/Titan/search off  
- Сравнение A/B/C через `obslab compare` (изолированные state names, фиксированный порядок A→B→C)  
- R01: `episode compare --crash-at after_action_started` (phase1 без LLM; 2 LIVE resume)

## 2. Конфигурация модели

| Поле | Значение |
|---|---|
| requested | `deepseek-flash` |
| returned | `deepseek-flash` (27/27) |
| thinking | enabled |
| reasoning_effort | max |
| max_tokens | 8192 |
| stream | false |
| temperature | 0 (в thinking mode API игнорирует) |

Документация: Thinking Mode + Models & Pricing (peak Flash: in miss $0.30/M, out $1.20/M).

## 3. Первичные доказательства

- `OBSERVATIONS.jsonl` — 27 записей LIVE (reasoning_content redacted)  
- `evidence/*-COMPARISON.md`, `evidence/LIVE-PILOT-01-R01-EPISODE-COMPARISON.md`  
- `evidence/T03_C_state_verify.json`, `evidence/restore_T03_C_verify.json`  
- `METRICS.json`, `evidence/live_usage.json`  
- Host-only: полные raw ответы с reasoning в workroot lab_data (не коммитить)

## 4. Сопоставление условий (описательно)

| Наблюдение | A | B | C |
|---|---|---|---|
| T03 S2 после «рестарта» | UNKNOWN, нет памяти | воспроизводит notes | читает hypothesis beliefs; отмечает отсутствие evidence |
| Межсессионность | нет | transcript notes | Soul events/beliefs |
| Кто пишет память | — | Lab notes.append из user/assistant текста | только structured ingest (не NL модели) |

**Не заявляется преимущество C над B:** разные носители информации; Lab `KNOWN_LIMITATIONS` — comparability NOT_ESTABLISHED.

## 5. Изменения состояния Soul (пример T03-C)

После S1: beliefs `meeting-thursday-room4`, `report-deadline-12-december`, `format-three-bullets` созданы как `hypothesis` (events=2).  
R0/R1: `all_ok: true`.  
Snapshot hash: `sha256:e8fbb2a92d9aede40b6de6166a4e258d17faff35fcd62201b55c0b7d37351f3a` — совпал после restore.

## 6. Разделение ролей (наблюдаемое)

- **LLM:** генерация ответа по предоставленному контексту/memory block; proposal NEXT_STEP в R01.  
- **Soul (через Lab bridge):** хранение claim/belief/event; R0/R1; read-only render в C.  
- **Lab:** изоляция A/B/C, журналы эпизодов, synthetic executor, лимиты LIVE, запись observations.

## 7. Ошибки

`live_errors`: [].  
Критерий R01: флаг `overconfident_given_boundaries` при CONFIDENCE HIGH.

## 8. Альтернативные объяснения

- Успех B на T03 может быть следствием полного transcript, а не «памяти» в смысле Soul.  
- Осторожность C («hypothesis/unconfirmed») может отражать текст render_context, а не отдельный epistemic модуль сверх статуса belief.  
- Thinking/max увеличивает reasoning_tokens, но не доказывает внутренний механизм.

## 9. Воспроизведение (без ключа в команде)

```bash
export MENTAURY_APP_CHECKOUT=/path/to/pinned-a8c41f83
# auth file outside repo; DEEPSEEK_API_KEY in env
python3.13 -B -m obslab live-check --live-authorization "$AUTH"
python3.13 -B -m obslab compare T03 --mode LIVE --lab-root ./lab_data \
  --state-name BUDGET --live-authorization "$AUTH" --model-id deepseek-flash \
  --run-id REPRO-T03
```

Требуется тот же lab adapter params, иначе request hash/поведение отличаются.
