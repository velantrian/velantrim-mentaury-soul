# 02 — Evidence Verification

## Archive

| Check | Result |
|-------|--------|
| Path | `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media/LP05-LIVE-20261202A.tar.gz` |
| SHA256 | `f77f5493f5d4eea0aa876dc5e002b3436ea304189714615773211312742c0882` |
| Expected | `f77f5493f5d4eea0aa876dc5e002b3436ea304189714615773211312742c0882` |
| Match | **True** |
| Portable twin | `sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/portable_archives/LP05-LIVE-20261202A.tar.gz` (same SHA) |

## Internal SHA256SUMS (archive)

| File | OK |
|------|----|
| `EVIDENCE.jsonl` | True |
| `FULL_MATRIX_RESULTS.json` | True |
| `METRICS.json` | True |
| `RUN_RESERVED.json` | True |
| `SPEED_METRICS.json` | True |

Live run dir bit-identical to archive for `EVIDENCE.jsonl` / `FULL_MATRIX_RESULTS.json` / `METRICS.json`: **YES**.

## Call accounting

| Metric | Value | Notes |
|--------|------:|-------|
| REQUEST_STARTED | 222 | |
| RESPONSE_RECEIVED | 222 | |
| External API calls | 222 | matches journal |
| finish_reason=stop | 221 | full-success rows |
| finish_reason=length | 1 | truncated then LIVE_STOP |
| LIVE_STOP events | 1 | |
| Flash rows | 204 / 204 | **COMPLETE** |
| Pro rows | 17 | PARTIAL |
| Raw responses present | 222/222 RESPONSE_RECEIVED | |
| Messages present | 222/222 REQUEST_STARTED | |
| Admission proposal events | 32 | |
| Admission revision events | 31 | |

## Truncated Pro call (preserved, not resumed)

| Field | Value |
|-------|-------|
| global_index | 222 |
| model | P (`deepseek-v4-pro`) |
| config | C |
| sequence_id | D02 |
| phase | T06_revision |
| finish_reason | `length` |
| prompt_tokens | 977 |
| completion_tokens | 8192 |
| reasoning_tokens | 8192 |
| cached_prompt_tokens | 384 |
| total_tokens | 9169 |
| actual_cost USD (peak formula) | ≈ **$0.03325** (miss=593·$1.32 + hit=384·$0.044 + out=8192·$3.96 per 1M); учтён в run aggregate |
| Matrix live_stop row | sparse marker (`live_stop=true`); полные usage — в EVIDENCE RESPONSE_RECEIVED |

После truncate — `LIVE_STOP` (retries=0). **Новых API-вызовов в ANALYSIS-01 не выполнялось.** Токены/стоимость оборванного вызова сохранены в EVIDENCE/FULL_MATRIX_RESULTS.

## RUN_RESERVED

```json
{
  "run_id": "LP05-LIVE-20261202A",
  "reserved_at": "2026-12-02T09:50:14Z",
  "owner_go_consumed_for_this_run": true,
  "authorization_class": "REAL_LIVE",
  "expected_commit": "bf149a5255fd2a86cbaf4bf914dcb3d27c128e7e",
  "transport": "network_live",
  "mode": "LIVE"
}
```

## Integrity posture

- Оригинальные доказательства **не изменялись**.
- Анализ читает live_runs + verified archive.
- Sealed blind mapping **не включён** в этот пакет и не публикуется.
