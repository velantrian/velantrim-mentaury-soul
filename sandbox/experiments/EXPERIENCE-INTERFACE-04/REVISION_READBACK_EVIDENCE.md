# REVISION_READBACK_EVIDENCE

## Method

1. Snapshot belief/envelopes **before** revision  
2. Execute authorized ops  
3. Snapshot **after**  
4. `revision_verify.verify_c_revision` / `verify_a_revision`  
5. `revision_applied` only with verification (or explicit NOT_SUPPORTED note)

## Config A

- Exact stored target required  
- `UNKNOWN` / `no_change` → no `revision_applied`  
- New `notes-revision-v1` record must appear  

## Config C

- Resolve durable belief  
- Ops + reopen  
- Evidence growth / statement-preserved+ops_ok semantics  

## Matrix counts (ACCEPT-408)

| Cell | revision_applied | revision_verified |
|------|-----------------:|------------------:|
| F-A | 4 | 4 |
| F-C | 3 | 3 |
| P-A | 5 | 5 |
| P-C | 5 | 5 |
