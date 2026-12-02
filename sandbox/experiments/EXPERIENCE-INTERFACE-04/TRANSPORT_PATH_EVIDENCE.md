# TRANSPORT_PATH_EVIDENCE

## Shared path

```
lp05_entry (--transport fixture|injected_authorized|real_live)
  → validate_live_auth (+ disk baseline/corpus/scoring hashes)
  → orchestrator.run_matrix
       → restore (if needed)
       → memory_block on S2 continuity turns
       → prompt_build.build_messages (dialogue + memory)
       → validate_live_auth budget reserve (per call)
       → transport.complete(messages)   # ONLY difference
       → model_output (≠ dialogue user)
       → persist_proposal / persist_revision + revision_verify
```

## Captured requests

`FULL_MATRIX_RESULTS.json` → `transport_sent` (**408**).

Each item: `messages`, `has_dialog_marker`, `has_memory_marker`, `network=false`.

## Network

`NetworkLiveTransport` raises `NETWORK_BLOCKED` without `--allow-network`.
FIXTURE credentials cannot authorize REAL_LIVE network (T17).
