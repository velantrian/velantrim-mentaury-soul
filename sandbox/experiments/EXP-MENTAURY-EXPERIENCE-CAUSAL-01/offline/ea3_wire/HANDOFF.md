# HANDOFF — CAUSAL-01 × EA3 Offline Wire

## For independent acceptance

1. Checkout branch `cursor/causal01-ea3-offline-wire-2584`
2. Set `MENTAURY_APP_CHECKOUT` to clean app at `a8c41f83697fb281c051012260319b921cf2bde8`
3. Set `MENTAURY_SOUL_REPO` to this research repo
4. Reproduce:

```bash
export MENTAURY_APP_CHECKOUT=/path/to/a8c41f83
export MENTAURY_SOUL_REPO=$PWD
python3 -B sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/scripts/stage_b_runner.py \
  --phase2-only --out-dir sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire
python3 -B sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/scripts/stage_b_runner.py \
  --out-dir sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire
```

5. Compare against committed evidence JSONs under `offline/ea3_wire/` / `docs/offline-wire/`

## Pins

- BASE (plan): `b14221e9e24e8feaefd44cb05dfa8bfc8bdd4a2a`
- EA3: `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac`
- App: `a8c41f83697fb281c051012260319b921cf2bde8`

## STOP

Independent acceptance of the previous wire: HOLD_WITH_BLOCKERS (W1–W7); remediation applied — see `WIRE_REMEDIATION_W1_W7.md`; re-acceptance PENDING. LIVE NOT authorized. Do not merge to main without Owner GO.

Controls: `python3 -B scripts/wire_w1_w7_controls.py` (offline; exit≠0 on any failure).
