# EVALUATION PROTOCOL — LIVE-PILOT-05 (FROZEN DRAFT FOR PREFLIGHT)

Status: prepared offline · criteria freeze required before Owner GO · NOT_RUN

## Measures (separate scores)

01. Structural conformance (marker/parsed/schema — not sole ranking key)  
02. Experience relevance  
03. Evidence grounding  
04. Understanding of circumstances  
05. Preservation of uncertainty  
06. Applicability and exceptions  
07. Durable persistence  
08. Revision after new evidence  
09. Snapshot and restore  
10. Transfer to changed circumstances  
11. Cost, tokens and latency  

## Analysis rules

- Distinguish **model effects** (F vs P at fixed memory config) from **memory architecture effects** (N vs A vs C at fixed model).
- Do **not** rank models using JSON conformance alone.
- Valid JSON ≠ valid experience.

## Blind evaluation

- Randomized blind pack of S2 items after run.
- Mapping sealed **outside GitHub**.
- Preserve LP04 blind evaluation as a **separate** unfinished task.

## Metrics reporting (F05)

Per lane proposal/revision:

`marker_detected`, `json_extracted`, `schema_valid`, `admission_attempted`, `admission_accepted`, `persisted`, `restored`, `revision_applied`

Diagnostic acceptance ≠ durable persistence.
