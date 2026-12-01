# EXPERIENCE_FIDELITY

## Проблема LP03

P03-C сохранял только statement ≤240 с молчаливым усечением; grounds/applicability/exceptions не попадали в Soul; notes были богаче.

## Решение ADAPTER-02

| Элемент | Куда | Примечание |
|---|---|---|
| `lesson` ≤240 | Soul `claim.statement` | полный текст |
| `lesson` >240 | нужен `lesson_summary`≤240 как claim; полный lesson → evidence `lesson_full` | иначе **отказ**, не truncate |
| grounds / applicability / exceptions | Soul `evidence` + lab content ledger | ledger = lab companion |
| полный envelope | text memory `experience_notes.jsonl` | сопоставимо по смыслу |

## Ограничение контракта Soul

`claim.statement` жёстко ≤240 (bridge/PayloadAdmissionBudget). Не обходится. Полный текст длинного урока в самом statement **невозможен**; фиксируется как limitation, обходится только через evidence + lab content ledger (не выдаётся за изменение ядра).

## OFFLINE

Проверки 1, 2, 3, 4 — PASS.
