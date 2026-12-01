# Фактические результаты проверок при передаче (хост отправителя; НЕ второй хост)
- Дата (UTC): 2026-11-30 · Python 3.13.18 · git 2.43.0 · Linux 6.18 · Soul `a8c41f83…` (чистый до и после: `git status --porcelain --ignored` пуст, `__pycache__` 0)
- Архив: sha256 `8e700f26bdc2a4166a37127c54dddcaa7af780da50c395e15b5cd23420f27678`; распаковка в чистый каталог → `sha256sum -c SHA256SUMS` = **CHECKSUMS_OK**.
- `python3.13 -B -m unittest tests.test_smoke tests.test_episode_smoke` из распакованной копии: **Ran 29 tests … OK** (17 базовых + 12 расширения; режим FIXTURE; сеть заблокирована guard'ом).
- `obslab state --config C --lab-root examples/lab_data --state-name EX-T04-C --verify`: `"all_ok": true`; 2 потока, R0/R1 ok (5 и 6 событий); `snapshot_hash sha256:c876669c893c7d6874b8bbb32f05458f39826e7298faf2da09be40a1b3ce5f53`.
- `obslab episode compare R01 --crash-at after_action_started`: RESUME-A/B → `VERIFY_ACTION_RESULT`/`MEDIUM`; parity True (44 атома); хэши журнала до хода идентичны; критерии PREREGISTERED; ошибок 0.
- Снимок демо-состояния (`tools/snapshot_state.py`) → `sha256sum -c` OK → `state --verify` на восстановленной копии: `all_ok: true`, тот же `snapshot_hash`.
Ограничение: все результаты — FIXTURE, на одном хосте. Реальных API-вызовов: 0. Восстановление на втором хосте: NOT_VERIFIED.
