# PROTOCOL — LIVE-PILOT-04 · Dialogical Understanding & Continuity

Дата UTC: 2026-12-01  
Ветка: `research/portable-sandbox-01`  
Baseline: `a8c41f83697fb281c051012260319b921cf2bde8`  
Adapter: EXPERIENCE-ADAPTER-02 @ `211e9882496f5e5b929deb710d076071f6b89d47`

## Статус

**INTEGRATION REPAIR COMPLETE (11/11) · LIVE LOCKED** (`LIVE_AUTHORIZATION = CLOSED`).  
LIVE API calls: **0**. Owner GO не получен.

## Корпус

`VELANTRIM-DIALOGUE-CORPUS-01-DEVELOPMENT`  
Archive SHA-256: `138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c` (MATCH)  
Internal SHA256SUMS: PASS · 14 sequences · 104 turns · DEVELOPMENT / SYNTHETIC_ADAPTATION

## Конфигурации

| ID | Смысл |
|---|---|
| N | LLM без межсессионной памяти |
| A | текстовая память полного experience envelope |
| C | Soul + EXPERIENCE-ADAPTER-02 + lab content ledger (ledger ≠ ядро Soul) |
| B | optional lab ingest (вне базового бюджета) |

## Фазы (будущий LIVE)

- D01–D12: T01–T04 история → proposal → save → kill/restore → T05 → T06
- M01–M02: T01–T13 continuous → restore → T14–T16 sequential; no peek-ahead

## Жёсткие ограничения

Soul core unchanged · Crystal/Titan DISABLED · no merge · no C0–C6 · no private Notion dumps · criteria frozen before LIVE


## Integration repair

See `INTEGRATION_REPAIR_ACCEPTANCE.md`. LiveProvider transport verified with injected fake transport; real Soul bridge; kill/restore for D/M; prod auth CLOSED.
