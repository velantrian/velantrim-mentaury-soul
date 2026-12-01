# Mentaury Portable Sandbox 01

Research only. Public temporary workspace, not Canon or production runtime. Application baseline: `a8c41f83697fb281c051012260319b921cf2bde8`. Keep main unchanged. No credentials or personal data in Git.

## Current checkpoint (2026-12-01 · Cursor restore)

- **ENVIRONMENT_READY** — Python 3.13.18, pinned Soul, workroot, `bootstrap_env.sh`.
- **RESTORE_VERIFIED** — Continuity ZIP SHA match; smoke **29/29**; R0/R1 `all_ok`; R01 crash PASS; snapshot/restore same `snapshot_hash sha256:c876669c…3ce5f53`.
- Artifacts in tree: Continuity + OBSERVATION-LAB-01.zip, Preflight v0.4.4.zip, EXP preflight tar.gz, Runner Lab zip. Historical HANDOFF outer SHA not matched; handoff docs nested in Preflight wrapper.
- DeepSeek connectivity VERIFIED earlier; no new LIVE calls. Crystal/Titan NOT_CONNECTED. C0–C6 NOT_TESTED.
- Evidence: `experiments/restore-20261201T124156Z/` · status: `ENVIRONMENT_STATUS.md` · journal: `journal/J-008_artifact_restore.md`.

## Next

1. Owner Save of proposed Cursor Environment (optional persistence across VMs).
2. No live API, C0–C6, Crystal/Titan attach, or merge into main without separate authorization.
