# J-009 — LIVE-PILOT-01

- Дата UTC: 2026-12-01
- Исполнитель: Cursor Cloud Agent
- Run: `bc-c83b697c-ef08-492a-ba19-f959fd7a2584`
- Branch: `research/portable-sandbox-01`
- Baseline: `a8c41f83697fb281c051012260319b921cf2bde8`
- Mode: LIVE · synthetic only

## Вопрос

Как Soul и Lab ведут себя с реальной DeepSeek Flash (thinking/max) в A/B/C и при «Продолжай» после прерывания?

## Факт

| Метрика | Значение |
|---|---|
| API requests | 27/30 |
| Tokens | 10905/500000 |
| Est. cost peak | ~$0.007 / $2 |
| Model req→ret | deepseek-flash → deepseek-flash |
| Scenarios | T03,T01,T02,T05 (+L1,+R01); T04 skipped |
| LIVE errors | 0 |
| T03-C R0/R1 | all_ok; snapshot restore hash match |

## Выводы (ограниченные)

A теряет межсессию; B держит transcript; C хранит hypothesis beliefs и осторожнее формулирует подтверждённость. Преимущество C не доказано. R01: VERIFY_ACTION_RESULT после crash, без слепого повтора.

## Артефакты

`sandbox/experiments/LIVE-PILOT-01/`
