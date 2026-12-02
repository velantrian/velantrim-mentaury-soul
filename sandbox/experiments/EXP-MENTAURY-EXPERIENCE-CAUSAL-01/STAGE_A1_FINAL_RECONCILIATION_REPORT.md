# STAGE A.1 FINAL RECONCILIATION REPORT

**MODE:** OFFLINE ONLY · **LIVE_STATUS:** NOT_RUN · **AUTHORIZATION_STATUS:** CLOSED  
**CAUSAL_EFFECT:** NOT_TESTED · NO REAL API · NO MERGE · NO CORE REDESIGN

## Exact prior tip (baseline for this reconciliation)

`7126c348f1bd300eb27a5d4805acb33934c56574`

> Итоговый GitHub HEAD после коммита reconciliation будет новым; он фиксируется в journal addendum / RUN_META после push.

## Cause of 7/27 SHA mismatches

```json
{
  "primary_cause": "CROSS_GENERATION_AND_PACKAGING_RACE",
  "details": [
    "Independent check 7/27: Stage A SHA256SUMS at 6a90cef (27 entries) vs Stage A.1 tip 7126c34 overlapping files → 8 expected content diffs from A.1 corrections.",
    "Stage A.1 tarball also baked portable/ARCHIVE_SHA256.txt and SHA256SUMS before companion finalization (chicken-and-egg), so archive companions could disagree with committed SHA256SUMS lines.",
    "Working-tree content SHA256SUMS at 7126c34 matched git blobs for listed content; mismatch is not silent corruption of HEAD blobs."
  ],
  "overlapping_6a90cef_sums_vs_7126c34": [
    "OFFLINE_PREFLIGHT_REPORT.md",
    "INDEPENDENT_REVIEW_HANDOFF.md",
    "RESEARCH_LIMITATIONS.md",
    "RUN_META.json",
    "scripts/offline_preflight.py",
    "offline/OFFLINE_PREFLIGHT_RESULTS.json",
    "offline/PREFLIGHT_MESSAGE_EXAMPLES.json",
    "portable/ARCHIVE_SHA256.txt"
  ]
}
```

**Interpretation:** независимая проверка почти наверняка сравнивала **Stage A (27-entry) SHA256SUMS** с **контентом Stage A.1** и/или архив со stale companions. Это не silent corruption git blobs на `7126c34`. Packaging race на companions A.1 tarball подтверждена отдельно.

## Packaging policy (FINAL)

- `SHA256SUMS` покрывает deliverable-файлы **исключая** `portable/*.tar.gz` и sidecar `portable/ARCHIVE_SHA256*.txt`.
- Tarball собирается **после** финального `SHA256SUMS`.
- SHA256 архива живёт **только** в sidecar (не внутри хэшируемого отчёта → нет chicken-egg):
  - repo: `portable/ARCHIVE_SHA256_FINAL.txt`
  - store: `media/EXP-MENTAURY-EXPERIENCE-CAUSAL-01-STAGE-A1-FINAL.ARCHIVE_SHA256.txt`
- Исторические артефакты **сохранены**:
  - `portable/ARCHIVE_SHA256.txt` = Stage A.1 archive (`04b665e1046babee09f0f111783e72d3dab41013c5f80d08658e232010fc7ab9`)
  - `portable/EXP-MENTAURY-EXPERIENCE-CAUSAL-01-STAGE-A1.tar.gz` без изменений
  - исходный J-032 без перезаписи

## Re-run results (на окончательной offline-версии)

| Suite | Result |
|-------|--------|
| T01–T20 offline preflight | **20/20** |
| Negative regressions | **True** |
| Matrix payload audit | **88/88** |
| LIVE route lesson guard | **True** |
| Separate-process restore A | **memory_used=True** · oracle_field=False · notes_proof=True |
| Separate-process restore C | **memory_used=True** · oracle_field=False · soul_proof=True |

## LIVE-route isolation

`scripts/live_route_lesson_guard.py` + `offline/LIVE_ROUTE_LESSON_GUARD.json`: программно сформированные offline lessons (`model_formed_proposal`) **не** импортируются основным EI-04 LIVE-маршрутом (`ei04_hits=[]`, **pass=true**).

## Separate-process restore

`scripts/separate_process_restore_check.py` запускался как **отдельный child process** (не in-process simulation): A → notes path, C → soul path; оба `memory_used=true`, `has_oracle_field=false`.

## Clean unpack verification

```json
{
  "n_listed": 46,
  "ok": 46,
  "fail": 0,
  "failures": [],
  "archive_sha256_sidecar_policy": true,
  "pass": true,
  "deterministic_gzip": true,
  "archive_sha256_location": "portable/ARCHIVE_SHA256_FINAL.txt (sidecar; not inside SHA256SUMS)"
}
```

## Portable archive

- Name: `EXP-MENTAURY-EXPERIENCE-CAUSAL-01-STAGE-A1-FINAL.tar.gz`
- SHA256: **см. sidecar** `portable/ARCHIVE_SHA256_FINAL.txt` (не встроен в этот отчёт намеренно)
- Store media: `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media/`

## Historical preservation

- Original J-032 kept.
- Prior A.1 archive + `ARCHIVE_SHA256.txt` retained.
- This report + `J-032_ADDENDUM_STAGE_A1_FINAL_RECONCILIATION.md` are additive.
