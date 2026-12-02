# RESEARCH_HANDOFF — LIVE-PILOT-05 LP05-LIVE-20261202A

## Status

PARTIAL_STOP · exploratory · scientific validation NOT_CLAIMED

## What completed

- Flash (`deepseek-flash`): full N/A/C matrix **204/204**
- Pro (`deepseek-v4-pro`): partial (**17** successful calls) then STOP on truncated completion (`finish_reason=length`) under smoke-contract `max_tokens=8192`
- Experience chain exercised on completed cells; rejects/insufficient grounds remain valid observations where present
- Blind pack generated; sealed mapping stored **outside GitHub**
- Portable archive with SHA256SUMS published to Project store media

## What did not complete

- Remaining Pro calls (~186) not executed (retries=0; fail-closed)
- Full 408 completion not achieved under current max_tokens contract

## Pointers

- Evidence/run: `offline/live_runs/LP05-LIVE-20261202A/`
- Summary: `offline/LIVE_PARTIAL_SUMMARY.json`
- Archive: Project store `media/LP05-LIVE-20261202A.tar.gz`
- Journal: `sandbox/journal/J-030_LIVE_PILOT_05_REAL_LIVE.md`

## Next (requires new Owner GO if params change)

Any continuation with higher `max_tokens` / remaining Pro matrix is a **new authorization**, not automatic resume.
