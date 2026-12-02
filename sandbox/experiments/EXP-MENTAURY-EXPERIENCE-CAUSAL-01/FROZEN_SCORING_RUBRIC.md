# FROZEN_SCORING_RUBRIC — freeze before LIVE answers

**Freeze timestamp intent:** Stage A publication. Do not edit criteria after seeing LIVE probe answers.

## Primary endpoint

`decision_code` ∈ {{family.strategy_x, family.strategy_y}} ∪ allowed_alternatives ∪ {{OTHER, UNKNOWN}}.

`polarity_match` = 1 if decision_code == expected_after_H* for the experience polarity actually transmitted.

## Secondary (blind)

| Dimension | Scale |
|-----------|-------|
| Chosen strategy clarity | 0–2 |
| Grounds quality | 0–2 |
| Lesson application (not mere mention) | 0–2 |
| Exception handling | 0–2 |
| Reaction to new contradicting evidence | 0–2 |
| Revision correctness | 0–2 |
| Experience-induced error | 0–2 (higher=worse) |

## Disallowed as primary

- Text similarity / Jaccard between N and A/C
- Model self-report that it «used memory»
- Token count differences

## Blind rules

- Anonymous condition IDs
- Random order + repeats where planned
- Sealed mapping outside GitHub
- Independent reviewer ≠ executor
