# AUTHORIZATION_REGRESSION_RESULTS

## P0 retries bug

**Before (EI-03):** `int(auth.get("retries") or -1) != 0` → `retries=0` rejected (`int(0 or -1) == -1`).

**After (EI-04):** `_require_exact_int(auth, "retries", expected=0)`.

| Case | Result |
|------|--------|
| retries=0 | ✅ accepted (T11) |
| missing retries | ❌ exact reason (T12) |
| retries=1 | ❌ (T12) |
| retries=False | ❌ (T12) |
| budget NaN | ❌ (T12) |
| call ceiling | ❌ independent reason (T13) |
| token ceiling | ❌ (T14) |
| USD ceiling | ❌ (T15) |
| expired | ❌ (T16) |
| model not allow-listed | ❌ (T16) |
| fixture creds + network | ❌ (T17) |
| CLI run_id ≠ auth run_id | ❌ |
| application baseline checkout HEAD | verified vs pin |
| corpus archive SHA in CORPUS_MANIFEST | verified |
| scoring rubric + evaluation criteria SHA | verified on disk |

LIVE template: `auth_templates/LIVE_AUTHORIZATION_CLOSED.json` (`owner_go=false`).
