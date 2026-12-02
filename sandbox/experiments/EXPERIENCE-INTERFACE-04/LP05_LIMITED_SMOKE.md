# LP05 LIMITED LIVE SMOKE

Owner-approved one-shot. ≠ full 408 LIVE matrix.

## Contract

| Item | Value |
|------|-------|
| Models | `deepseek-flash`, `deepseek-v4-pro` |
| Thinking | enabled · reasoning_effort=high |
| Configs | A + C |
| Caps | ≤24 calls · ≤1M tokens · ≤$5 · retries=0 |
| Chain | observe→form→grounds→admission→persist→process restart→extract→revise |

## Entry

```bash
# after publish: auth.expected_commit MUST equal git HEAD
python3 scripts/lp05_limited_smoke.py \
  --auth-file offline/SMOKE_AUTH_LIVE.json \
  --run-id LP05-SMOKE-01 \
  --allow-network
```

Offline dry-run:

```bash
python3 scripts/lp05_limited_smoke.py --auth-file auth_templates/SMOKE_AUTH_OFFLINE.json --run-id LP05-SMOKE-OFFLINE --dry-run-offline
```
