# ROOT CAUSE ANALYSIS — LIVE-PILOT-04 POST-RUN

MODE: READ-ONLY / OFFLINE · LIVE_AUTHORIZATION = CLOSED · OWNER_GO = CONSUMED  
Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2`  
Execution HEAD (journals): `43c1d03d21f104edec52aefcda3c9bc3b931110f`  
Run ID: `LP04-LIVE-20261201A`  
Проверено ответов: **204/204**

## Вердикт

Ноль сохранённых структурированных опытов объясняется **обрывом до admission**, а не отказом Soul/notes на persist. На A/C proposal-ходах модель почти всегда сформировала опыт в fenced JSON с нужными именами полей, но **без маркера `EXPERIENCE_PROPOSAL_JSON`** и часто с неверными типами (`grounds`/`exceptions` как строка). Парсер вернул `no_block` → `admit_*` не вызывался с `parsed=true` → ops = 0 → restore пуст. Отдельно: 27 AC substring-«ревизий» в METRICS — это маркеры/упоминания, не parsed и не admitted; LIVE_EXECUTION_REPORT ошибочно свёл их к «0 emissions».

Единой причины A–F **нет**: подтверждены **B + C + D**; **E/F не достигнуты**; **A** не является исключительным объяснением.

## Цепочка (факт по журналу)

| Этап | Наблюдение | Доказательство |
|---|---|---|
| Диалог | 204/204 HTTP 200 | `live_execution/journals/CALLS.jsonl`, `METRICS.json` |
| Формирование опыта (смысл) | На 24/24 A/C `proposal_*` есть fenced JSON с `save`/`lesson`/… | CALLS text + `EXPERIENCE_FORMATION_OBSERVATIONS.md` |
| Структурированное предложение | Маркер `EXPERIENCE_PROPOSAL_JSON` на A/C: **0**; на N: **8** (чужая схема) | CALL_SCAN |
| Парсер | `reparse_prop_parsed=0`, `reparse_rev_parsed=0` на всех 204 | CALL_SCAN; `experience_adapter_02._load_fenced` → `no_block` |
| Допуск | `admission` всегда `null` в persist | CALLS `persist.admission` |
| Сохранение | `ops_n=0` везде | CALLS / CALL_SCAN |
| Восстановление | M01/M02 A envelopes=0, C beliefs=0 | `METRICS.json` `m_checks` |

## Классификация A–F

### A. Модель не сформировала опыт
**Не подтверждено как единственная причина.** На proposal A/C опыт (урок + основания) присутствует в JSON/тексте. На части T06 модель явно отказывается от revision из‑за отсутствия `target_belief_id` (следствие нулевых prior admissions).

### B. Модель сформировала опыт текстом / near-JSON
**Подтверждено.** 24/24 A/C proposal: fenced JSON с полным набором имён `REQUIRED_PROPOSAL_FIELDS`. 35/39 критических AC-ходов без маркера содержат FT-эвристики (урок/применимость/fence).

### C. Инструкции недостаточны
**Подтверждено частично.**  
- Proposal `EXPERIENCE_INSTR` перечисляет поля, но **не даёт канонический пример** `MARKER\\n\`\`\`json\\n{...}\\n\`\`\`` и **не фиксирует типы** (`grounds`/`exceptions` = list[str]).  
- Revision: «верни EXPERIENCE_REVISION_JSON (kind, …)» **без enum** `REVISION_KINDS` и без порядка маркер→fence.  
- M01/M02 T13/T16: **нет** EXPERIENCE_INSTR (4+4 хода).  
- Побочный эффект: `"T06" in phase` включает revision-instr на `continuous_M0x-T06`.

### D. Парсер не распознал
**Подтверждено.** Regex требует `EXPERIENCE_*_JSON\\s*\`\`\`(?:json)?\\s*(\\{.*?\\})\\s*\`\`\``.  
- Proposal A/C: объект есть, маркера нет → `no_block`.  
- Revision AC: часто `\`\`\`json\\nEXPERIENCE_REVISION_JSON\\n{...}` (маркер **внутри** fence) → `no_block`.  
Контрфакт: если только prepend маркера к 24 proposal — всё равно 0 parsed (`grounds_must_be_string_list`×20, `exceptions_must_be_string_list`×4). Для 14 recoverable revision-объектов **0** `kind ∈ REVISION_KINDS`.

### E. Допуск отклонил
**Не достигнуто.** `admit_*` вызывается только при `parsed=true`; в LIVE таких случаев 0. Коды отказа admission в журнале отсутствуют.

### F. Ошибка сохранения
**Не достигнуто.** Persist/ops не получали accepted envelope/ops. Snapshot/restore machinery на границах выполнялась, но сохранять было нечего.

## Инструкции D01–D12 / M01–M02

| Срез | n | prop_instr | rev_instr | marker PROP | marker REV | parsed |
|---|---:|---:|---:|---:|---:|---:|
| D proposal A/C | 24 | 24 | 0 | 0 | 0 | 0 |
| D T06 A/C | 24 | 0 | 24 | 0 | 16 | 0 |
| M T13 A/C | 4 | 0 | 0 | 0 | 1 | 0 |
| M T16 A/C | 4 | 0 | 0 | 0 | 0 | 0 |
| M continuous_*T06 A/C | 4 | 0 | 4* | 0 | 3 | 0 |

\*instr из-за `"T06" in phase`, не из-за явного design для continuous.

## Расхождение 0 vs 27 revisions

См. `REVISION_COUNTER_RECONCILIATION.md`. Кратко: METRICS считает substring `EXPERIENCE_REVISION_JSON` в A/C (27); REPORT трактовал «нет durable path» как «0 emissions». Ни один из 27 не `parsed` / не admitted.

## LIVE vs OFFLINE fixtures

Fixtures (`scripted_reply`) **инжектируют** канонический MARKER+fence+контрактные kind/поля → offline suite проверяет parse→admit→persist→restore. Они **не** проверяют способность LIVE-модели эмитить этот формат. LIVE показал разрыв именно на эмиссии/распознавании.

## Минимальные варианты дальнейшего исследования (не реализовывать)

1. Offline reparse-аудит: tolerant extractor (маркер внутри fence; coerce string→list) **только как исследовательский счётчик**, без записи в Soul.  
2. Prompt-contract drill (fixture/offline): один канонический пример + enum kinds + типы list[str]; измерить parse rate на replay без нового LIVE GO.  
3. Независимая blind evaluation 90 S2 (уже запланировано) — отдельно от RCA формата.  
4. Метрики: развести `marker_substring_count` / `parsed_count` / `admitted_count` в будущих отчётах.

## Подтверждённые / неизвестные

**Подтверждено:** B (near-JSON опыт на proposal A/C); C (дыры контракта в prompt); D (regex/marker/types/kinds); E/F не вызваны; 27≠parsed; fixtures имитировали эмиссию.  
**Неизвестно без нового эксперимента:** прошёл бы admission/persist при каноническом LIVE-формате; достаточна ли одна правка prompt vs parser; влияние отсутствия `target_belief_id` на отказ от revision после успешного proposal.

## Ограничения

READ-ONLY; без LIVE/API/core/corpus/scoring/unblind/merge. Heuristic FT-метки не равны semantic proof. Контрфактные reparse — аналитика, не изменение run. Не утверждается превосходство/неспособность Soul хранить опыт при корректном входе.
