# 09 — Statistical Reconciliation

Исправление неоднозначности J-030: **не обозначать 60 persistence events как 60 первоначальных объектов опыта.**

## Primary evidence (EVIDENCE.jsonl admissions)

| Event | Persisted count |
|-------|----------------:|
| admission_proposal persisted | **32** |
| admission_revision persisted | **28** |
| **Total persistence events** | **60** |

Разложение:

| Slice | Initial persistence | Verified revisions |
|-------|--------------------:|-------------------:|
| Flash | **28** | **26** |
| Pro partial | **4** | **2** |
| Sum | **32** | **28** |

Проверка тождеств:

- Flash initial 28 = 14 A + 14 C proposals (**OBSERVED**).
- Flash verified revisions 26 = 14 A + 12 C (**OBSERVED**; 2 C = `NO_CHANGE_REQUESTED`, not persisted).
- Pro partial initial 4 + verified revisions 2 (**OBSERVED** on completed Pro cells).
- 32 + 28 = **60 persistence events** ≠ 60 initial experience objects.

## Call / success

| Metric | Fraction |
|--------|----------|
| Flash complete | **204/204** |
| Pro success before stop | **17/204 planned Pro cells** (incomplete) |
| External calls | **222/222** attempted under PARTIAL_STOP |
| Full-success rows | **221/222** |
| Truncated | **1/222** |

## Transfer / revision percentages (Flash)

| Metric | Fraction |
|--------|----------|
| Initial experiences A | 14/14 |
| Initial experiences C | 14/14 |
| Revisions accepted A | 14/14 |
| Revisions accepted C | 12/14 |
| Revisions verified A | 14/14 |
| Revisions verified C | 12/14 |
| Transfer restored A+C | 28/28 |

## METRICS.json (Flash cells)

См. proposal.persisted=14 и revision.revision_verified A=14 / C=12 — согласовано с матрицей.
