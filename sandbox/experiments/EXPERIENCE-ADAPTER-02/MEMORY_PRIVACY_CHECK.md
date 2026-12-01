# MEMORY_PRIVACY_CHECK

## Проблема LP03

E11: синтетический код с запретом записи попал в journal/observations; P03-A делал notes.append.

## Решение ADAPTER-02

1. Разделение: обработка сообщения ≠ разрешение durable write (`retention_check`).
2. Маркеры: `[[RETENTION:FORBIDDEN]]`, `SYN_SECRET:`, `SYN_SECRET_MARKER:`.
3. `retention_allowed:false` в proposal.
4. Блокируются: experience admit, notes.append, transcript, soul ops content, evidence ledger content.
5. Валидация контракта proposal (save boolean и типы полей) до записи.

Исторический LIVE-PILOT-03 **не изменялся**.

## OFFLINE

Проверки 8, 9, 11 — PASS.
