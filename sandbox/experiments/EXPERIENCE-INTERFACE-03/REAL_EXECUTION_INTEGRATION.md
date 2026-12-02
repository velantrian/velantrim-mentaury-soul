# EXPERIENCE-INTERFACE-03 — Real Execution Integration

Режим: **BOUNDED OFFLINE**. Transport: **FIXTURE only**. External API = **0**.

## Цель

Исполняемая интеграция цикла опыта для LIVE-PILOT-05 prep: общий orchestration path для fixture/real, фактическая долговременная persistence A/C, revision против реального состояния, матрица 408, fail-closed LIVE gates, blind pack.

## База

| Поле | Значение |
|------|----------|
| BASE | `10507a9cf0ef32c80dcaaa57b9208dbac34d9647` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Previous stage | EXPERIENCE-INTERFACE-02 |
| Entry | `scripts/lp05_entry.py` |
| Orchestration | `scripts/durable_cycle.py` + `scripts/matrix_runner.py` |

## Reuse LP04

Без изменения historical LP04 evidence:

- `experience_adapter_02` (parse/admit/apply_ops/Notes/EvidenceContentLedger)
- Observation Lab `make_config` / bridge / snapshot
- Corpus `corpus_dev/dialogues`
- `dialogue_sequence`

LP04 `pilot04_runner` / `live_execution` **не изменялись**.

## Findings → fixes

| ID | До | После |
|----|----|-------|
| P0-01 | EI-02 только fixture replies без durable cycle | Shared orchestration; transport = fixture; REAL_LIVE gated CLOSED |
| P0-02 | C ops generated, persisted=false | `persist_proposal` → Soul ops + close/reopen readback |
| P0-03 | fabricated `belief = {belief_id: target}` | `find_belief` из snapshot |
| P1-01 | revision_applied до Soul ops | Только после ops success + durable readback |
| P1-02 | слабые auth gates | `auth_gates.validate_live_auth` fail-closed |

## Цикл Config C

Model text → strict parse → structural validation → admission → Soul ops + content ledger → close/reopen → readback → snapshot → restore → memory injection → revision target from state → admit → ops → readback.

Отказ admission / failure persistence: запись rejection, без claim success.

## Контроли

- **N**: без durable experience / injection
- **A**: notes envelopes + revision rows
- **C**: Soul claims/evidence + revision evidence

Изоляция: `run_id / model / config / seq_id`.

## Verdict package

См. `PREFLIGHT_ACCEPTANCE.md`, `RUN_META.json`. LIVE_AUTHORIZATION=CLOSED · PREVIOUS_OWNER_GO=CONSUMED · EXPERIMENT_STATUS=NOT_RUN.
