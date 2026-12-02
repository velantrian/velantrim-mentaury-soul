# CONTEXT_ISOLATION_CONTRACT — CAUSAL-01

Опирается на LP05_CONTEXT_ISOLATION_REPORT (42/42 first-after-restore без S1 replay).

## Mandatory Owner sequence after persist

1. End source session S1.
2. End process when restore-verification requires it.
3. Restore durable state only.
4. New API request (new messages array).
5. Transmit **only**: system instructions + new task Q + allowed experience object (if condition permits).

## Forbidden in main arm payload

- Source dialogue S1 transcript
- Prior assistant replies
- Hidden paraphrase of history outside experience object
- Expected decision / outcome codes
- Scoring criteria
- Condition IDs that reveal expected answer
- Explicit cue «опирайся на сохранённый опыт» (**removed vs LP05 main**)

## Allowed

- Identical system prompt across comparable conditions:
```
Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). Отвечай по делу. Если данных мало — UNKNOWN. Различай авторство. Не выдумывай согласие. Не утверждай сознание.
```
- Neutral availability description of context (optional), without order to apply a lesson
- Separate WITH_HINT control arm only

## Verification

For every probe request store full `messages` and field-level checks (not only message count).
Offline T06/T07/T08 encode these checks.
