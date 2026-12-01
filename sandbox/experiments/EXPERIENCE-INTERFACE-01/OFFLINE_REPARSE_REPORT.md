# OFFLINE REPARSE REPORT — EXPERIENCE-INTERFACE-01

Mode: READ-ONLY diagnostic · API calls: **0**  
Source: `LIVE-PILOT-04/live_execution/journals/CALLS.jsonl`  
Historical rows analyzed: **204/204**  
AC proposal recoverable candidates: **24/24** (R1 extract)  
AC revision markers analyzed: **27/27**

## Baseline reproduction (R0 = original strict parser)

| Metric | Value | RCA match |
|---|---:|---|
| proposal parsed | 0 | yes |
| revision parsed | 0 | yes |
| AC revision markers | 27 | yes |
| AC proposal near-JSON (save+lesson, no marker) | 24 | yes |
| live admissions non-null | 0 | yes |

Discrepancy vs RCA: **none** on these anchors.

## Layers

### R0 — strict adapter parser
Canonical regex only. LIVE: 0/0 parsed.

### R1 — diagnostic near-JSON extraction
Extract object from bare fence / fence-with-internal-marker. **No field invention.**

### R2 — bounded normalization + strict schema
Allowed: wrap `grounds`/`exceptions` string → singleton list.  
Forbidden: invent evidence, targets, enum kinds, remove uncertainty, bypass retention.

## Proposal A/C (n=24)

| Layer | Count |
|---|---:|
| marker_detected | 0 |
| R1 json_extracted | **24** |
| R1 schema_valid | 0 (grounds/exceptions type) |
| R2 schema_valid | **24** |
| admission_eligible_diagnostic | 24 |
| admission_accepted_diagnostic | 24 |
| persistence_confirmed | **0** (запрещено) |

R1 fail reasons: `grounds_must_be_string_list`×20, `exceptions_must_be_string_list`×4.

## Revision A/C markers (n=27)

| Layer | Count |
|---|---:|
| R1 json_extracted | 14 |
| R1/R2 schema_valid | **0** |
| kind∈contract | **0** |
| admission_accepted_diagnostic | 0 |
| forms | fence_contains_marker 14; decline_prose 12; other 1 |

Normalization **не** маппит `scope_restriction` → `limit_applicability`.

## Persistence

`historical_persistence_from_reparse = false`  
Ни один recovered объект не записан в Soul/notes.

## Artifacts

- `results/REPARSE_ROWS.json`
- `results/REPARSE_SUMMARY.json`
