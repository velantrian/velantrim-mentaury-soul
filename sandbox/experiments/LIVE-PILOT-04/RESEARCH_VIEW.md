# RESEARCH VIEW — LIVE-PILOT-04 · Dialogical Understanding & Continuity

## Question

Что именно добавляет структурированный опыт Mentaury Soul к возможностям базовой LLM по сравнению с обычной текстовой памятью — особенно при изменении обстоятельств?

## What this run can and cannot answer

### Can support (with blind scoring)

- Comparative qualitative reading of N vs A vs C **dialogue outputs** on D01–D12 and M01–M02 (intention, thread, authorship, open questions).
- Transfer/revision language in S2 turns as **textual** behavior.

### Cannot support from durable-state counters alone

- Soul hypothesis/belief persistence vs notes envelopes: **no** `EXPERIENCE_PROPOSAL_JSON` / accepted admissions observed in A/C under LIVE prompts.
- Therefore this run does **not** demonstrate an executed Soul revision cycle on durable state for M01/M02.

## Observation themes (pre-blind; no winner)

1. Intention — models often restated goals/authorship carefully.
2. Thread — S2 answers frequently marked S1 as UNKNOWN when history was withheld (aligned with kill/restore design).
3. Participants / authorship — frequent explicit P1/P2/P3 labeling.
4. Experience formation — narrative journaling common; **structured** adapter JSON rare/absent.
5. Salient circumstances — models listed open decisions; did not package them as adapter proposals.
6. Revision — textual re-prioritization appeared (e.g. D deadlines); not admitted as Soul revisions.
7. Transfer — S2 relied on instructions + any memory channel content actually present.
8. Correction retention — durable correction retention **not evidenced** in sqlite/notes counters.
9. Restore — process/durable boundaries ran; empty belief stores after M checks.
10. M01/M02 — continuous dialogue held; structured save-at-T13 / revise-at-T16 path did not fire via adapter markers.

## Prompt/design note (not a mid-run fix)

Offline fixtures injected EXPERIENCE_* JSON. LIVE system prompts attach EXPERIENCE_INSTR mainly for `proposal_*` / T06-style phases; M `continuous_*-T13` did not receive that instruction block. Combined with free-form model behavior, adapter intake stayed empty. Treat as experimental boundary of the frozen plan, not as silent Soul failure.

## Next scientific step

Independent blind evaluation of `live_execution/BLIND_EVAL_PACK.json` under frozen rubrics; unblind only after scoring.
