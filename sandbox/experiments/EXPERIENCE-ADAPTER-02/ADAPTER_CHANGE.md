# ADAPTER_CHANGE — EXPERIENCE-ADAPTER-02

## Назначение

Устранить ограничения экспериментального адаптера LIVE-PILOT-03 перед LIVE-PILOT-04.
Режим: **Bounded Implementation · OFFLINE only**. Soul core не изменялся.

## Изменения (лаборатория)

1. **`scripts/experience_adapter_02.py`**
   - Контракт proposal: `save` обязан быть boolean; валидация типов полей.
   - **Нет молчаливого усечения** lesson: при >240 требуется `lesson_summary` ≤240, иначе отказ `LESSON_EXCEEDS_240_SUMMARY_REQUIRED`.
   - Полный lesson / grounds / applicability / exceptions → существующие Soul `evidence` ops.
   - `EvidenceContentLedger` (lab companion) удерживает evidence content для restore/render; **явно не Soul**.
   - Provenance: `user_testimony` vs `model_proposal` vs `lab_predefined` (source_ref + epistemic_role).
   - Revision proposals: `refine` / `limit_applicability` / `contradict` / `refute` / `no_change` → evidence/contradiction; terminal statuses → отказ без обхода.
   - Privacy: маркеры `[[RETENTION:FORBIDDEN]]`, `SYN_SECRET:`; проверка до notes/Soul/ledger; блокировка `notes.append`.

2. **`scripts/dialogue_sequence.py`**
   - Приём jsonl-последовательностей с author/time/source/text/context.
   - Не загружает конфиденциальные диалоги, не выдумывает реплики.

3. **`scripts/offline_suite.py`**
   - FIXTURE/OFFLINE suite (без LIVE API).

## Не изменено

- `src/mentaury` / application baseline `a8c41f83…`
- Исторические артефакты LIVE-PILOT-03
- Crystal / Titan / C0–C6
