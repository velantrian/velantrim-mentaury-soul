# PROMPT CONTRACT REPAIR — EXPERIENCE-INTERFACE-01

## Что ломалось в LIVE-PILOT-04

Источник: `pilot04_runner.system_prompt` / `EXPERIENCE_INSTR` @ execution HEAD  
`43c1d03d21f104edec52aefcda3c9bc3b931110f`.

| Дефект | Эффект |
|---|---|
| Нет канонического примера MARKER→fence | Модель часто отдавала bare fence или маркер внутри fence |
| Типы `grounds`/`exceptions` не указаны как array | 20+24 proposal near-JSON: string вместо list |
| Revision без enum kinds | LIVE kinds вне контракта (`scope_restriction`, …) |
| M T13/T16 без EXPERIENCE instr | Нет структурного предложения на checkpoint |
| `"T06" in phase` | побочный revision-instr на continuous T06 |

## Repair (sandbox module)

Файл: `scripts/experience_prompt_contract.py`  
Функция: `system_prompt_repaired(config, phase)`

Включает:

- точное размещение маркера снаружи fence;
- канонический JSON example;
- явные типы полей;
- allowed revision kinds;
- no-experience / insufficient evidence;
- missing revision target → `UNKNOWN` + `no_change`;
- запрет фабрикации опыта.

### Покрытие фаз

| Config | Phase | Proposal contract | Revision contract |
|---|---|---|---|
| A/C | `proposal_*` | да | нет |
| A/C | `T06_revision` | нет | да |
| A/C | `continuous_*-T06` | нет | да (явный суффикс, не голый substring) |
| A/C | `continuous_*-T13` | да | нет |
| A/C | `continuous_*-T16` | да | нет |
| N | любые | нет | нет |

A и C получают **идентичный** experience-блок (сопоставимость входа).

## Что не сделано намеренно

- `pilot04_runner.py` **не изменён** (исторический LIVE путь сохранён).  
- Нет LIVE применения нового prompt.  
- Нет принуждения создавать опыт без оснований.

## Применение в будущем

Только после отдельного Owner GO / нового experiment auth: подключить `system_prompt_repaired` вместо legacy `system_prompt`.
