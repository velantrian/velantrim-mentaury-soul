# FINAL LAUNCH READINESS — LIVE-PILOT-04

UTC: 2026-12-01T20:06:43Z
BASE: `663db34ad7b2de8edbb26e863901a643c6dc7206`
HEAD: `663db34ad7b2de8edbb26e863901a643c6dc7206`
Application baseline: `a8c41f83697fb281c051012260319b921cf2bde8`

**LAUNCH_READINESS = `READY_FOR_OWNER_GO`**
**Readiness: 100%** — 7/7 pre-launch checks PASS; executable route + gate closure complete; LIVE_AUTHORIZATION remains CLOSED pending Owner GO; blind key sealed offline with random mapping; API secret present; corpus/scoring unchanged.

LIVE_AUTHORIZATION: **CLOSED** · OWNER_GO: **FALSE** · External API: **0**
Crystal/Titan: **DISABLED** · C0–C6: **NOT_TESTED** · Merge: **forbidden**

## Configuration

- MODEL=`deepseek-flash` · THINKING=enabled · REASONING_EFFORT=max · TEMPERATURE=0
- CONFIGS: N (no memory) / A (text memory) / C (Soul+EA02+Lab Ledger)
- SCENARIOS: D01–D12, M01–M02 · PLANNED_CALLS=204 · retries=0 · budget≤$10

## Research question

Что именно добавляет структурированный опыт Soul к способностям базовой LLM по сравнению с обычной текстовой памятью?

Не считать память доказательством понимания. Не считать результаты доказательством сознания.

## Pre-launch checks

| ID | Status |
|---|---|
| `01_head_and_application_baseline` | **PASS** |
| `02_corpus_and_scoring_unchanged` | **PASS** |
| `03_environment_and_clean_live_run` | **PASS** |
| `04_api_secret_present_no_disclosure` | **PASS** |
| `05_fixture_vs_real_live_separation` | **PASS** |
| `06_blind_eval_random_offline_ready` | **PASS** |
| `07_journals_capability_prod_closed` | **PASS** |

Итог проверок: **7/7**

## REAL_LIVE authorization template

- Offline (closed): `/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-04_REAL_LIVE_TEMPLATE.json`
- Pointer: `REAL_LIVE_AUTH_TEMPLATE_POINTER.json`
- `owner_go=false`, `live_authorization=CLOSED`, `authorization_class=REAL_LIVE`
- Planned `run_id`: `LP04-LIVE-20261201A`

## Future launch command (after Owner GO activation of template)

```bash
python3 sandbox/experiments/LIVE-PILOT-04/scripts/pilot04_runner.py live --run-id LP04-LIVE-20261201A --auth /home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-04_REAL_LIVE_TEMPLATE.json
```

## Blind evaluation

- Random LIVE mapping generated at prep; sealed offline; not in GitHub.
- Historical fixture evidence preserved; historical α/β/γ maps forbidden for LIVE.
- Structure pack: `final_launch/BLIND_EVAL_PACK_STRUCTURE.json` (no mapping / no N·A·C ids).

## Limitations

- LIVE_AUTHORIZATION=CLOSED; Owner GO not granted — network LIVE not activated.
- DURABLE_STATE_BOUNDARY: on-disk wipe+copy; runner process is not OS-restarted.
- Blind LIVE key is offline; evaluators must not receive mapping until scoring complete.
- Historical fixture blind maps (α/β/γ) are disclosed in old evidence — forbidden for LIVE unblinding.
- C0–C6 NOT_TESTED; Crystal/Titan DISABLED; merge forbidden.
- Memory/experience outcomes are not proof of understanding or consciousness.

STOP. Awaiting Owner GO. Do not call external API from this preparation.
