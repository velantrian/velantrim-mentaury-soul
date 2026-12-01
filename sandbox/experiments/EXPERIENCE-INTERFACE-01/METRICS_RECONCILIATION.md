# METRICS RECONCILIATION — EXPERIENCE-INTERFACE-01

## Historical LIVE-PILOT-04 (retained, not rewritten)

| Source | Field | Value |
|---|---|---|
| `live_execution/METRICS.json` | `experience_revision_json_emissions_AC` | 27 |
| `live_execution/METRICS.json` | `experience_proposal_json_emissions_AC` | 0 |
| `live_execution/METRICS.json` | `admissions_accepted` | 0 |
| `LIVE_EXECUTION_REPORT.md` | REV emissions A/C | 0 (ambiguous wording) |

## Dated correction note (2026-12-01)

Also filed: `../LIVE-PILOT-04/METRICS_CORRECTION_NOTE_2026-12-01.md`

> 27 revision markers (A/C substring).  
> 0 parsed revisions.  
> 0 admitted revisions.  
> Proposal A/C marker emissions: 0; near-JSON without marker: 24/24 (diagnostic).

## Future reporting schema (proposed)

Separate proposal vs revision:

| Counter | Meaning |
|---|---|
| `marker_count` | substring/canonical marker present |
| `json_extracted_count` | object extracted (R1) |
| `schema_valid_count` | passes strict schema (optionally after R2 normalize, labeled) |
| `parsed_count` | R0 strict parser success |
| `admission_attempted_count` | admit_* invoked with parsed input |
| `admission_accepted_count` | admit accepted |
| `persisted_count` | durable write confirmed |
| `restored_count` | post-restore presence confirmed |

### LP04 mapped (diagnostic)

Proposal A/C proposal-phases: marker 0 / extracted 24 / schema_R2 24 / parsed_R0 0 / admit_live 0 / persist 0  
Revision A/C: marker 27 / extracted 14 / schema_R2 0 / parsed_R0 0 / admit_live 0 / persist 0
