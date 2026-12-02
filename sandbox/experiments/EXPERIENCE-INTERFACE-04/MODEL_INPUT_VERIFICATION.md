# MODEL_INPUT_VERIFICATION

## Order (mandatory)

1. Load visible dialogue turns  
2. Restore durable state when required  
3. Retrieve relevant experience (S2 continuity)  
4. Construct system/user messages  
5. Authorization + budget  
6. Transport send  
7. Receive model response  
8. Parse → admit → persist/revise → verify  

## Provenance

- Dialogue source: corpus jsonl (`ДИАЛОГ:` block)
- Memory: durable notes/Soul (`СОХРАНЁННЫЙ ОПЫТ` / `SOUL CONTEXT`)
- Model output: separate field; never used as original user input for retention of “user text” provenance beyond the constructed prompt

## Evidence

Acceptance **T03/T04/T05/T06**: captured payloads contain dialogue; memory present on S2 A/C; N has none.
