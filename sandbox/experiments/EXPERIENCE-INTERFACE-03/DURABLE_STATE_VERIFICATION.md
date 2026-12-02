# DURABLE_STATE_VERIFICATION

## Метод

1. Persist через реальные stores (A notes / C Soul+ledger).
2. `cfg.close()` → `readback_*` reopen.
3. `snapshot_cell` (content SHA256).
4. Wipe state → `restore_cell`.
5. `memory_block` из восстановленного состояния → injection в user_text.
6. Revision только против `find_belief` / envelopes из state.

## Результаты (fixture matrix)

См. `METRICS.json` и `RUN_META.json` → `durable_persistence_counts`.

Клетки после acceptance matrix (`LP05-ACCEPT-408`):

| Cell | proposal.persisted | proposal.restored | revision_applied |
|------|-------------------:|------------------:|-----------------:|
| F-N / P-N | 0 | 0 | 0 |
| F-A / P-A | 7 | 7 | 5 |
| F-C / P-C | 6 | 6 | 3 |

Источник: `METRICS.json`.

## Изоляция

Путь state: `offline/matrix_runs/<run_id>/state/<run_id>/<model>/<config>/<seq_id>/`

F-C/D01 ≠ P-C/D01 (acceptance 15).

## Ограничение

Fixture persistence ≠ real-model conformance.
