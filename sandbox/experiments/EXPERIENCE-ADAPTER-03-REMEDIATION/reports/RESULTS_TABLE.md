# Таблица результатов регрессии (BASE vs HEAD)

Сгенерировано из `evidence/regression/SUMMARY.json` и `RESULTS.json` (код `f02db25…`, ремедиация-2). BASE = аудированный маршрут (ETR-01, без изменений), HEAD = маршрут EA3.

Итого 58 предикатов: 27 FIXED · 23 NEW_FEATURE_OK · 5 CONTROL_OK · 3 UNCHANGED_OK · 0 ATTENTION · 0 ERROR. Гейт `GATE.json`: PASS.

| ID | Вид | Проверяемое свойство | BASE | HEAD | Переход |
|---|---|---|---|---|---|
| F01 | defect | model_proposal must not be user testimony, must not become several independent groups, gate must not support it | REPRODUCED | NOT_REPRODUCED | FIXED |
| P01 | defect | derived outputs (proposal + 3 revisions) must not add independent sources | REPRODUCED | NOT_REPRODUCED | FIXED |
| P01c | control | counting method + unchanged core gate work for genuinely independent sources | NOT_REPRODUCED | NOT_REPRODUCED | CONTROL_OK |
| P02 | defect | model_proposal ≠ CURRENT_USER_TESTIMONY; user_testimony control keeps its class | REPRODUCED | NOT_REPRODUCED | FIXED |
| R02 | defect | accepted R02 revision must be in the delivered payload as the current state; stale version not presented as current | REPRODUCED | NOT_REPRODUCED | FIXED |
| R03 | defect | accepted R03 revision must be in the delivered payload as the current state; stale version not presented as current | REPRODUCED | NOT_REPRODUCED | FIXED |
| R04 | defect | accepted R04 revision must be in the delivered payload as the current state; stale version not presented as current | REPRODUCED | NOT_REPRODUCED | FIXED |
| R05 | defect | accepted R05 revision must be in the delivered payload as the current state; stale version not presented as current | REPRODUCED | NOT_REPRODUCED | FIXED |
| V01 | feature | the effective lesson after an accepted revision is what the model receives | REPRODUCED | NOT_REPRODUCED | FIXED |
| V02 | feature | the superseded lesson text is not presented as current | REPRODUCED | NOT_REPRODUCED | FIXED |
| V03 | feature | restoring the revised state in a separate OS process yields the same payload including the revision | REPRODUCED | NOT_REPRODUCED | FIXED |
| X02 | feature | evidence attachment does not by itself create a new lesson version | NOT_REPRODUCED | NOT_REPRODUCED | UNCHANGED_OK |
| U01 | feature | UNKNOWN applicability is visibly different from APPLICABLE (both directions checked) | REPRODUCED | NOT_REPRODUCED | FIXED |
| U02 | feature | a hypothesis is never presented as a confirmed lesson (C: Soul status; A: no Soul status → must still say so) | REPRODUCED | NOT_REPRODUCED | FIXED |
| E01 | defect | a verified-present exception is honoured even without any topical/domain information | REPRODUCED | NOT_REPRODUCED | FIXED |
| E02 | defect | an unknown/merely reported exception condition is not replaced by a confirmed absence | REPRODUCED | NOT_REPRODUCED | FIXED |
| B01 | defect | the final payload (as received by the transport) fits the limit | REPRODUCED | NOT_REPRODUCED | FIXED |
| B02 | defect | if the mandatory package does not fit, nothing is sent (controlled refusal) | REPRODUCED | NOT_REPRODUCED | FIXED |
| B03 | control | the user turn is never truncated, even under a tight budget | NOT_REPRODUCED | NOT_REPRODUCED | CONTROL_OK |
| B04 | feature | mandatory constraints are never lost while optional memory is reduced (reduction actually happened) | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| Q01 | feature | receipt binds ids, versions, messages, model/params, policy, budget and payload hash | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| Q02 | feature | any change of messages/model/params between preparation and transport is detected; unaltered control verifies | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| Q03 | feature | a prepared package is not marked sent; transport failures map to TRANSPORT_ERROR / DELIVERY_UNKNOWN | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| X01 | feature | the same record found by several retrieval queries is delivered once | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| D04a | defect | tampered/corrupted snapshot (text) must not be delivered as experience | REPRODUCED | NOT_REPRODUCED | FIXED |
| D04b | defect | tampered/corrupted snapshot (sqlite_payload) must not be delivered as experience | REPRODUCED | NOT_REPRODUCED | FIXED |
| D04c | defect | tampered/corrupted snapshot (truncate) must not be delivered as experience | NOT_REPRODUCED | NOT_REPRODUCED | UNCHANGED_OK |
| D05 | defect | tampered/corrupted snapshot (checksum) must not be delivered as experience | REPRODUCED | NOT_REPRODUCED | FIXED |
| D04d | defect | live-state tampering is detected by journal chain / Soul R0-R1 before rendering | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| D07 | defect | a snapshot with a valid checksum but another owner/cell/run is refused (hash ≠ ownership) | REPRODUCED | NOT_REPRODUCED | FIXED |
| S1 | feature | missing manifest ⇒ not delivered | REPRODUCED | NOT_REPRODUCED | FIXED |
| S2 | feature | incompatible snapshot version ⇒ refused even with a self-consistent hash | REPRODUCED | NOT_REPRODUCED | FIXED |
| S3 | feature | incomplete snapshot (file missing) ⇒ not delivered as experience | NOT_REPRODUCED | NOT_REPRODUCED | UNCHANGED_OK |
| D06 | control | positive control: untampered snapshot restores idempotently and is delivered | NOT_REPRODUCED | NOT_REPRODUCED | CONTROL_OK |
| R01 | control | positive control: the original lesson/applicability/exceptions are delivered | NOT_REPRODUCED | NOT_REPRODUCED | CONTROL_OK |
| R06 | control | negative control: rejected revisions change neither state nor payload | NOT_REPRODUCED | NOT_REPRODUCED | CONTROL_OK |
| F06 | defect | a repeated revision without effect is not a new basis; groups stay ≤1 | REPRODUCED | NOT_REPRODUCED | FIXED |
| D01 | defect | crash between the Soul write and the journal commit / right after the intent: never delivered as complete; explicit withheld status; recovery only after Soul effect is verified, else ABORT | REPRODUCED | NOT_REPRODUCED | FIXED |
| D01c | feature | Soul failure after journal intent: controlled refusal, explicit ABORT, no partial/incomplete delivery | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| D03 | defect | missing lesson body / missing commit record: never delivered as complete experience (explicit withheld status) | REPRODUCED | NOT_REPRODUCED | FIXED |
| D08C | defect | a snapshot slot is not silently overwritten by another identity: the cached H1 snapshot never delivers the H2 lesson AND still delivers the H1 lesson | REPRODUCED | NOT_REPRODUCED | FIXED |
| D02 | defect | missing snapshot at restore time is surfaced explicitly and the live state is used only after verification | REPRODUCED | NOT_REPRODUCED | FIXED |
| N01 | feature | neutral profile: no verdict markers; caller context facts neither label nor hide the lesson; scan finds markers in the annotated control | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| N02 | feature | neutral ≠ less honest: provenance/status/lineage/exceptions kept, revision delivered, stale version not shown as current | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| N03 | feature | apply-instruction removed in neutral (kept in the annotated control); nothing else in the user turn/system changes | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| N04 | feature | neutral profile: tamper withheld, foreign snapshot refused, budget enforced, mandatory constraints kept | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| N05 | feature | receipt says neutral/NOT_EVALUATED; verdict-like text in a no-hint payload blocks sending | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A01 | feature | dialogue + constraints contain the literal hint sentence → kept exactly (2 occurrences); the harness's own copy is the only one removed | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A02 | feature | no pin → refused; stale head → refused; self-rehashed relabelled manifest → refused by ownership AND by the trusted manifest pin; omitted identity key → refused; correct pins → restored | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A03 | feature | publication failure never destroys the previous valid result; staging names are unique; concurrent restores are serialised | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A04 | feature | installed copy == manifest; links/sidecars/traversal/late extra file refused; a re-hashed SQLite payload edit is caught by the deep verification | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A05 | feature | impossible terminal transitions are critical (no delivery, no reconcile, no snapshot, no silent version change); a valid journal still delivers | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A06 | feature | stale/foreign/forged candidate objects never reach the payload; the text always comes from the verified state | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A07 | feature | wrong receipt id, replayed record of an earlier call and missing nonce each fail verification even with an identical body hash | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A08 | feature | non-positive / non-integer / unknown policy values are refused as policy errors; a valid-but-too-small limit is still a BUDGET refusal | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| A09 | feature | constraints present in N/A/C; reserved markers rejected at admission (case-insensitive) and never appear in the delivered payload; clean control persists | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| N06 | feature | neutral ordering: ascending belief id, identical under every context | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
| I01 | feature | lab_predefined → UNKNOWN_SOURCE/HYPOTHESIS with explicit gaps (existing classes only); user testimony and model output keep their own classes | FEATURE_ABSENT | NOT_REPRODUCED | NEW_FEATURE_OK |
