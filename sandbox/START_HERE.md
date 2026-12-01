# Mentaury Portable Sandbox 01

Research only. Public temporary workspace, not Canon or production runtime. Application baseline: `a8c41f83697fb281c051012260319b921cf2bde8`. Keep main unchanged. No credentials or personal data in Git.

## Current checkpoint (2026-12-01 · LIVE-PILOT-04 FINAL GATE CLOSURE · J-018)

- **FINAL EXECUTABLE ROUTE accepted (8/8)** + **GATE CLOSURE**.
- `cmd_live` executes the shared 204 orchestrator; FIXTURE vs REAL_LIVE authorization classes are separated (FIXTURE without `--transport-fixture` refuses before network).
- Future LIVE blind mapping is sealed **offline** (not published to GitHub until evaluation). Historical fixture blind evidence is preserved.
- Evidence: `experiments/LIVE-PILOT-04/FINAL_EXECUTABLE_ROUTE.md` · `experiments/LIVE-PILOT-04/GATE_CLOSURE.md` · journal `journal/J-018_LIVE_PILOT_04_FINAL_EXECUTABLE_ROUTE.md` · gate journal `journal/J-019_LIVE_PILOT_04_FINAL_GATE_CLOSURE.md`.
- LIVE API **0** · LIVE_AUTHORIZATION **CLOSED** · Owner GO **NOT GRANTED** · INDEPENDENT_ACCEPTANCE **HOLD**.
- Crystal/Titan **OFF** · C0–C6 **NOT_TESTED** · merge **forbidden**.

## Next

1. Independent acceptance (HOLD) of executable-route + gate-closure evidence.
2. Owner GO for REAL LIVE only via `pilot04_runner.py live` with `authorization_class=REAL_LIVE` (no FIXTURE auth, no `--transport-fixture`, no `simulation_only`).
3. No C0–C6 / Crystal / Titan / merge / Soul core / corpus / scoring changes without authorization.
