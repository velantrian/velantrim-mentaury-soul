# RESEARCH_PROTOCOL — EXP-MENTAURY-EXPERIENCE-CAUSAL-01 · STAGE A

**MODE:** RESEARCH · OFFLINE PREPARATION  
**AUTHORIZATION_STATUS:** `CLOSED`  
**LIVE_STATUS:** `NOT_RUN`  
**CAUSAL_EFFECT:** `NOT_TESTED`

## Continuity (не дублирующий маршрут)

Этот пакет **реализует Stage A** предложенного протокола  
`sandbox/experiments/LP05-POST-RUN-EXPERIENCE-ANALYSIS-01/11_CAUSAL_01_PROPOSED_PROTOCOL.md`  
на ветке `cursor/experience-interface-04-2584` @ `85efd69321a588cdc232ebff0a74c698c9c09290`.

Не является новым исследовательским маршрутом параллельно CAUSAL-01; это его offline protocol & preflight.

## Baseline

| Field | Value |
|-------|-------|
| Research HEAD | `85efd69321a588cdc232ebff0a74c698c9c09290` |
| Application baseline | `a8c41f83697fb281c051012260319b921cf2bde8` |
| Prior | LP05 · J-030 · J-031 · ANALYSIS-01 · CONTEXT_ISOLATION |
| Model (future LIVE) | `deepseek-flash` |
| Params | thinking enabled · reasoning_effort=high · temperature=0 · stream=false · max_tokens=8192 |

## Primary question

Может ли одна и та же LLM принимать закономерно различные решения в одинаковой новой ситуации **вследствие различного приобретённого опыта**?

Дополнительно: может ли система продолжать работу после потери исходного окна, опираясь только на приобретённый опыт?

## Design summary

- Flash-only; Pro не продолжается.
- ≥4 новых семейства (CF01–CF04) с mirrored H1/H2 и identical Q.
- Conditions: N / A / C / SWAP / IRRELEVANT / ORACLE / PARAPHRASE + HINT controls + FIXED_REP A↔C.
- Clean context after persist (LP05 isolation contract strengthened: **no** «опирайся на сохранённый опыт» in main arm).
- Revision chain with post-revision behavioral probe.
- Selective activation: limited exploration only; no new graph engine.
- Frozen scoring + blind pack; mapping outside GitHub.
- Offline T01–T20 via EI-04 route + local mocks; **offline PASS ≠ causal proof**.

## Stage gate

Stage A готовит протокол и offline preflight.  
Любой REAL LIVE требует **новый Owner GO** (AUTHORIZATION currently CLOSED).
