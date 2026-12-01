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
