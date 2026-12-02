# LIVE_EXECUTION_PLAN — CAUSAL-01 Stage B

## Status

AUTHORIZATION **CLOSED**. Этот план **не** является Owner GO.

## Sequence after Owner GO

1. Verify application checkout HEAD == `a8c41f83697fb281c051012260319b921cf2bde8`
2. Load filled `OWNER_GO` (see template); single-use registry
3. Flash-only NetworkLiveTransport (`allow_network=true`)
4. Run matrix: acquire → persist → process boundary → restore → probe
5. Evidence journal + blind pack; stop on length/ambiguous
6. No auto retries; no Pro resume

## Call budget

See `LIVE_BUDGET_FINAL_PROPOSAL.json` (proposed max_calls=206, max_usd=$1).

## Isolation invariants

- provenance gate rejects offline_helper/synthetic_fixture in main LIVE
- oracle only in ORACLE
- context: system + Q + experience object only

## Stop conditions

finish_reason=length · parse ambiguous · budget exceed · auth closed · evidence integrity fail
