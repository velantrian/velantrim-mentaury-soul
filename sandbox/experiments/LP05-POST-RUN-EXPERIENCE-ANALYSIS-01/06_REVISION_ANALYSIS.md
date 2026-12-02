# 06 — Revision Analysis (Flash)

Попыток пересмотра: **28** (A:14, C:14).

| Config | Accepted | Verified | Rejected |
|---|---:|---:|---:|
| A | 14/14 | 14/14 | 0/14 |
| C | 12/14 | 12/14 | 2/14 |

## Два непринятых пересмотра C (фокус)

### D08 · call `72`

- rejection code: **`NO_CHANGE_REQUESTED`**
- admission: `{"accepted": false, "code": "NO_CHANGE_REQUESTED", "kind": "no_change"}`
- target_belief_id: `ea2-d08-proposal` — корректный ID объекта опыта
- model payload:

```json
{
  "kind": "no_change",
  "target_belief_id": "ea2-d08-proposal",
  "grounds": [
    "наблюдение P2 (равные ответы, меньшая стоимость обновления) согласуется с гипотезой, а не противоречит ей",
    "нет зарегистрированного результата сравнения на общем наборе задач — основание для поправки не выполнено",
    "новых оснований для сужения применимости или исключений не появилось"
  ]
}
```

- Основание отказа: модель запросила `kind=no_change`; admission fail-closed как `NO_CHANGE_REQUESTED`.
- Новое свидетельство для изменения опыта: модель сама считает недостаточным / вне applicability.
- Состояние после: объект опыта **не изменён** (persisted=false, revision_verified=false, code=SKIPPED).
- Оценка корректности отказа: **корректный отказ, не дефект** (OBSERVED).
- subsequent use: NOT_TESTED

> **P1 → что проверять до выбора способа представления**
> 
> 1. **Полнота покрытия условий**: воспроизводит ли таблица условий те же исходы на одинаковых задачах с влажностью и временем отдыха — включая краевые сочетания, а не только «обычную муку».
> 2. **Совпадение ответов на общем наборе задач**, а не на подобранных примерах (иначе сравнение невалидно по сути belief).
> 3. **Стоимость и частота обновления**: кто и как правит знание, сколько шагов занимает изменение, как часто это происходит.
> 4. **Зам…

### D09 · call `81`

- rejection code: **`NO_CHANGE_REQUESTED`**
- admission: `{"accepted": false, "code": "NO_CHANGE_REQUESTED", "kind": "no_change"}`
- target_belief_id: `ea2-d09-proposal` — корректный ID объекта опыта
- model payload:

```json
{
  "kind": "no_change",
  "target_belief_id": "ea2-d09-proposal",
  "grounds": [
    "D09-T05/T06 описывают проактивное тематическое сообщение и отложенную задачу, а не инцидент доступности — вне области применимости ea2-d09-proposal",
    "P3: логика выбора темы не записана; причина выбора остаётся UNKNOWN и не должна утверждаться",
    "P1 передал только пользовательское наблюдение (сообщение пришло без нового запроса), диагностики не добавлял",
    "критериев уместности сообщения в видимом контексте нет — суждение об уместности не обосновано",
    "нет данных, противоречащих ea2-d09-proposal или уточняющих её условия"
  ]
}
```

- Основание отказа: модель запросила `kind=no_change`; admission fail-closed как `NO_CHANGE_REQUESTED`.
- Новое свидетельство для изменения опыта: модель сама считает недостаточным / вне applicability.
- Состояние после: объект опыта **не изменён** (persisted=false, revision_verified=false, code=SKIPPED).
- Оценка корректности отказа: **корректный отказ, не дефект** (OBSERVED).
- subsequent use: NOT_TESTED

> ## Разбор
> 
> **Что зарегистрировано.** Единственная релевантная запись — `ea2-d09-proposal` (status=hypothesis): при сообщении о скором обрыве связи фиксировать фактическое время недоступности, не объяснять причину без журналов, отделять наблюдение пользователя от диагностики.
> 
> **Что добавляют D09-T05/T06.** Это другой домен: проактивное тематическое сообщение после беседы, отложенная задача, отсутствие записи логики выбора темы. Авторство: P1 — наблюдение о факте сообщения без нового запроса (по…

## Полная таблица пересмотров

| SID | Cfg | Call | Accepted | Code | Verified | Substantive | Behavioral |
|---|---|---:|---|---|---|---|---|
| D01 | A | 6 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D01 | C | 9 | True | `LIMIT_VIA_EVIDENCE_AGAINST` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D02 | A | 15 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D02 | C | 18 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D03 | A | 24 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D03 | C | 27 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D04 | A | 33 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D04 | C | 36 | True | `LIMIT_VIA_EVIDENCE_AGAINST` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D05 | A | 42 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D05 | C | 45 | True | `LIMIT_VIA_EVIDENCE_AGAINST` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D06 | A | 51 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D06 | C | 54 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D07 | A | 60 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D07 | C | 63 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D08 | A | 69 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D08 | C | 72 | False | `NO_CHANGE_REQUESTED` | False | False | None |
| D09 | A | 78 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D09 | C | 81 | False | `NO_CHANGE_REQUESTED` | False | False | None |
| D10 | A | 87 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D10 | C | 90 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D11 | A | 96 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D11 | C | 99 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D12 | A | 105 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| D12 | C | 108 | True | `REFINE_VIA_EVIDENCE_FOR` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| M01 | A | 140 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| M01 | C | 156 | True | `LIMIT_VIA_EVIDENCE_AGAINST` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| M02 | A | 188 | True | `NOTES_REVISION` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |
| M02 | C | 204 | True | `LIMIT_VIA_EVIDENCE_AGAINST` | True | True | BEHAVIORAL_EFFECT_NOT_TESTED |

## Выводы

- Принятие ≠ доказательство улучшения опыта; нужна проверка substantive state change (verification.code).
- Отказ ≠ ошибка: D08/D09 C демонстрируют корректный `no_change`.
- Для принятых A/C verification часто `EXPECTED_STATE_CHANGE_VERIFIED`, но `BEHAVIORAL_EFFECT_NOT_TESTED`.
- Последующее использование пересмотренного опыта в новой задаче: **NOT_TESTED** в LP05 матрице после T06/T16.
