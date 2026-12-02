# J-034 — CAUSAL-01 Stage B.1 Execution Integrity Remediation

**MODE:** Offline only · **AUTH:** CLOSED · **LIVE:** NOT_RUN · **CAUSAL_EFFECT:** NOT_TESTED · **API=0**

## BASE

- Tip: `8d588133d48597c2580aca00eecc9902288738b8`
- Seal: `a9306b2975ef47484ce5c8ad5de28ab39d8eb049`
- App: `a8c41f83697fb281c051012260319b921cf2bde8`

## Reproduction → Fix

All 4 BASE defects reproduced, then remediated (transport injectability, H1/H2 isolation, honest revision content, FIXED_REP single proposal).

## Results

| Item | Result |
|------|--------|
| Regressions | 32/32 |
| Probe | 88/88 |
| Snapshot isolation | True |
| FIXED_REP shared hash | True |
| Payload audit | True |
| Revision CONTENT_CHANGED | 8/8 |
| BLOCKED_BY_ADAPTER | 0/8 |

## Archive

`EXP-MENTAURY-EXPERIENCE-CAUSAL-01-STAGE-B1.tar.gz` (sidecar `ARCHIVE_SHA256_STAGE_B1.txt`)

## Archive SHA256

`09ef786fff18bedbe296de4aa061cbf3f57cb0880ae40b60080b32ac3b5b790c`

## GitHub / Notion

- HEAD: `c3080dc72495230c81b32cc446253b6b7877f412`
- Notion: https://app.notion.com/p/42aac84d054781aab0e4e19e7a3b4e49
