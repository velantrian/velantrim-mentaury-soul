# J-030 — LIVE-PILOT-05 REAL LIVE (EXPLORATORY) · PARTIAL STOP

- Дата UTC: 2026-12-02
- Owner GO: **GRANTED — FULL LIVE-PILOT-05 REAL LIVE · EXPLORATORY RESEARCH**
- Run ID: `LP05-LIVE-20261202A`
- Exact execution HEAD: `bf149a5255fd2a86cbaf4bf914dcb3d27c128e7e`
- Prior published tip before prep: `9d54eaf2e1bf7f9f42b56bf530b38670c4fe8bb8`
- App baseline: `a8c41f83697fb281c051012260319b921cf2bde8`
- Corpus archive SHA256: `138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c`
- HOLDOUT: **OFF**

## Outcome

**PARTIAL_STOP** — fail-closed on `finish_reason=length` at max_tokens=8192 (smoke contract). No retries.

| Metric | Value |
|--------|-------|
| Planned | 408 |
| External API calls | 222 |
| Full-success rows | 221 |
| Truncated then STOP | 1 |
| Flash coverage | **204/204** (N/A/C complete) |
| Pro coverage | **17** success + 1 truncated (N=6, A=6, C=5 before stop) |
| Tokens | 388296 |
| Reasoning tokens | 174055 |
| Cached prompt tokens | 42355 |
| Est. USD (peak accounting) | ~$0.447 |
| Caps | 408 / 5M / $15 / retries=0 |
| Wall clock | ~41.6 min |
| Avg latency | ~10.6 s |

Experience (partial): proposals persisted **60**; revisions verified **28**.

Scientific validation: **NOT_CLAIMED**. No superiority claims.

## Artifacts

- Run dir (gitignored): `sandbox/experiments/EXPERIENCE-INTERFACE-04/offline/live_runs/LP05-LIVE-20261202A/`
- Summary: `offline/LIVE_PARTIAL_SUMMARY.json`
- Portable archive SHA256: `f77f5493f5d4eea0aa876dc5e002b3436ea304189714615773211312742c0882`
- Store media copy: `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media/LP05-LIVE-20261202A.tar.gz`
- Blind pack: `blind/BLIND_EVAL_PACK.json` (anonymous)
- Mapping OUTSIDE GitHub: `/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media/blind-mapping-outside-github/LP05-LIVE-20261202A.SEALED_BLIND_MAPPING.json`

## Boundaries respected

NO CORE / MERGE / EI-05 / DLEA RUNTIME / HOLDOUT / UNBLIND / CRYSTAL·TITAN / CONSCIOUSNESS / SUPERIORITY.
