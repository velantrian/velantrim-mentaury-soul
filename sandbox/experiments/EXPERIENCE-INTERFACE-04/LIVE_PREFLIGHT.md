# LIVE_PREFLIGHT — LIVE-PILOT-05

## Matrix

```text
              N       A       C
Flash         F-N     F-A     F-C
Pro           P-N     P-A     P-C
```

204 calls/model · **408** total · retries **0**  
Proposed ceilings (not authorization): 408 calls · 5e6 tokens · $15

## Models (public docs — reconfirm before GO)

| Label | Identifier (docs) |
|-------|-------------------|
| Flash | `deepseek-flash` |
| Pro | `deepseek-v4-pro` |

Pricing / context / parameters: verify via public DeepSeek documentation before Owner GO.  
**No API availability probes in this stage.**

## Executable LIVE command (prepared, not activated)

```bash
python3 sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts/lp05_entry.py \
  --transport real_live \
  --run-id <UNIQUE> \
  --auth-file <OPEN_AUTH.json> \
  --allow-network
```

Requires REAL_LIVE auth with `owner_go=true`, matching HEAD, unique run_id, frozen hashes.

## Authorization template (current)

`auth_templates/LIVE_AUTHORIZATION_CLOSED.json`

- owner_go = **false**
- LIVE_AUTHORIZATION = **CLOSED**
- EXPERIMENT_STATUS = **NOT_RUN**

## Deferred

DLEA split-role experiment — **not** in LP05.
