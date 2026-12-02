# EXECUTION_PATH_EVIDENCE

## Shared path

```
lp05_entry (--transport fixture|real_live)
  → auth_gates.validate_live_auth
  → matrix_runner.run_matrix  [fixture]
       → classify_phase / system_prompt_repaired (EI-02)
       → scripted_reply (fixture transport ONLY differs here for offline)
       → durable_cycle.persist_proposal | persist_revision
            → experience_adapter_02 parse/admit/apply_ops
            → NotesExperienceStore (A) | make_config+bridge+EvidenceContentLedger (C)
            → close/reopen readback
       → snapshot_cell / restore_cell / memory_block
```

REAL_LIVE: тот же orchestration после transport; в этом пакете **не активирован** (fail-closed).

## Команды

```bash
export MENTAURY_SOUL_REPO=... OBSLAB_ROOT=... MENTAURY_APP_CHECKOUT=...
python3 sandbox/experiments/EXPERIENCE-INTERFACE-03/scripts/matrix_runner.py
python3 sandbox/experiments/EXPERIENCE-INTERFACE-03/scripts/acceptance_suite.py
python3 sandbox/experiments/EXPERIENCE-INTERFACE-03/scripts/lp05_entry.py --transport fixture
```

## Матрица (fixture)

- Planned: **408**
- Completed: см. `FULL_MATRIX_FIXTURE_RESULTS.json` → `summary.completed_calls`
- External API: **0**
- Mode: `FIXTURE_TRANSPORT_SHARED_ORCHESTRATION`

## LP04 evidence

`git diff BASE -- sandbox/experiments/LIVE-PILOT-04/live_execution` → empty (acceptance 21).
