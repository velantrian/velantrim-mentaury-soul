# EXPERIENCE-INTERFACE-02 REPORT

MODE: OFFLINE DEVELOPMENT · `EXPERIMENT_STATUS=NOT_RUN` · `LIVE_AUTHORIZATION=CLOSED`

## Baseline

| Item | Full SHA |
|---|---|
| BASE | `6a06c299a9010f3e156fbd31858929dd33ec5eee` |
| Branch | `cursor/experience-interface-02-2584` |

## Independent review fixes

| ID | Fix |
|---|---|
| **F01** | Exact routing: M T13→proposal; M T16→revision; continuous T06→none; D `T06_revision`→revision. No broad `"T06" in phase`. |
| **F02** | Separate experimental runner `scripts/ei02_runner.py` (LP04 runner untouched). |
| **F03** | `RUN_META.json` written before `SHA256SUMS`; verify zero mismatches. |
| **F04** | Repo-relative `paths.py` + `MENTAURY_SOUL_REPO` / `EI02_CORPUS_DIR` / `OBSLAB_ROOT` env. |
| **F05** | Split metrics: marker / extracted / schema / admission attempted|accepted / persisted / restored / revision_applied. |

## Offline acceptance

- **26/26 PASS** (0 FAIL, 0 NOT_TESTED in this run with lab env).
- External API calls: **0**.
- Fixture suite 204/204 complete; fixture PASS ≠ real-model success.

## LIVE-PILOT-05 prep

Protocol/matrix/budget/auth template prepared under this package + `LIVE-PILOT-05/` stub.  
Owner GO **not** activated. Previous GO **CONSUMED**.

## Model identifiers (docs-resolved, no LIVE)

| Condition | Provider model id | Source |
|---|---|---|
| F | `deepseek-flash` | LP04 verified + DeepSeek docs |
| P | `deepseek-v4-pro` | DeepSeek Models & Pricing docs (2026); availability/routing must be reconfirmed before Owner GO |

## Architectural neutrality

Preserved. No provider-specific experience semantics. Admission not weakened. Historical evidence unchanged.

## Verdict

See final section of this package: **READY_FOR_INDEPENDENT_ACCEPTANCE** (offline preflight). LIVE execution remains blocked until new Owner GO.
