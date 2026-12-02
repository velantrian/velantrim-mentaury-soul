# AUTHORIZATION_GATE_RESULTS

## Status

**LIVE_AUTHORIZATION = CLOSED**  
**PREVIOUS_OWNER_GO = CONSUMED**  
**EXPERIMENT_STATUS = NOT_RUN**

Template: `auth_templates/LIVE_AUTHORIZATION_CLOSED.json`  
Gates: `scripts/auth_gates.py` · entry: `scripts/lp05_entry.py`

## Verified fail-closed (offline)

| Gate | Result |
|------|--------|
| authorization_class ≠ REAL_LIVE for LIVE | FAIL closed |
| owner_go ≠ true | FAIL closed |
| live_authorization not OPEN/AUTHORIZED | FAIL closed |
| experiment_id ≠ LIVE-PILOT-05 | FAIL closed |
| exact HEAD mismatch | FAIL closed |
| expired expires_at | FAIL closed |
| invalid / unsafe run_id | FAIL closed |
| model allow-list | deepseek-flash, deepseek-v4-pro (docs; reconfirm before GO) |
| application_baseline pin | a8c41f83… |
| corpus SHA256 | 138dd01c… |
| evaluation_criteria_frozen | required |
| synthetic_data_only | required |
| retries ≠ 0 | FAIL closed |
| ceilings > proposed (408 / 5e6 / $15) | FAIL closed |
| pre-transport call/token/USD reserve | FAIL closed before transport |
| fixture credentials for LIVE | FAIL closed |
| FIXTURE transport | may proceed without REAL_LIVE |

## Proposed ceilings (NOT authorization)

408 calls · 5_000_000 tokens · 15 USD.

## Model pricing

Публичная документация DeepSeek — **перепроверить** перед Owner GO. В этом пакете API availability **не** тестировалась.
