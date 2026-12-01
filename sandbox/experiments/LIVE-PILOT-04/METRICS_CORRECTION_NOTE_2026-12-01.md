# METRICS CORRECTION NOTE — 2026-12-01

Additive note. **Does not rewrite** `METRICS.json` or `LIVE_EXECUTION_REPORT.md`.

Evidence HEAD: `a1adbfbb28b86aff29237248416d65e709f12ce2`  
RCA HEAD: `3ed17b957ca6c52c72b99836930b5c377352b227`  
Package: EXPERIENCE-INTERFACE-01

## Clarification

- **27** = A/C responses containing substring `EXPERIENCE_REVISION_JSON` (`experience_revision_json_emissions_AC`).
- **0** parsed revisions under strict adapter parser.
- **0** admitted revisions / durable persistence from revisions.
- Report wording «REV emissions 0» conflated durable path absence with marker absence; markers existed.

Proposal side (diagnostic, not a METRICS rewrite): A/C marker emissions 0; near-contract fenced JSON without marker 24/24; strict parsed 0.
