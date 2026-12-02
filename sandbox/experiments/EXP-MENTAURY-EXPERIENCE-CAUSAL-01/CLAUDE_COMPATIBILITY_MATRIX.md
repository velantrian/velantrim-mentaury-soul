# CLAUDE_COMPATIBILITY_MATRIX — CAUSAL-01 Stage B.1

Cursor **не** переписывает параллельно EXPERIENCE ADAPTER P0 remediation Claude Code.

| DEFECT | AFFECTED_PATH | RESPONSIBLE_AGENT | DEPENDENCY | STATUS | EVIDENCE |
|--------|---------------|-------------------|------------|--------|----------|
| Snapshot path H1/H2 collision | CAUSAL StageBRunner durable_seq | Cursor (this run) | none | FIXED in CAUSAL package | SNAPSHOT_ISOLATION_EVIDENCE.json |
| FIXED_REP dual acquisition | StageBRunner.acquire_fixed_rep_pair | Cursor | none | FIXED | FIXED_REP_PROVENANCE.json |
| content_changed metadata-only | StageBRunner.run_revision_cell | Cursor | Adapter may not surface revised applicability in Soul statement | FIXED honest fingerprint; BLOCKED_BY_ADAPTER when delivery gap | REVISION_CONTENT_EVIDENCE.json |
| Transport not injectable | StageBRunner.__init__(transport=) | Cursor | EI-04 NetworkLiveTransport for future LIVE | FIXED | stage_b_runner.py |
| Provenance / evidence independence | EXPERIENCE ADAPTER | Claude Code | Cursor consumes via EI-04 only | NOT INTEGRATED unverified patch | pointer only |
| Revision delivery in Soul statement | EXPERIENCE ADAPTER / durable_cycle | Claude Code | Cursor marks BLOCKED_BY_ADAPTER | DEPENDENCY | REVISION_CONTENT_EVIDENCE statuses |
| Incomplete state / budget receipts | EXPERIENCE ADAPTER | Claude Code | none integrated | OPEN (adapter) | CLAUDE lane |
| App baseline change | mentaury app | Owner + Claude/Cursor | requires agreement | UNCHANGED a8c41f83 | B_BASELINE |

**Rule:** не интегрировать непроверенный adapter patch; не менять app baseline без согласования.
