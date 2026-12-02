# OFFLINE_PREFLIGHT_REPORT — CAUSAL-01 Stage A.1

**Result:** 20/20 PASS · 0/20 FAIL

AUTHORIZATION_STATUS: `CLOSED` · LIVE_STATUS: `NOT_RUN` · CAUSAL_EFFECT: `NOT_TESTED`

Corrections: P0-01 / P0-02 / P0-03. Offline PASS ≠ causal proof.

| ID | Status | Observed (short) |
|----|--------|------------------|
| T01 | **PASS** | `{"model": "deepseek-flash", "params": {"thinking": {"type": "enabled"}, "reasoning_effort": "high", "temperature": 0, "stream": false, "m…` |
| T02 | **PASS** | `{"n": 4}` |
| T03 | **PASS** | `{"n_families": 4}` |
| T04 | **PASS** | `{"A_path": "EI04_DURABLE", "C_path": "EI04_DURABLE", "A_persisted": true, "C_persisted": true, "C_soul_proof": true, "A_notes_proof": tru…` |
| T05 | **PASS** | `{"A_restore": {"restored_to": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ei04_pr…` |
| T04b_MOCK_LABELED | **PASS** | `{"path_kind": "MOCK_JSON_FILE", "path": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offli…` |
| T06 | **PASS** | `{"roles": ["system", "user"], "n": 2}` |
| T07 | **PASS** | `{"main_forbidden_hint": false}` |
| T08 | **PASS** | `{"checked": "full API messages JSON (system+user+nested experience)", "A_hits": [], "C_hits": [], "N_hits": [], "A_chars": 1853, "C_chars…` |
| T09 | **PASS** | `{"swap_mode": "full_object_replacement", "task_identical": true, "memory_changed": true, "mixed_fields": false}` |
| T10 | **PASS** | `{"N_has_memory_marker": false}` |
| T11 | **PASS** | `{"irr_domain": "UI accessibility", "family_domain": "складская комплектация заказов"}` |
| T12 | **PASS** | `{"same_system": true, "same_probe": true, "A_marker": true, "C_marker": true, "representations_differ": true, "same_source_proposal_lesso…` |
| T13 | **PASS** | `{"exceptions": ["подтверждённый внешний дедлайн единичного заказа, ломающий партийный стол"]}` |
| T14 | **PASS** | `{"rev_kind": "limit_applicability"}` |
| T15 | **PASS** | `{"keys": ["experience_memory_meta", "revision"]}` |
| T16 | **PASS** | `{"available": ["relevant", "irrelevant", "stale", "revised", "with_exceptions"], "retrieved": ["relevant"], "transmitted": 1, "limitation…` |
| T17 | **PASS** | `{"missing": []}` |
| T18 | **PASS** | `{"has_disallowed_section": true}` |
| T19 | **PASS** | `{"pointer": true, "sealed_expected_path": "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/off…` |
| T20 | **PASS** | `{"real_api_calls": 0, "authorization_status": "CLOSED", "transport": "offline_ei04_durable+mock_json", "live_status": "NOT_RUN"}` |

## Path separation
- `MOCK_JSON_FILE` — labeled mock only; **not** Soul proof
- `EI04_DURABLE` A — NotesExperienceStore + admission
- `EI04_DURABLE` C — Soul admission + lab evidence + memory_block SOUL CONTEXT

## Examples
`offline/PREFLIGHT_MESSAGE_EXAMPLES.json`

