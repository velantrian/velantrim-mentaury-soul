# REVISION_CAPABILITY

## Проблема LP03

После контрпримеров модель уточняла ответ, но Soul state P03-C не менялся (0/12).

## Решение ADAPTER-02

Модель может предложить `EXPERIENCE_REVISION_JSON`:

- `refine` → evidence-for annotation (statement claim не переписывается in-place)
- `limit_applicability` → evidence-against с новыми границами
- `contradict` / `refute` → evidence-against + `contradiction`
- `no_change` → отказ без записи

Связь с `target_belief_id` и grounds обязательна.

## Terminal

`supported` / `contradicted` / `superseded` → `TERMINAL_STATE_NO_RECONSIDERATION` (не обходим).

## OFFLINE

Проверки 5, 6, 7, 12 — PASS.
