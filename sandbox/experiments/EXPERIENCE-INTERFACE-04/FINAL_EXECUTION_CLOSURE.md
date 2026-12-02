# EXPERIENCE-INTERFACE-04 — Final Execution Path Closure

Режим: **BOUNDED OFFLINE**. External API = **0**.

## Вердикт

**READY_FOR_INDEPENDENT_ACCEPTANCE**

- Engineering readiness: **22/22**
- Fixture matrix: **408/408**
- Scientific validation: **NOT_TESTED**
- LIVE_AUTHORIZATION = **CLOSED**
- PREVIOUS_OWNER_GO = **CONSUMED**
- EXPERIMENT_STATUS = **NOT_RUN**

## BASE / HEAD

| Поле | Значение |
|------|----------|
| BASE | `8ad90e9109086e175adce72c2787db2c10c8b030` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` (checkout verified) |
| Previous | EXPERIENCE-INTERFACE-03 |

## Findings → resolved

| ID | До | После |
|----|----|-------|
| P0 transport | `lp05_entry` code 3 после REAL_LIVE; `scripted_reply` вне transport | Shared `orchestrator` + `InjectedTransport` / blocked `NetworkLiveTransport`; LIVE entry `--transport injected_authorized` |
| P0 model input | reply до построения input; memory flag ≠ payload | `prompt_build.build_messages` → auth/budget → transport → parse; dialogue ≠ model output |
| P1 S2 continuity | memory только на restore boundary | memory на D T05/T06 и M T14–T16 |
| P0 auth retries | `int(retries or -1)` отвергает 0 | explicit int validation; missing/nonzero/bool/NaN rejected |
| P0 budget | не связано с transport | pre-call gate calls/tokens/USD |
| P1 revision | find belief ≠ semantic verify | before/after `revision_verify`; A rejects UNKNOWN |

## Entry

```bash
python3 scripts/lp05_entry.py --transport injected_authorized --run-id LP05-…
python3 scripts/lp05_entry.py --transport fixture
python3 scripts/lp05_entry.py --transport real_live   # network blocked offline
```
