# J-032 ADDENDUM — Stage A.1 Final Reconciliation

**MODE:** OFFLINE ONLY · **LIVE_STATUS:** NOT_RUN · **AUTHORIZATION_STATUS:** CLOSED  
**CAUSAL_EFFECT:** NOT_TESTED · NO REAL API

## Preservation

- Исходный J-032 сохранён: `J-032_EXP_MENTAURY_EXPERIENCE_CAUSAL_01_STAGE_A.md`
- Addendum A.1 correction сохранён: `J-032_ADDENDUM_STAGE_A1_CORRECTION.md`
- Исторические архивы Stage A / Stage A.1 и их SHA sidecar **не перезаписывались**.

## Baseline

- Expected prior tip: `7126c348f1bd300eb27a5d4805acb33934c56574`
- Reconciliation HEAD: `4acf98aa8d519f2e00c223f5099d0902d40c751b`
- Notion: https://app.notion.com/p/42aac84d054781f59143e3607d169621

## Cause (7/27 SHA mismatches)

`CROSS_GENERATION_AND_PACKAGING_RACE` — сравнение Stage A (27-entry) SHA256SUMS с контентом Stage A.1 + chicken-egg companions в предыдущем A.1 tarball. Не silent corruption HEAD blobs.

## Re-checks

| Check | Result |
|-------|--------|
| T01–T20 | 20/20 |
| Negatives | PASS |
| Matrix | 88/88 |
| Separate-process restore A/C | PASS (`memory_used=true`, no oracle) |
| LIVE route lesson guard | PASS (`ei04_hits=[]`) |
| Clean unpack SHA256SUMS | 46/46 |

## FINAL portable archive

- `EXP-MENTAURY-EXPERIENCE-CAUSAL-01-STAGE-A1-FINAL.tar.gz`
- SHA256: `fe7aa041e2071fd9d8bd78dd347054979f13a5d74b1a6174dacd5123ae5ad363`
- SHA256 sidecar: `portable/ARCHIVE_SHA256_FINAL.txt`
- Store: `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media/`
- Historical A.1 SHA (unchanged): `04b665e1046babee09f0f111783e72d3dab41013c5f80d08658e232010fc7ab9`

## Report

`sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/STAGE_A1_FINAL_RECONCILIATION_REPORT.md`
