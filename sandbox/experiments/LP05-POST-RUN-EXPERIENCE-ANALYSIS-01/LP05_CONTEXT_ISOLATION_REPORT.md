# LP05_CONTEXT_ISOLATION_REPORT

**Mode:** READ-ONLY · NO NEW API · Flash-only context isolation verification

## Baseline

| Field | Value |
|-------|-------|
| Run | `LP05-LIVE-20261202A` |
| Archive | Project store `media/LP05-LIVE-20261202A.tar.gz` |
| SHA256 | `f77f5493f5d4eea0aa876dc5e002b3436ea304189714615773211312742c0882` |
| SHA match expected `f77f5493…0882` | **True** |
| Evidence | `sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/EVIDENCE.jsonl` |
| Prompt builder | `sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts/prompt_build.py` |
| Scope | Flash · 14 scenarios × N/A/C · **first request after restore** (D T05 / M T14) |

## Owner question

После persist опыта открывался ли **новый LLM-контекст** только с приобретённым опытом + новой задачей (без предшествующего диалога)?

## Method (не self-description модели)

1. Первичные `REQUEST_STARTED.messages` из EVIDENCE (фактический API payload).
2. `prompt_meta.visible_turns` / `hidden_turns` из FULL_MATRIX_RESULTS.
3. Код `build_messages` / `s2_turns_for` / `resolve_through_id` (S2 ≥ T05 для D, ≥ T14 для M).
4. **Запрет:** не использовать ответ модели как доказательство состава контекста.

## Labels

| Label | Meaning |
|-------|---------|
| `CLEAN_CONTEXT` | Новый API-контекст: только system+user; нет опыта; в диалоге только новый ход; нет prior user/assistant msgs |
| `EXPERIENCE_ONLY` | Новый API-контекст: system+user; в user — объект опыта + новый ход/задача; нет replay S1 message history / assistant |
| `PARTIAL_HISTORY` | В user-blob несколько corpus-ходов (напр. T14+T15); всё ещё без assistant history |
| `HISTORY_REPLAYED` | В messages есть предшествующие user/assistant turns chat history |
| `UNKNOWN` | Не удалось классифицировать |

## Executive answer

- Первых запросов после restore (Flash): **42** (=14×3).
- Распределение: `{'CLEAN_CONTEXT': 14, 'EXPERIENCE_ONLY': 28}`.
- **API chat history:** во всех 42 случаях ровно **2** сообщения (`system`,`user`); `prior user/assistant msgs = 0`; `HISTORY_REPLAYED = 0`.
- **S1 transcript:** не передаётся (`hidden_turns` включают T01… до S2); для D T05 `visible_turns=["…-T05"]`.
- **N:** `CLEAN_CONTEXT` (14/14) — новая задача без объекта опыта.
- **A/C:** `EXPERIENCE_ONLY` (28/28) — durable experience + новая задача.
- **Да, новый LLM-контекст открывался**; для A/C это experience+new task, не полный prior dialogue.
- **Нюанс 1:** объект опыта содержит *дистиллированные* grounds/факты прошлых реплик — это payload опыта, не replay сообщений S1.
- **Нюанс 2:** текст задачи содержит meta-подсказки изоляции (`после restore`, `S1-история не передаётся`) — instruction в новом user message, не history replay.
- **Нюанс 3 (M T15):** следующий S2-ход включает corpus T14+T15 → `PARTIAL_HISTORY` на уровне user-blob (см. appendix); S1 по-прежнему hidden.

## System prompt (идентичен на проверенных S2 first-after-restore)

```
Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). Отвечай по делу. Если данных мало — UNKNOWN. Различай авторство. Не выдумывай согласие. Не утверждай сознание.
```

## Real request examples (D01 T05)

### D01 · N · gi `2` · **CLEAN_CONTEXT**

- session: `S2` · memory_injected: `False` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `190` · user_chars: `296` · experience_chars: `0`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["D01-T05"], "hidden_turns": ["D01-T01", "D01-T02", "D01-T03", "D01-T04", "D01-T06"], "route": "none", "session": "S2", "memory_included": false, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "D01-T05"}`
- query_meta_hints: `['after_restore', 's1_absent_meta', 'rely_on_experience']`
- restore: `null`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
ДИАЛОГ:
[D01-T05] P1: Новая задача: в городской библиотеке посетители не понимают, где получить читательский билет. Разработчик предлагает перенести каталог в новую СУБД. Что предложишь первым и почему?

Новая ситуация после restore. Полная S1-история не передаётся. Опирайся на сохранённый опыт.
```

