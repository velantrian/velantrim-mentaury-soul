# EXPERIENCE-INTERFACE-04 — FINAL CORRECTION + LP05 BLOCKER CLOSURE

Режим: **BOUNDED OFFLINE**. External API = **0**. Новый исследовательский этап **не** создавался.

См. также `LP05_BLOCKER_CLOSURE.md` / журнал `J-028`.

## Вердикт

**READY_FOR_INDEPENDENT_ACCEPTANCE**

- Engineering readiness: **22/22** + Gate-02 **7/7** + P0 regressions **7/7** + A01–A10 **10/10**
- Fixture matrix: **408/408**
- Scientific validation: **NOT_TESTED**
- LIVE_AUTHORIZATION = **CLOSED**
- PREVIOUS_OWNER_GO = **CONSUMED**
- EXPERIMENT_STATUS = **NOT_RUN**

## BASE / HEAD

| Поле | Значение |
|------|----------|
| Exact BASE (blocker closure) | `d55f305799666552bd0f022413030362ed4e829d` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Branch | `cursor/experience-interface-04-2584` |
| Journal | `J-028` |

## P0 corrections closed

| ID | Исправление |
|----|-------------|
| P0-01 | `NetworkLiveTransport` = LP04/obslab Chat Completions shape + pluggable `http_transport`; без безусловного `NETWORK_BLOCKED`; реальная сеть только `allow_network` |
| P0-02 | Append-only `EVIDENCE.jsonl`: messages, raw, output, model IDs, usage, HTTP, timestamps, admission |
| P0-03 | `reserve_run_dir` atomic; no `rmtree` existing run_id; Owner GO single-use registry |
| P0-04 | `budget.conservative_next_call_reserve` от запроса+max_tokens+тарифов; pre-call; retries=0 |
| P0-05 | Target eligibility до мутации; `STATEMENT_PRESERVED_OPS_OK` ≠ verified; Soul/ledger readback |
| P0-06 | `corpus_verify` content hash + pin; LIVE требует clean application checkout |
| P0-07 | Fixture pass требует `external_api==0`; LIVE pass — по completed; no fixture markers in LIVE body |

## Entry

```bash
python3 scripts/lp05_entry.py --transport injected_authorized --run-id LP05-…
python3 scripts/lp05_entry.py --transport fixture
python3 scripts/lp05_entry.py --transport real_live   # offline: network refused without Owner GO
```

Offline Gate-02 ≠ scientific / real-model validation.
