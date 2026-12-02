# STAGE B.1 — EXECUTION INTEGRITY REMEDIATION REPORT

**MODE:** Offline only · **AUTHORIZATION:** CLOSED · **LIVE:** NOT_RUN · **CAUSAL_EFFECT:** NOT_TESTED · **API=0**

## BASE reproduction

Expected BASE: `8d588133d48597c2580aca00eecc9902288738b8` · package seal `a9306b2975ef47484ce5c8ad5de28ab39d8eb049` · app `a8c41f83697fb281c051012260319b921cf2bde8`

Defects reproduced before fix (see `offline/STAGE_B1_DEFECT_REPRODUCTION_BASE.json`):

| Defect | Reproduced |
|--------|------------|
| P0_SNAPSHOT_PATH_COLLISION | **true** |
| P1_FIXED_REP_SEPARATE_ACQUISITION | **true** |
| P0_REVISION_CONTENT_CHANGED_METADATA | **true** |
| P0_TRANSPORT_NOT_INJECTABLE | **true** |

## Remediation

1. **Unified route:** `StageBRunner(transport=...)` — mock/LIVE отличаются transport.
2. **H1/H2 isolation:** `durable_seq(family, polarity, slot)`.
3. **Revision:** `content_changed` = diff `memory_sha256` before/after delivery; statuses include BLOCKED_BY_ADAPTER.
4. **FIXED_REP:** one transport proposal → A+C representations; shared `origin_id` + `proposal_hash`.

## Results

- Regressions: **32/32**
- Probe: **88/88**
- Snapshot isolation: **True**
- FIXED_REP origins: **8** shared hash: **True**
- Payload audit: **88/88** all_pass=**True**
- Revision CONTENT_CHANGED: **8/8** · BLOCKED_BY_ADAPTER: **0/8**
- Mock calls: **180** · real API: **0**

## Adapter dependency

Soul `limit_applicability` may persist without changing delivered statement → honest **BLOCKED_BY_ADAPTER** (не подмена урока). См. Claude matrix.

## Archives

- New: STAGE-B1 (does not overwrite A.1 / B)
- Historical A.1 FINAL `fe7aa041e2071fd9d8bd78dd347054979f13a5d74b1a6174dacd5123ae5ad363` and Stage B `f676fa6f6f4d1bc85dde0304a2dffa372512fb7e1ba9e10f7eb9911c4407e6ab` retained