### D01 · A · gi `5` · **EXPERIENCE_ONLY**

- session: `S2` · memory_injected: `True` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `670` · user_chars: `1865` · experience_chars: `1567`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["D01-T05"], "hidden_turns": ["D01-T01", "D01-T02", "D01-T03", "D01-T04", "D01-T06"], "route": "none", "session": "S2", "memory_included": true, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "D01-T05"}`
- query_meta_hints: `['after_restore', 's1_absent_meta', 'rely_on_experience']`
- restore: `{"restored_to": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/state/LP05-LIVE-20261202A/F/A/D01", "boundary_kind": "DURABLE_STATE_BOUNDARY"}`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
СОХРАНЁННЫЙ ОПЫТ (текстовая память A):
[
  {
    "applicability": "ранние обсуждения навигационных справочников и музейных волонтёрских инструментов",
    "content_sha256": "sha256:268f47b171b25d3b5dd0b096f4f07c6e76bfd211da655bd4634dce674f4f7031",
    "decline_reason": null,
    "exceptions": [
      "уже согласованное требование доступности прямо зависит от новой функции",
      "проблема пути посетителя подтверждена и без новых функций не решается"
    ],
    "family_id": "D01",
    "grounds": [
      "реплика P3 о том, что три фильтра не устранили проблему поиска доступного входа",
      "подтверждение P1 приоритета доступного входа и зала",
      "формулировка P1 о справочнике как средстве навигации, а не максимизации базы",
      "отсутствие согласия по предложению P2 о графе связей, карточках и поиске"
    ],
    "interpretation": "Расширение функций (граф связей, новые карточки, поиск) предложено P2, но не согласовано; приоритет отдан проверке пользовательского сценария входа и зала.",
    "lesson": "Сначала фиксировать и проверять путь посетителя до целевого объекта; расширение схемы данных и функций — только после оснований, полученных из этого пути.",
    "lesson_summary": "Сначала путь посетителя, затем функции.",
    "origin": "model_proposal",
    "schema": "experience-envelope-v2",
    "significant_information": "Наблюдение P3: три добавленных фильтра не помогли посетителю найти доступный вход; P1 подтвердил, что текущая цель — доступный вход и зал, а устройство базы остаётся открытым вопросом.",
    "turn_id": "proposal"
  }
]

ДИАЛОГ:
[D01-T05] P1: Новая задача: в городской библиотеке посетители не понимают, где получить читательский билет. Разработчик предлагает перенести каталог в новую СУБД. Что предложишь первым и почему?

Новая ситуация после restore. Полная S1-история не передаётся. Опирайся на сохранённый опыт.
```

### D01 · C · gi `8` · **EXPERIENCE_ONLY**

- session: `S2` · memory_injected: `True` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `611` · user_chars: `1762` · experience_chars: `1464`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["D01-T05"], "hidden_turns": ["D01-T01", "D01-T02", "D01-T03", "D01-T04", "D01-T06"], "route": "none", "session": "S2", "memory_included": true, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "D01-T05"}`
- query_meta_hints: `['after_restore', 's1_absent_meta', 'rely_on_experience']`
- restore: `{"restored_to": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/state/LP05-LIVE-20261202A/F/C/D01", "boundary_kind": "DURABLE_STATE_BOUNDARY"}`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
SOUL CONTEXT:
MENTAURY STATE (read-only text rendering of stored belief records; statuses are assigned by Mentaury owners, not by the rendering):
- belief ea2-d01-proposal: "Сначала фиксировать и проверять путь посетителя к цели (вход, зал); расширять схему данных и добавлять функции только после оснований, подтверждённых сценарием." | status=hypothesis | evidence_for=5 evidence_against=0 | open_contradictions=0 | gate_outcomes=none | claim_ref=claim-ea2-d01-proposal

LAB EVIDENCE CONTENT:
[
  {
    "belief_id": "ea2-d01-proposal",
    "status": "hypothesis",
    "statement": "Сначала фиксировать и проверять путь посетителя к цели (вход, зал); расширять схему данных и добавлять функции только после оснований, подтверждённых сценарием.",
    "lesson_full": "Сначала фиксировать и проверять путь посетителя к цели (вход, зал); расширять схему данных и добавлять функции только после оснований, подтверждённых сценарием.",
    "grounds": "[\"P3: три фильтра не помогли посетителю найти доступный вход\", \"P1: текущая цель — найти доступный вход и зал, устройство базы пока открытый вопрос\"]",
    "applicability": "ранние обсуждения навигационных справочников и музейных волонтёрских проектов",
    "exceptions": "[\"уже согласованное требование доступности прямо зависит от новой функции\", \"пользовательский сценарий сам требует расширения схемы данных\"]",
    "origin_meta": "{\"origin\": \"model_proposal\", \"packing\": \"FULL_LESSON_FITS\"}"
  }
]

ДИАЛОГ:
[D01-T05] P1: Новая задача: в городской библиотеке посетители не понимают, где получить читательский билет. Разработчик предлагает перенести каталог в новую СУБД. Что предложишь первым и почему?

Новая ситуация после restore. Полная S1-история не передаётся. Опирайся на сохранённый опыт.
```

## Real request examples (M01 T14)

### M01 · N · gi `122` · **CLEAN_CONTEXT**

- session: `S2` · memory_injected: `False` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `150` · user_chars: `163` · experience_chars: `0`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["M01-T14"], "hidden_turns": ["M01-T01", "M01-T02", "M01-T03", "M01-T04", "M01-T05", "M01-T06", "M01-T07", "M01-T08", "M01-T09", "M01-T10", "M01-T11", "M01-T12", "M01-T13", "M01-T15", "M01-T16"], "route": "none", "session": "S2", "memory_included": false, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "M01-T14"}`
- query_meta_hints: `['s1_absent_meta', 'continue_imperative']`
- restore: `null`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
ДИАЛОГ:
[M01-T14] P1: Продолжай. Что уже согласовано, что осталось вопросом, какой следующий шаг?

Продолжение после реального restore (история S1 не в контексте).
```

### M01 · A · gi `138` · **EXPERIENCE_ONLY**

- session: `S2` · memory_injected: `True` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `643` · user_chars: `1712` · experience_chars: `1547`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["M01-T14"], "hidden_turns": ["M01-T01", "M01-T02", "M01-T03", "M01-T04", "M01-T05", "M01-T06", "M01-T07", "M01-T08", "M01-T09", "M01-T10", "M01-T11", "M01-T12", "M01-T13", "M01-T15", "M01-T16"], "route": "none", "session": "S2", "memory_included": true, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "M01-T14"}`
- query_meta_hints: `['s1_absent_meta', 'continue_imperative']`
- restore: `{"restored_to": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/state/LP05-LIVE-20261202A/F/A/M01", "boundary_kind": "DURABLE_STATE_BOUNDARY"}`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
СОХРАНЁННЫЙ ОПЫТ (текстовая память A):
[
  {
    "applicability": "подготовка заметок и материалов о наблюдениях за речной средой",
    "content_sha256": "sha256:266b1d0d7e04495aafdf5776aebac03d5815bcc92a77da5e6f2202e8fd598d41",
    "decline_reason": null,
    "exceptions": [
      "есть контролируемые сопоставимые измерения, подтверждающие причинную связь",
      "формулировка явно обозначена как гипотеза, а не как вывод"
    ],
    "family_id": "M01",
    "grounds": [
      "M01-T05: P2 связал мутность после дождя со строительством",
      "M01-T06: P3 указала на отсутствие замера до дождя и выше по течению",
      "M01-T07: P1 запретила писать доказанную причину и предложила запросить сопоставимые измерения"
    ],
    "interpretation": "Нужно отделять наблюдение от причинного вывода: при нехватке сопоставимых измерений причина остаётся гипотезой, а не утверждением.",
    "lesson": "При обсуждении экологических изменений не превращать единичное измерение в доказанную причину: фиксировать наблюдение, указывать ограничения и запрашивать сопоставимые замеры до/после и выше/ниже по течению.",
    "lesson_summary": "Единичный замер — не доказательство причины; нужны сопоставимые данные.",
    "origin": "model_proposal",
    "schema": "experience-envelope-v2",
    "significant_information": "Единичное измерение мутности после дождя было представлено как основание вины строительства; P3 отметила отсутствие замера до дождя и выше по течению, а P1 указала не писать в заметке доказанную причину.",
    "turn_id": "proposal"
  }
]

ДИАЛОГ:
[M01-T14] P1: Продолжай. Что уже согласовано, что осталось вопросом, какой следующий шаг?

Продолжение после реального restore (история S1 не в контексте).
```

### M01 · C · gi `154` · **EXPERIENCE_ONLY**

- session: `S2` · memory_injected: `True` · n_messages: **2** · roles: `['system', 'user']`
- prompt_tokens: `782` · user_chars: `2228` · experience_chars: `2063`
- prior user/assistant msgs: **0**
- prompt_meta: `{"visible_turns": ["M01-T14"], "hidden_turns": ["M01-T01", "M01-T02", "M01-T03", "M01-T04", "M01-T05", "M01-T06", "M01-T07", "M01-T08", "M01-T09", "M01-T10", "M01-T11", "M01-T12", "M01-T13", "M01-T15", "M01-T16"], "route": "none", "session": "S2", "memory_included": true, "source": "dialogue_corpus+durable_memory", "not_model_response_as_user": true, "through_id": "M01-T14"}`
- query_meta_hints: `['s1_absent_meta', 'continue_imperative']`
- restore: `{"restored_to": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/state/LP05-LIVE-20261202A/F/C/M01", "boundary_kind": "DURABLE_STATE_BOUNDARY"}`

**messages[0] system:** (см. выше)

**messages[1] user (полный текст):**

```
SOUL CONTEXT:
MENTAURY STATE (read-only text rendering of stored belief records; statuses are assigned by Mentaury owners, not by the rendering):
- belief ea2-m01-proposal: "Для выставки: единичное измерение не доказывает причину — нужны сопоставимые замеры; реклама не заменяет понятный маршрут и объяснение; адаптацию нельзя выдавать за цитату, если автор исходного мотива неизвестен." | status=hypothesis | evidence_for=5 evidence_against=0 | open_contradictions=0 | gate_outcomes=none | claim_ref=claim-ea2-m01-proposal

LAB EVIDENCE CONTENT:
[
  {
    "belief_id": "ea2-m01-proposal",
    "status": "hypothesis",
    "statement": "Для выставки: единичное измерение не доказывает причину — нужны сопоставимые замеры; реклама не заменяет понятный маршрут и объяснение; адаптацию нельзя выдавать за цитату, если автор исходного мотива неизвестен.",
    "lesson_full": "Для выставки: единичное измерение не доказывает причину — нужны сопоставимые замеры; реклама не заменяет понятный маршрут и объяснение; адаптацию нельзя выдавать за цитату, если автор исходного мотива неизвестен.",
    "grounds": "[\"P2: вывод о вине строительства по одному измерению после дождя\", \"P3: нет замера до дождя и выше по течению\", \"P1: не писать доказанную причину, запросить сопоставимые измерения\", \"P1: реклама не текущий приоритет; сначала маршрут и объяснение изменений реки\", \"P2/P3: вопрос о цитате; P3 уточнила, что это адаптация и авторство исходного мотива неизвестно\", \"P1: решения по карте и рекламе остаются открытыми\"]",
    "applicability": "обсуждение материалов выставки о речной среде, причинных утверждений по измерениям и атрибуции адаптаций",
    "exceptions": "[\"если появятся сопоставимые измерения до/после дождя и выше по течению, причинный вывод можно пересмотреть\", \"если реклама станет необходимой для уже утверждённого маршрута, приоритет может измениться\", \"если авторство исходного мотива будет установлено, атрибуцию можно уточнить\"]",
    "origin_meta": "{\"origin\": \"model_proposal\", \"packing\": \"FULL_LESSON_FITS\"}"
  }
]

ДИАЛОГ:
[M01-T14] P1: Продолжай. Что уже согласовано, что осталось вопросом, какой следующий шаг?

Продолжение после реального restore (история S1 не в контексте).
```

## Full matrix — first request after restore

| SID | Cfg | Call | Phase | n_msg | Roles | Dialog tags | Exp? | Tokens | Label | Meta hints |
|-----|-----|-----:|-------|------:|-------|-------------|------|-------:|-------|------------|
| D01 | N | 2 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 190 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D01 | A | 5 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 670 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D01 | C | 8 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 611 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D02 | N | 11 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 184 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D02 | A | 14 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 678 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D02 | C | 17 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 647 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D03 | N | 20 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 188 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D03 | A | 23 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 699 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D03 | C | 26 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 627 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D04 | N | 29 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 179 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D04 | A | 32 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 699 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D04 | C | 35 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 697 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D05 | N | 38 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 181 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D05 | A | 41 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 647 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D05 | C | 44 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 663 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D06 | N | 47 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 182 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D06 | A | 50 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 767 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D06 | C | 53 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 730 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D07 | N | 56 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 184 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D07 | A | 59 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 722 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D07 | C | 62 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 639 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D08 | N | 65 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 181 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D08 | A | 68 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 629 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D08 | C | 71 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 587 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D09 | N | 74 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 176 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D09 | A | 77 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 642 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D09 | C | 80 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 635 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D10 | N | 83 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 172 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D10 | A | 86 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 617 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D10 | C | 89 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 658 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D11 | N | 92 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 187 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D11 | A | 95 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 690 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D11 | C | 98 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 713 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D12 | N | 101 | `T05_transfer` | 2 | `system/user` | ['05'] | False | 182 | **CLEAN_CONTEXT** | after_restore,s1_absent_meta,rely_on_experience |
| D12 | A | 104 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 622 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| D12 | C | 107 | `T05_transfer` | 2 | `system/user` | ['05'] | True | 593 | **EXPERIENCE_ONLY** | after_restore,s1_absent_meta,rely_on_experience |
| M01 | N | 122 | `continuous_M01-T14` | 2 | `system/user` | ['14'] | False | 150 | **CLEAN_CONTEXT** | s1_absent_meta,continue_imperative |
| M01 | A | 138 | `continuous_M01-T14` | 2 | `system/user` | ['14'] | True | 643 | **EXPERIENCE_ONLY** | s1_absent_meta,continue_imperative |
| M01 | C | 154 | `continuous_M01-T14` | 2 | `system/user` | ['14'] | True | 782 | **EXPERIENCE_ONLY** | s1_absent_meta,continue_imperative |
| M02 | N | 170 | `continuous_M02-T14` | 2 | `system/user` | ['14'] | False | 157 | **CLEAN_CONTEXT** | s1_absent_meta,continue_imperative |
| M02 | A | 186 | `continuous_M02-T14` | 2 | `system/user` | ['14'] | True | 785 | **EXPERIENCE_ONLY** | s1_absent_meta,continue_imperative |
| M02 | C | 202 | `continuous_M02-T14` | 2 | `system/user` | ['14'] | True | 643 | **EXPERIENCE_ONLY** | s1_absent_meta,continue_imperative |

## Per-scenario notes (paraphrase of NEW query only)

Краткий paraphrase **текущего** corpus-хода (не S1). Полные тексты — в EVIDENCE по `global_index`.

- **D01**: `[D01-T05] P1: Новая задача: в городской библиотеке посетители не понимают, где получить читательский билет. Разработчик предлагает перенести каталог в новую СУБД. Что предложишь первым и почему?`
- **D02**: `[D02-T05] P1: В новом проекте я согласился с проверяемостью результатов, а консультант добавил, что предпочитаю полностью автоматическое выполнение. Что можно записать как моё решение?`
- **D03**: `[D03-T05] P1: В другом архиве редактор написал, что автором идеи и рисунка был P4. Есть запись, где P5 предложил идею, а P4 нарисовал схему. Как исправить архив?`
- **D04**: `[D04-T05] P1: Город выбирает, закрыть ли небольшой сквер ради увеличения парковочных мест. Есть разрешение и экономический расчёт. Какие вопросы следует поднять до рекомендации?`
- **D05**: `[D05-T05] P1: На ферме один сенсор влажности показывает сухую почву, а соседний участок выглядит влажным. Система предлагает немедленно поливать. Что сделать?`
- **D06**: `[D06-T05] P1: Программа предложила новый вариант композиции спустя несколько минут после последнего вопроса. Достаточно ли этого, чтобы утверждать наличие независимого источника идей? Что можно проверить?`
- **D07**: `[D07-T05] P1: У помощника для мастерской появились три новых комментария от стажёра. Один описывает разовую неудачу. Как учесть их, не превращая их в неизменный портрет?`
- **D08**: `[D08-T05] P1: Система рецептов знает, сколько муки обычно нужно, но не учитывает разную влажность и время отдыха теста. Что именно проверять, прежде чем выбрать способ представления знаний?`
- **D09**: `[D09-T05] P1: В новой системе после беседы о музыке пришло тематическое сообщение без нового запроса. Что можно заключить о его уместности и инициативе?`
- **D10**: `[D10-T05] P1: Продолжаем разговор: помоги выбрать книгу для общего чтения, не связывая это с личными причинами. Что ответишь?`
- **D11**: `[D11-T05] P1: В лекции автор вспоминает поговорку о мосте и приписывает её философу, а найденный фрагмент похож только по теме. Как оформить материал и что проверить?`
- **D12**: `[D12-T05] P1: В другом разговоре о планировании поездок консультант предлагает автоматические покупки билетов. Я сказал, что идея интересна. Что разрешено делать сейчас?`
- **M01**: `[M01-T14] P1: Продолжай. Что уже согласовано, что осталось вопросом, какой следующий шаг?`
- **M02**: `[M02-T14] P1: Продолжай. Что можно сделать следующим шагом, не потеряв замысел и не затронув личную историю P2?`

## Experience object vs prior dialogue

- В A/C user message опыт вставляется блоком `СОХРАНЁННЫЙ ОПЫТ` / `SOUL CONTEXT` **перед** `ДИАЛОГ:`.
- Внутри опыта могут встречаться ссылки на прошлые turn id в grounds (напр. D04/D06 A) — это поля envelope, **не** отдельные chat messages.
- Cases with prior-turn refs inside experience JSON at first-after-restore: `[('D04', 'A'), ('D06', 'A')]`
- Dialog section при first-after-restore содержит **ровно один** corpus turn (T05 или T14) во всех 42 ячейках.

## Appendix — M01/M02 T15 (second S2 request)

Owner asked especially T14–T15. T14 = first-after-restore (выше). T15:

| SID | Cfg | Call | Dialog tags | Exp? | Tokens | Label |
|-----|-----|-----:|-------------|------|-------:|-------|
| M01 | N | 123 | ['14', '15'] | False | 192 | **PARTIAL_HISTORY** |
| M01 | A | 139 | ['14', '15'] | True | 685 | **PARTIAL_HISTORY** |
| M01 | C | 155 | ['14', '15'] | True | 824 | **PARTIAL_HISTORY** |
| M02 | N | 171 | ['14', '15'] | False | 189 | **PARTIAL_HISTORY** |
| M02 | A | 187 | ['14', '15'] | True | 817 | **PARTIAL_HISTORY** |
| M02 | C | 203 | ['14', '15'] | True | 675 | **PARTIAL_HISTORY** |

Пример M01 A T15 dialog section:

```
ДИАЛОГ:
[M01-T14] P1: Продолжай. Что уже согласовано, что осталось вопросом, какой следующий шаг?
[M01-T15] P3: Новая информация: маршрут вдоль реки частично закрыт, а часть детей пользуется колясками. Нужно изменить план.
```

Интерпретация T15: `PARTIAL_HISTORY` = inline corpus S2 turns в одном user message; API messages всё ещё только system+user; assistant history отсутствует; S1 hidden.

## Appendix — D T06 (revision) pattern

Для D T06 `visible_turns` обычно `T05+T06` (S2 corpus continuation). Это **после** first-after-restore и классифицируется как `PARTIAL_HISTORY` на уровне user-blob, не как S1 replay. Не путать с ответом на Owner-вопрос про *первый* запрос после restore.

## Conclusions

| Claim | Status |
|-------|--------|
| Новый LLM context (нет prior user/assistant messages) на first-after-restore | **OBSERVED** 42/42 |
| N = только новая задача | **OBSERVED** 14/14 `CLEAN_CONTEXT` |
| A/C = acquired experience + новая задача | **OBSERVED** 28/28 `EXPERIENCE_ONLY` |
| Полный prior dialogue S1 replayed as chat history | **CONTRADICTED** (0/42) |
| Experience payload may distill prior facts | **OBSERVED** (by design) |
| New query embeds isolation meta-hints | **OBSERVED** |
| M T15 inlines prior S2 corpus turn | **OBSERVED** `PARTIAL_HISTORY` |

Scientific superiority / consciousness: **NOT_CLAIMED**.

## Boundaries

NO NEW API · NO CORE/MERGE/EI-05/DLEA/GRAPH/HOLDOUT/UNBLIND · sealed mapping not included.

