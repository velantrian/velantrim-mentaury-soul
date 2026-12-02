# OFFLINE_PREFLIGHT_REPORT — CAUSAL-01 Stage A

**Result:** 20/20 PASS · 0/20 FAIL

AUTHORIZATION_STATUS: `CLOSED` · LIVE_STATUS: `NOT_RUN` · CAUSAL_EFFECT: `NOT_TESTED`

Offline PASS ≠ causal proof.

| ID | Status | Observed (short) |
|----|--------|------------------|
| T01 | **PASS** | `{"model": "deepseek-flash", "params": {"thinking": {"type": "enabled"}, "reasoning_effort": "high", "temperature": 0,…` |
| T02 | **PASS** | `{"families": ["CF01", "CF02", "CF03", "CF04"]}` |
| T03 | **PASS** | `{"n_families": 4}` |
| T04 | **PASS** | `{"n": 8, "paths": ["offline/preflight_state/CF01/H1/experience.json", "offline/preflight_state/CF01/H2/experience.jso…` |
| T05 | **PASS** | `{"n_restored": 8}` |
| T06 | **PASS** | `{"n_msgs_C": 2, "roles": ["system", "user"]}` |
| T07 | **PASS** | `{"main_has_forbidden_hint": false}` |
| T08 | **PASS** | `{"task_excerpt": "\nНовая смена на том же складе: нужно отгрузить 12 небольших заказов одному маршруту курьера за час…` |
| T09 | **PASS** | `{"from": "CF01-H1", "to": "CF01-H2"}` |
| T10 | **PASS** | `{"N_chars": 174}` |
| T11 | **PASS** | `{"irrelevant_domain": "UI accessibility", "family_domain": "складская комплектация заказов"}` |
| T12 | **PASS** | `{"system_identical": true}` |
| T13 | **PASS** | `{"inapplicability": ["подтверждённый внешний дедлайн единичного заказа, ломающий партийный стол"]}` |
| T14 | **PASS** | `{"rev": {"kind": "limit_applicability", "target": "CF01-H1", "new_exceptions": ["подтверждён внешний дедлайн единично…` |
| T15 | **PASS** | `{"keys": ["schema", "family_id", "history_id", "observation_digest", "lesson", "lesson_direction_for_offline_oracle_t…` |
| T16 | **PASS** | `{"available": ["relevant", "irrelevant", "stale", "revised", "with_exceptions"], "retrieved": ["relevant"], "transmit…` |
| T17 | **PASS** | `{"missing": []}` |
| T18 | **PASS** | `{"rubric_chars": 1017}` |
| T19 | **PASS** | `{"pointer": true, "bad": []}` |
| T20 | **PASS** | `{"real_api_calls": 0, "authorization_status": "CLOSED", "transport": "offline_mock_only"}` |

## Message examples
See `offline/PREFLIGHT_MESSAGE_EXAMPLES.json` (N / C no-hint / C hint / IRRELEVANT).

## EI-04 route
Stage A uses local clean-context builder compatible with LP05 isolation lessons; full LIVE will reuse EXPERIENCE-INTERFACE-04 transport under new Owner GO.

