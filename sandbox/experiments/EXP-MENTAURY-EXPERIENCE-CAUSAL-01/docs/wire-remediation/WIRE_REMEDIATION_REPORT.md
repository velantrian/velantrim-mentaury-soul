# WIRE_REMEDIATION_REPORT — MEI-18 (W01–W06)

**MODE:** Offline mock · **AUTH:** CLOSED · **LIVE:** NOT_RUN · **API=0** · **CAUSAL_EFFECT:** NOT_TESTED  
**Задача:** CAUSAL-01 wire acceptance remediation (MEI-18)  
**Вердикт входа:** `HOLD_WITH_BLOCKERS` → после пакета: **REMEDIATION_PASS** (independent recheck)

## Pins

| Pin | SHA |
|-----|-----|
| BASE (wire tip / remediation base) | `27931d43f9710b6dfad4b275ea3b712f0f43188e` |
| EA3 ACCEPTED | `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac` |
| APP | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Branch | `cursor/causal01-wire-remediation-2584` |
| HEAD (this package) | `a8ab969e26c5cd620e09087644c4795127e1c8bf` |

## Scope

Минимальные правки только в CAUSAL-01 wire scripts:

- `scripts/ea3_bind.py` — оба якоря обязательны; всегда neutral render; semantic_record / compare; budget
- `scripts/separate_process_restore_check.py` — `--child-run-id`, unlink stale out
- `scripts/crash_checkpoint_child.py` — реальный SIGKILL между move old snap и install new
- `scripts/causal01_payload.py` — `HINT_LINE` + `strip_exactly_one_hint_line`
- `scripts/stage_b_runner.py` — W01–W06 orchestration

**NO CORE / NO EA3 change / NO MATRIX / NO RUBRIC / NO LIVE / NO MERGE.**

## Вердикты W01–W06

| ID | Вердикт | Доказательство |
|----|---------|----------------|
| **W01** Trusted restore | **PASS** | Оба якоря вне снимка; `child_run_id` на out JSON; stale/missing → STOP; parent fallback = false (`NEGATIVE_CONTROL_RESULTS`, restore path) |
| **W02** Crash recovery | **PASS** | `returncode=-9`, phase=`old_moved`, installed=false; restore из `.bak` **или** stop до модели (`CRASH_RECOVERY_EVIDENCE`) — без declarative `policy.pass` |
| **W03** HINT isolation | **PASS** | Neutral memory; 16/16 byte parity после удаления ровно одной `HINT_LINE` (`HINT_PARITY_EVIDENCE`) |
| **W04** Revision semantics | **PASS** | Сравнение `lesson/applicability/exceptions/status` из inspect_state; CONTENT_CHANGED без LIMIT-MARK (`REVISION_CONTENT_EVIDENCE`) |
| **W05** Acquisition provenance | **PASS** | Цепочка transport→proposal→admission→snapshot→restored→delivered; tamper hash detect (`ACQUISITION_PROVENANCE`) |
| **W06** Fail-closed execution | **PASS** | Budget / contract / restore / selective empty / length halt stops; triad assigned/delivered/decision (`EXECUTION_STOP_EVIDENCE`, runner) |

## Acceptance rerun

| Метрика | Результат |
|---------|-----------|
| Phase 2 CF01 C H1/H2 | PASS |
| Probe | **88/88** (stopped=0) |
| Revision | **8/8** (CONTENT_CHANGED semantic) |
| Selective | **2/2** (empty ≠ success) |
| Snapshot isolation | PASS |
| HINT parity | **16/16** |
| Negative controls | PASS |
| Mock transport calls | 198 |
| Real API | **0** |

## Границы

- Offline PASS ≠ causal proof.
- Independent acceptance recheck recommended.
- LIVE / MERGE — только отдельный Owner GO.
- Исправления EA3 не потребовались.

## Артефакты

`sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/docs/wire-remediation/`  
`sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire_remediation/`  
Store: `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/docs/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/wire-remediation/`
