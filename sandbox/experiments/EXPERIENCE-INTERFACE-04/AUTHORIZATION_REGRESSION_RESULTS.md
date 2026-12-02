# Authorization / budget / identity regressions

| Check | Result |
|-------|--------|
| retries=0 accepted | PASS (T11) |
| missing / nonzero / bool retries | FAIL-closed (T12) |
| NaN budget | FAIL-closed (T12) |
| call ceiling 408 | PASS (T13) |
| token ceiling via conservative reserve | PASS (T14) |
| USD ceiling via tariff reserve | PASS (T15) |
| expiry / model allow-list | PASS (T16) |
| fixture credentials ≠ network | PASS (T17) |
| duplicate run_id / no rmtree | PASS (R_P0_03) |
| Owner GO single-use | PASS (R_P0_03) |
| ceilings 408 / 5M / $15 ≠ authorization | documented; auth still needs Owner GO + REAL_LIVE |

LIVE_AUTHORIZATION remains **CLOSED** in this package.
