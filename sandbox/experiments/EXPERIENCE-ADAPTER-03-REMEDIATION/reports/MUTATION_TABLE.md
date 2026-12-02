# Мутационный аудит (HEAD, ремедиация-2)

Каждый мутант возвращает одну удалённую защиту (патч во время прогона, файлы не меняются). Исходы считаются **раздельно**: `REPRODUCED` = содержательное срабатывание предиката (единственное, что считается «поймано»); `ERROR` = авария теста/мутанта (НЕ поимка, аудит падает); `INERT` = патч ни разу не вызван (аудит падает). Обёртки мутантов принимают `*args/**kwargs` (T01).

Итого 42 мутантов: ожидаемо ловится 39 → **39 поймано содержательно**, ERROR=0, INERT=0; ожидаемо выживают (вторая линия защиты) — 3: M04a_no_snapshot_file_hash_layer_only, M23a_fixed_staging_names_lock_kept, M24a_staged_verification_only_removed. Неожиданных исходов: 0.

| Мутант | Ожидание | Цели → исход | Статус |
|---|---|---|---|
| M01_legacy_provenance_classification | KILL | F01=REPRODUCED, P02=REPRODUCED | KILLED |
| M02_render_first_version_as_current | KILL | R02=REPRODUCED, R03=REPRODUCED, V01=REPRODUCED, V02=REPRODUCED | KILLED |
| M03_no_snapshot_ownership_check | KILL | D07=REPRODUCED | KILLED |
| M04a_no_snapshot_file_hash_layer_only | SURVIVE | D04a=NOT_REPRODUCED, D05=NOT_REPRODUCED | SURVIVED |
| M04b_no_hash_layers_at_all | KILL | D04a=REPRODUCED, D05=REPRODUCED | KILLED |
| M05_budget_not_enforced | KILL | B01=REPRODUCED, B02=REPRODUCED | KILLED |
| M06_reconcile_commits_without_verification | KILL | D01=REPRODUCED | KILLED |
| M07_receipt_always_verified | KILL | Q02=REPRODUCED | KILLED |
| M08_explicit_exceptions_ignored | KILL | E01=REPRODUCED | KILLED |
| M09_everything_applicable | KILL | U01=REPRODUCED, E02=REPRODUCED, E01=REPRODUCED | KILLED |
| M10_mandatory_constraints_dropped | KILL | B04=REPRODUCED | KILLED |
| M11_model_evidence_qualifies_by_policy | KILL | P01=REPRODUCED | KILLED |
| M12_no_dedup_of_duplicate_candidates | KILL | X01=REPRODUCED | KILLED |
| M13_snapshot_slot_overwritten_silently | KILL | D08C=REPRODUCED | KILLED |
| M14_neutral_profile_renders_verdicts | KILL | N01=REPRODUCED | KILLED |
| M15_neutral_keeps_apply_instruction | KILL | N03=REPRODUCED | KILLED |
| M16_neutral_selection_by_context | KILL | N01=REPRODUCED | KILLED |
| M17_neutral_leak_guard_removed | KILL | N05=REPRODUCED | KILLED |
| M18_second_constraint_dropped (indep. I04) | KILL | B04=REPRODUCED, N04=REPRODUCED, A09=NOT_REPRODUCED | KILLED |
| M19_trusted_pin_not_required | KILL | A02=REPRODUCED | KILLED |
| M20_trusted_manifest_pin_ignored | KILL | A02=REPRODUCED | KILLED |
| M21_trusted_head_pin_ignored | KILL | A02=REPRODUCED | KILLED |
| M22_no_rollback_on_failed_publication | KILL | A03=REPRODUCED | KILLED |
| M23a_fixed_staging_names_lock_kept | SURVIVE | A03=NOT_REPRODUCED | SURVIVED |
| M23b_fixed_staging_names_and_no_lock | KILL | A03=REPRODUCED | KILLED |
| M24_no_staged_and_final_verification | KILL | A04=REPRODUCED | KILLED |
| M24a_staged_verification_only_removed | SURVIVE | A04=NOT_REPRODUCED | SURVIVED |
| M25_symlinks_allowed_in_snapshot | KILL | A04=REPRODUCED | KILLED |
| M26_sqlite_sidecars_allowed | KILL | A04=REPRODUCED | KILLED |
| M27_journal_transitions_unchecked | KILL | A05=REPRODUCED | KILLED |
| M28_external_candidates_trusted_as_given | KILL | A06=REPRODUCED | KILLED |
| M29_receipt_call_binding_removed | KILL | A07=REPRODUCED | KILLED |
| M30_policy_not_validated | KILL | A08=REPRODUCED | KILLED |
| M31_constraints_lost_in_arm_N (guard kept) | KILL | A09=REPRODUCED | KILLED |
| M32_constraints_lost_in_arm_N_guard_removed | KILL | A09=REPRODUCED | KILLED |
| M33_reserved_markers_admitted | KILL | A09=REPRODUCED | KILLED |
| M34_neutralisation_by_global_text_replace | KILL | A01=REPRODUCED | KILLED |
| M35_lab_material_classified_as_user_testimony | KILL | I01=REPRODUCED | KILLED |
| M36_snapshot_config_binding_ignored | KILL | A02=REPRODUCED | KILLED |
| M37_generation_reserve_ignored | KILL | A08=REPRODUCED | KILLED |
| M38_neutral_order_reversed | KILL | N06=REPRODUCED | KILLED |
| M39_transport_model_normalised_before_hash | KILL | Q02=REPRODUCED | KILLED |
