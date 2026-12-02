# Model input verification

1. User payload built from dialogue corpus + durable memory (`prompt_build`).
2. Model fixture replies are **not** copied into user messages.
3. S2 A/C turns include restored experience markers in transport payloads (T04/T05/G02).
4. Config N never injects durable memory (T06).
5. LIVE path uses `call_index=0` and strips `SIM_CALL_INDEX` (P0-07).
