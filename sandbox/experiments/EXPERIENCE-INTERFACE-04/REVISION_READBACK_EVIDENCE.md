# Revision readback evidence

## Rule

`STATEMENT_PRESERVED_OPS_OK` **не** является содержательным пересмотром (`verified=False`, `substantive=False`).

## Independent readback

- **A:** рост `notes-revision-v1` записей с matching `target_belief_id` / `kind`.
- **C:** рост lab ledger и/или Soul `evidence_against`/`evidence_for` с revision semantics.

## Reject / no_change

Канон неизменен (Gate-02 `G02_immutability_after_reject`).

Target eligibility проверяется **до** мутации (`TARGET_NOT_FOUND_BEFORE` / adapter `TARGET_NOT_FOUND`).
