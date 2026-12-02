# HANDOFF — CAUSAL-01 Wire Acceptance Remediation (MEI-18)

## For independent recheck

1. Checkout branch `cursor/causal01-wire-remediation-2584`
2. Set `MENTAURY_APP_CHECKOUT` to clean app at `a8c41f83697fb281c051012260319b921cf2bde8`
3. Set `MENTAURY_SOUL_REPO` to this research repo
4. Reproduce:

```bash
export MENTAURY_APP_CHECKOUT=/path/to/a8c41f83
export MENTAURY_SOUL_REPO=$PWD
python3 -B sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/scripts/stage_b_runner.py \
  --phase2-only --out-dir sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire_remediation
python3 -B sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/scripts/stage_b_runner.py \
  --out-dir sandbox/experiments/EXP-MENTAURY-EXPERIENCE-CAUSAL-01/offline/ea3_wire_remediation
```

5. Compare against `docs/wire-remediation/` evidence JSONs
6. Confirm W01–W06 PASS and HINT 16/16 in `HINT_PARITY_EVIDENCE.json` / `NEGATIVE_CONTROL_RESULTS.json`

## Pins

- BASE: `27931d43f9710b6dfad4b275ea3b712f0f43188e`
- EA3: `6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac`
- App: `a8c41f83697fb281c051012260319b921cf2bde8`
- Branch: `cursor/causal01-wire-remediation-2584` — **NO MERGE to main**

## STOP

Remediation offline PASS. LIVE NOT authorized. Do not merge without Owner GO.
