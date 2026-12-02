# Transport path evidence (EI-04 FINAL CORRECTION)

## Shared path

`lp05_entry` → `validate_live_auth` → `orchestrator.run_matrix` → `Transport.complete` → parse/admit.

Transports:

1. **InjectedTransport** — offline scripted replies; same JSON body shape (`model`, `messages`, `max_tokens`, `stream`).
2. **NetworkLiveTransport** — LiveProvider-compatible body (`temperature=0`, `stream=false`, `max_tokens`); low-level HTTP via injected `http_transport` **or** verified `obslab.llm.default_transport` only when `allow_network=True`.

## P0-01 proof

- Without `allow_network` and without injected HTTP → refuse (`Owner GO + allow_network`), **not** an early unconditional block before serialization.
- With injected HTTP (`allow_network=False`) → request/response serialization verified offline (T17 / R_P0_01).
- `EXTERNAL_API_CALLS=0` in this package.

## Captured requests

See `FULL_MATRIX_RESULTS.json` → `transport_sent` (408) and run `EVIDENCE.jsonl`.
