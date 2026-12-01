# Mentaury Portable Sandbox 01

Research only. Public temporary workspace, not Canon or production runtime. Application baseline: `a8c41f83697fb281c051012260319b921cf2bde8`. Keep main unchanged. No credentials or personal data in Git.

## Current checkpoint (2026-12-01 · Cursor)

- Environment prep: PARTIAL_READY — Python 3.13.18, pinned Soul checkout, workroot, `bootstrap_env.sh`.
- Runner archive: VERIFIED in `runner-lab/` (SHA matches MANIFEST; fake secrets only).
- Observation Lab / Continuity / Preflight binaries: MISSING (Google Drive declined; originals not reconstructed).
- DeepSeek connectivity: VERIFIED earlier; integration PREPARED_NOT_INTEGRATED; no new LIVE calls.
- Crystal / Titan: refs verified, NOT_CONNECTED.
- Smoke / snapshot restore: NOT_RUN on this host (blocked by missing Continuity ZIP).
- Formal C0–C6: NOT_TESTED · authorization CLOSED.
- Status report: `ENVIRONMENT_STATUS.md` · journal: `journal/J-007_cursor_environment_prep.md`.

## Next

1. Place original `OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip` (verify SHA-256 from MANIFEST).
2. `bash sandbox/bootstrap_env.sh`
3. Follow `observation-lab/HANDOFF_RUNBOOK.md` §2 (smoke, R0/R1, R01 crash).
4. Independent snapshot → restore → checksum/`state --verify`.
5. No live calls, Crystal/Titan attach, or C0–C6 without separate owner authorization. No merge into main.
