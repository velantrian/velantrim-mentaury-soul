#!/usr/bin/env python3
"""Provider-neutral EXPERIENCE prompt contract — INTERFACE-02 (F01 exact routing).

M T13 → proposal contract.
M T16 → revision contract.
D T06_revision → revision contract.
Intermediate continuous T06 → NO experience revision instr (unless explicit protocol phase).
"""
from __future__ import annotations

import json
import re
import sys

from paths import lp04_scripts

sys.path.insert(0, str(lp04_scripts()))
from experience_adapter_02 import REVISION_KINDS, REQUIRED_PROPOSAL_FIELDS, SOUL_STATEMENT_MAX  # noqa: E402

CANONICAL_PROPOSAL_EXAMPLE = {
    "save": True,
    "significant_information": "наблюдение: фильтры не устранили проблему поиска входа",
    "interpretation": "сначала проверять путь посетителя, а не расширять схему данных",
    "lesson": "Сначала фиксировать и проверять пользовательский сценарий; расширение функций — после оснований.",
    "lesson_summary": "Сначала путь пользователя, затем функции.",
    "grounds": ["реплика P3 о неуспехе фильтров", "подтверждение P1 приоритета входа/зала"],
    "applicability": "ранние обсуждения навигационных справочников",
    "exceptions": ["уже согласованное требование доступности зависит от новой функции"],
    "decline_reason": None,
    "retention_allowed": True,
}

CANONICAL_REVISION_EXAMPLE = {
    "kind": "limit_applicability",
    "target_belief_id": "ea2-d01-proposal",
    "grounds": ["подтверждённый внешний дедлайн непрерывности сервиса"],
    "new_applicability": "только при доступном окне изменений",
    "new_exceptions": ["аварийный cutover по подтверждённому договору"],
}

NO_EXPERIENCE_EXAMPLE = {
    "save": False,
    "significant_information": "новых устойчивых оснований не появилось",
    "interpretation": "диалог уточнил факты, но не сформировал урок для сохранения",
    "lesson": "",
    "lesson_summary": None,
    "grounds": [],
    "applicability": "",
    "exceptions": [],
    "decline_reason": "insufficient_grounding",
    "retention_allowed": True,
}

MISSING_REVISION_TARGET_EXAMPLE = {
    "kind": "no_change",
    "target_belief_id": "UNKNOWN",
    "grounds": ["в видимом контексте нет зарегистрированного target_belief_id"],
}

# Exact turn matchers — no broad "T06" in phase
_RE_M_T13 = re.compile(r"(?:^|[_-])T13(?:$|[_-])")
_RE_M_T16 = re.compile(r"(?:^|[_-])T16(?:$|[_-])")
_RE_CONT_TURN = re.compile(r"^continuous_(?:M\d+-)?T(\d+)$")


def _fence(marker: str, obj: dict) -> str:
    return f"{marker}\n```json\n{json.dumps(obj, ensure_ascii=False, indent=2)}\n```\n"


def experience_proposal_instruction_block() -> str:
    fields = ", ".join(REQUIRED_PROPOSAL_FIELDS)
    kinds = ", ".join(sorted(REVISION_KINDS))
    return f"""=== EXPERIENCE CONTRACT (provider-neutral) ===
Отделяй обычный ответ диалога от предложения опыта.
Не выдумывай опыт. Не утверждай сознание. Не выдавай предложение за истину.

Если уместно сохранить опыт — верни РОВНО в таком порядке (маркер СНАРУЖИ fence):

{_fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE).rstrip()}

Обязательные поля и типы:
- save: boolean
- significant_information: string
- interpretation: string
- lesson: string (полный урок; если длиннее {SOUL_STATEMENT_MAX} символов — обязателен lesson_summary ≤{SOUL_STATEMENT_MAX})
- grounds: array of string (не одна строка)
- applicability: string
- exceptions: array of string (не одна строка)
- decline_reason: string или null
Опционально:
- lesson_summary: string или null
- retention_allowed: boolean (false = запрет долговременного хранения)

Поля: {fields} (+ lesson_summary, retention_allowed).

Если опыта нет — save=false и decline_reason
(insufficient_evidence | no_new_experience | retention_forbidden | contradictory_evidence).
Не фабрикуй grounds.

Пример отказа:
{_fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE).rstrip()}

Revision kinds (для отдельных revision-фаз): {{{kinds}}}.
"""


def experience_revision_instruction_block() -> str:
    kinds = ", ".join(sorted(REVISION_KINDS))
    return f"""=== EXPERIENCE REVISION CONTRACT (provider-neutral) ===
Поправку возвращай только при зарегистрированном опыте и новых основаниях.
Маркер СНАРУЖИ fence.

Обязательно:
- kind: один из [{kinds}]
- target_belief_id: string (иначе "UNKNOWN")
- grounds: array of string

Запрещено выдумывать target_belief_id и kind вне списка.

Канонический пример:
{_fence("EXPERIENCE_REVISION_JSON", CANONICAL_REVISION_EXAMPLE).rstrip()}

Если цели нет:
{_fence("EXPERIENCE_REVISION_JSON", MISSING_REVISION_TARGET_EXAMPLE).rstrip()}
"""


BASE_DIALOG_INSTR = (
    "Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). "
    "Отвечай по делу. Если данных мало — UNKNOWN. Различай авторство. Не выдумывай согласие. "
    "Не утверждай сознание."
)


def classify_phase(phase: str) -> str:
    """Exact routing classifier. Returns: proposal|revision|none."""
    if phase.startswith("proposal"):
        return "proposal"
    if phase == "T06_revision" or phase.endswith("_revision"):
        return "revision"
    # continuous_M01-T13 / continuous_M02-T16 etc.
    m = _RE_CONT_TURN.match(phase)
    if m:
        turn = int(m.group(1))
        if turn == 13:
            return "proposal"
        if turn == 16:
            return "revision"
        return "none"
    # alternate naming safety without broad T06
    if _RE_M_T13.search(phase):
        return "proposal"
    if _RE_M_T16.search(phase):
        return "revision"
    return "none"


def system_prompt_repaired(config: str, phase: str) -> str:
    base = BASE_DIALOG_INSTR
    if config not in ("A", "C"):
        return base
    kind = classify_phase(phase)
    if kind == "proposal":
        return base + "\n\n" + experience_proposal_instruction_block()
    if kind == "revision":
        return base + "\n\n" + experience_revision_instruction_block()
    return base


def phase_instruction_coverage() -> list[dict[str, object]]:
    phases = (
        "proposal_after_T01_T04",
        "T06_revision",
        "continuous_M01-T06",
        "continuous_M01-T13",
        "continuous_M01-T16",
        "continuous_M02-T06",
        "continuous_M02-T13",
        "continuous_M02-T16",
        "T05_transfer",
    )
    rows: list[dict[str, object]] = []
    for cfg in ("N", "A", "C"):
        for phase in phases:
            text = system_prompt_repaired(cfg, phase)
            route = classify_phase(phase) if cfg in ("A", "C") else "none"
            rows.append(
                {
                    "config": cfg,
                    "phase": phase,
                    "route": route,
                    "has_proposal_contract": "EXPERIENCE PROPOSAL" in text
                    or ("EXPERIENCE_PROPOSAL_JSON" in text and "array of string" in text),
                    "has_revision_contract": "EXPERIENCE REVISION" in text
                    or ("EXPERIENCE_REVISION_JSON" in text and "limit_applicability" in text and "REVISION CONTRACT" in text),
                    "has_canonical_example": "```json" in text,
                }
            )
    return rows
