# J-017 — LIVE-PILOT-04 EXECUTION ACCEPTANCE FIX

- Дата UTC: 2026-12-01
- BASE: `da60bb4fdc6e3f5cd3730532be741678d6d88b7d`
- Acceptance: **9/9 PASS**
- LIVE CLI: Owner GO + HEAD/run_id/limits; simulation_only forbidden
- Isolation: runs/{mode}/{run_id}/{state,snapshots,journals,budget}
- Journals: full inputs/responses/proposals/admissions/transitions + retention
- Boundary: DURABLE_STATE_BOUNDARY + subprocess probe (not runner process restart claim)
- Blind pack: mapping removed; sealed key separate; full items
- LIVE counters: not rewritten by acceptance
- Exec route: FIXTURE_TRANSPORT 204/204; M01/M02 experience+revision OK; API 0
- LIVE_AUTHORIZATION: CLOSED
