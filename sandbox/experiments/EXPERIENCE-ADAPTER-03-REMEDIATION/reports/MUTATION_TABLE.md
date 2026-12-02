# Мутационный аудит (HEAD)

Каждый мутант возвращает одну удалённую защиту (monkeypatch во время прогона, файлы не меняются).

| Мутант | Целевые тесты | Результат на мутанте | Поймано |
|---|---|---|---|
| M01_legacy_provenance_classification | F01, P02 | F01=REPRODUCED, P02=REPRODUCED | да |
| M02_render_first_version_as_current | R02, R03, V01, V02 | R02=REPRODUCED, R03=REPRODUCED, V01=REPRODUCED, V02=REPRODUCED | да |
| M03_no_snapshot_ownership_check | D07 | D07=REPRODUCED | да |
| M04a_no_snapshot_file_hash_layer_only | D04a, D05 | D04a=NOT_REPRODUCED, D05=NOT_REPRODUCED | нет (ожидаемо: вторая линия защиты) |
| M04b_no_hash_layers_at_all | D04a, D05 | D04a=REPRODUCED, D05=REPRODUCED | да |
| M05_budget_not_enforced | B01, B02 | B01=REPRODUCED, B02=REPRODUCED | да |
| M06_reconcile_commits_without_verification | D01 | D01=REPRODUCED | да |
| M07_receipt_always_verified | Q02 | Q02=REPRODUCED | да |
| M08_explicit_exceptions_ignored | E01 | E01=REPRODUCED | да |
| M09_everything_applicable | U01, E02, E01 | U01=REPRODUCED, E02=REPRODUCED, E01=REPRODUCED | да |
| M10_mandatory_constraints_dropped | B04 | B04=ERROR | да |
| M11_model_evidence_qualifies_by_policy | P01 | P01=REPRODUCED | да |
| M12_no_dedup_of_duplicate_candidates | X01 | X01=REPRODUCED | да |
| M13_snapshot_slot_overwritten_silently | D08C | D08C=REPRODUCED | да |
| M14_neutral_profile_renders_verdicts | N01 | N01=REPRODUCED | да |
| M15_neutral_keeps_apply_instruction | N03 | N03=REPRODUCED | да |
| M16_neutral_selection_by_context | N01 | N01=REPRODUCED | да |
| M17_neutral_leak_guard_removed | N05 | N05=REPRODUCED | да |
