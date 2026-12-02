# REVISION_INTEGRITY_REPORT

## До (EI-02)

- Revision admission получал fabricated belief dict с `belief_id=target`.
- `revision_applied` мог инкрементироваться без Soul op execution.
- Missing target не fail-closed против реального state.

## После (EI-03)

1. Target только из `cfg.snapshot()` / `find_belief`.
2. Проверки: exists · belongs to cell (`ea2-{seq}-…`) · admit_revision · ops executed · reopen readback.
3. `revision_applied` = (operations_succeeded == operations_generated) ∧ belief found on readback.
4. Generated ops ≠ executed ≠ revision_applied (counters separate).
5. Missing / wrong / unauthorized target → rejection, no persist claim.

## Fixture coverage

- Authorized revision (canonical `limit_applicability`) when prior persist exists.
- Missing target (`UNKNOWN` / wrong cell).
- Invalid kind / format buckets.

## Evidence

Unit: acceptance `09_actual_revision_target_resolution`.
Matrix: `10`/`11`/`12` + `METRICS.json`.
