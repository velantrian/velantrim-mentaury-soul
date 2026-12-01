# LIMITATIONS — LIVE-PILOT-04 (prep)

1. LIVE не выполнялся.
2. Корпус DEVELOPMENT / synthetic; не HOLDOUT; частично решаем общими знаниями модели.
3. M-цепочки оценивать отдельно от D (специфичные решения/смены обстоятельств).
4. Soul claim ≤240; полный текст через evidence + lab ledger.
5. Terminal reconsideration NOT_IMPLEMENTED.
6. Базовый бюджет без optional B.
7. EVALUATION_CANDIDATES — для оценщика, не для модели.
8. Приватные оригиналы Notion не загружались и не публикуются.


## DURABLE_STATE_BOUNDARY (execution fix)

Restore выполняет wipe+copy on-disk state. Runner process сам по себе не перезапускается. Фактическая граница процесса проверяется `subprocess_state_probe` (новый PID открывает sqlite).
Не заявлять OS process restart runner-а.

## FINAL EXECUTABLE ROUTE

- `cmd_live` после успешной авторизации вызывает тот же `run_execution_suite` (204), что и fixture.
- `--transport-fixture`: `LiveProvider` + injected transport; external API = 0; layout в `AUTHORIZED_FIXTURE/`.
- Без `--transport-fixture`: real network LIVE; существующий LIVE evidence по `run_id` нельзя reuse/delete.
- Production `LIVE_AUTHORIZATION` остаётся CLOSED до отдельного Owner GO.
- Blind mapping хранится только в sealed key, не в публичном pack.

## FINAL GATE CLOSURE

- `authorization_class=FIXTURE` и `REAL_LIVE` разделены. FIXTURE без `--transport-fixture` → отказ **до** сети.
- Новый LIVE blind mapping sealed offline (`secrets-never-commit/LIVE-PILOT-04-BLIND-LIVE/`); в GitHub только pointer `BLIND_LIVE_KEY_OFFLINE.json`.
- Исторические fixture blind evidence (execution_acceptance / final_executable_route / integration_repair) сохранены.

## FINAL LAUNCH PREPARATION

- LIVE blind mapping генерируется случайно при подготовке (`live_blind_eval.generate_random_live_mapping`); фиксированный mapping удалён из нового исполнительного маршрута.
- Исторические α/β/γ maps запрещены для LIVE unblinding.
- REAL_LIVE auth template offline: `owner_go=false`, `live_authorization=CLOSED` до Owner GO.
- Память/опыт ≠ доказательство понимания/сознания.
