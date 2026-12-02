# Independent acceptance controls (authored by the independent reviewer, NOT by the adapter author)

`independent_checks.py`, `independent_mutants.py`, `offline_guard.py` are **byte-identical to the reviewer's originals** (sha256 in `evidence/remediation2/codex_controls/SHA256SUMS`). They are not edited to obtain a PASS.

They were written against the previous head (`e481611`), where a restore without a trusted pin succeeded. Under the A02 contract (`TRUSTED_EXPECTATION_MISSING`) the unmodified `independent_checks.py` can no longer reach one of its read-backs and stops with a `KeyError` — **that is the contract change, not a hidden failure**; its output is stored as evidence. Three DISCLOSED derivatives let the remaining controls run:

| file | single change relative to the original | why |
|---|---|---|
| `independent_checks_wrapped.py` | the read-back of the *older version restored without a pin* tolerates "target not created because the restore was refused" | the original raised `KeyError` on the (now correct) refusal |
| `independent_checks_pinned_variant.py` | = wrapped + `activate()` defaults the missing pin to the snapshot's own manifest head | isolates the *downstream* gates (symlink, staged copy, sidecar, rollback…) from the new pin gate. NOTE: a self-pin proves nothing about identity — the A02 predicate tests the real pin |
| `independent_mutants_wrapped.py` | (a) I04 witness treats a refused delivery as "fault observed" (the new guard `BLOCKED_CONSTRAINT_LOST` blocks the payload instead of delivering it); (b) an inert witness is recorded instead of aborting the run (I07: the stale record is now rejected by the per-call nonce) | the original aborted on the first mutant that a *new* layer neutralises |

Run: `bash run_independent.sh <repo> <app_checkout> <empty_out>` (offline; Python 3.13).
