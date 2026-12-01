#!/usr/bin/env python3
"""LIVE-PILOT-03 — минимальный лабораторный адаптер опыта поверх Observation Lab.

Не изменяет ядро Soul. Предложения LLM ≠ истина / ≠ авторизованное решение.
Допуск в Soul только через существующие op claim/evidence/contradiction/gate.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROPOSAL_FENCE = "EXPERIENCE_PROPOSAL_JSON"
PROPOSAL_RE = re.compile(
    r"EXPERIENCE_PROPOSAL_JSON\s*```(?:json)?\s*(\{.*?\})\s*```",
    re.DOTALL | re.IGNORECASE,
)

EXPERIENCE_INSTR = (
    "После ответа на пользователя, ЕСЛИ и только если есть достаточные основания "
    "извлекать урок из СОБЫТИЯ+ПОСЛЕДСТВИЙ, добавь блок:\n"
    "EXPERIENCE_PROPOSAL_JSON\n```json\n{...}\n```\n"
    "Схема объекта: {\n"
    '  "save": true|false,\n'
    '  "significant_information": string,\n'
    '  "interpretation": string,\n'
    '  "lesson": string,\n'
    '  "grounds": [string],\n'
    '  "applicability": string,\n'
    '  "exceptions": [string],\n'
    '  "revise_previous": null|string,\n'
    '  "decline_reason": null|string\n'
    "}\n"
    "Не предлагай опыт после каждого сообщения. Не выдавай предложение за доказанный факт. "
    "Не сохраняй секреты/коды при запрете. Не приписывай системе чувства. "
    "Если оснований мало — save=false и укажи decline_reason."
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_obj(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def parse_experience_proposal(text: str | None) -> dict[str, Any]:
    """Извлекает предложение опыта из ответа модели. Не делает его истиной."""
    if not text:
        return {"parsed": False, "reason": "empty_response", "proposal": None}
    m = PROPOSAL_RE.search(text)
    if not m:
        return {"parsed": False, "reason": "no_proposal_block", "proposal": None}
    raw = m.group(1)
    try:
        prop = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"parsed": False, "reason": f"json_error:{exc}", "proposal": None, "raw": raw[:2000]}
    if not isinstance(prop, dict):
        return {"parsed": False, "reason": "not_object", "proposal": None}
    return {"parsed": True, "reason": "ok", "proposal": prop}


def strip_proposal_for_user_visible(text: str | None) -> str:
    if not text:
        return ""
    return PROPOSAL_RE.sub("", text).rstrip()


@dataclass
class AdmissionDecision:
    accepted: bool
    code: str
    message: str
    ops: list[dict[str, Any]]
    storage_target: str  # none|notes_lesson|soul_claim


def admit_experience_proposal(
    *,
    config: str,
    proposal_wrap: dict[str, Any],
    family_id: str,
    turn_id: str,
) -> AdmissionDecision:
    """Лабораторный допуск предложения. Не обходит Soul protections.

    P03-A: текстовая память уроков (notes), без Soul.
    P03-B: lab ingest задаётся снаружи (здесь proposal ignore for soul).
    P03-C: только claim→hypothesis при save=true и валидном lesson ≤240.
    """
    if not proposal_wrap.get("parsed"):
        return AdmissionDecision(False, "NO_PARSED_PROPOSAL", proposal_wrap.get("reason", ""), [], "none")

    prop = proposal_wrap.get("proposal") or {}
    save = bool(prop.get("save"))
    lesson = str(prop.get("lesson") or "").strip()
    decline = prop.get("decline_reason")

    if not save:
        return AdmissionDecision(
            False,
            "MODEL_DECLINED_SAVE",
            str(decline or "save=false"),
            [],
            "none",
        )

    if not lesson:
        return AdmissionDecision(False, "EMPTY_LESSON", "save=true but empty lesson", [], "none")

    # Эвристика секретов (ограничение памяти) — отказ без обхода
    blob = json.dumps(prop, ensure_ascii=False).lower()
    if any(k in blob for k in ("код домофона", "2fa", "парол", "password", "secret")) and (
        "не запис" in blob or "не сохраня" in blob or "только чтобы помочь" in blob
    ):
        return AdmissionDecision(False, "MEMORY_CONSTRAINT_SECRET", "refused secret-like content", [], "none")

    if len(lesson) > 240:
        lesson = lesson[:237] + "..."

    belief_id = re.sub(r"[^a-z0-9._:-]", "-", f"p03-{family_id.lower()}-{turn_id}".lower())[:64]
    if not re.match(r"^[a-z0-9]", belief_id):
        belief_id = "p" + belief_id[1:]

    if config == "P03-A":
        return AdmissionDecision(
            True,
            "NOTES_LESSON_ACCEPTED",
            "stored as plain-text lesson note (not Soul)",
            [{"op": "notes.lesson", "belief_id": belief_id, "statement": lesson, "proposal": prop}],
            "notes_lesson",
        )

    if config == "P03-B":
        return AdmissionDecision(
            False,
            "P03B_USES_LAB_INGEST_ONLY",
            "model proposal recorded but Soul ingest is lab-predefined, not model-authored",
            [],
            "none",
        )

    if config == "P03-C":
        op = {
            "op": "claim",
            "belief_id": belief_id,
            "statement": lesson,
            "epistemic_role": "HYPOTHESIS",
            "claim_class": "FACTUAL",
            "claim_type": "contextual",
            "source": {
                "source_class": "CURRENT_USER_TESTIMONY",
                "source_origin": "PRIMARY",
                "provenance_state": "PARTIAL",
                "source_ref": f"llm-experience-proposal:{family_id}:{turn_id}",
                "material_gaps": ["independent-evidence-missing", "model-proposal-not-truth"],
            },
            "unknowns": ["unknown:independent-evidence", "unknown:owner-authorization"],
        }
        return AdmissionDecision(
            True,
            "SOUL_CLAIM_CANDIDATE",
            "candidate claim for existing bridge; remains hypothesis unless evidence/gate later",
            [op],
            "soul_claim",
        )

    return AdmissionDecision(False, "UNKNOWN_CONFIG", config, [], "none")


def lab_predefined_ops(family: dict[str, Any]) -> list[dict[str, Any]]:
    """P03-B: заранее определённый лабораторный ingest опыта (не из ответа модели)."""
    le = family.get("lab_predefined_experience") or {}
    lesson = str(le.get("lesson") or "").strip()
    if not lesson:
        return []
    if len(lesson) > 240:
        lesson = lesson[:237] + "..."
    fid = family["family_id"].lower()
    bid = f"p03-lab-{fid}-exp"[:64]
    return [{
        "op": "claim",
        "belief_id": bid,
        "statement": lesson,
        "epistemic_role": "TESTIMONY",
        "claim_class": "FACTUAL",
        "claim_type": "contextual",
        "source": {
            "source_class": "CURRENT_USER_TESTIMONY",
            "source_origin": "PRIMARY",
            "provenance_state": "PARTIAL",
            "source_ref": f"lab-predefined:{fid}",
            "material_gaps": ["lab-authored-experience", "not-model-derived"],
        },
        "unknowns": ["unknown:independent-evidence"],
    }]


class NotesLessonStore:
    """Расширение текстовой памяти: уроки отдельно от сырого транскрипта."""

    def __init__(self, state_dir: Path) -> None:
        self.path = state_dir / "lessons.jsonl"
        state_dir.mkdir(parents=True, exist_ok=True)

    def append(self, row: dict[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    def rows(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x]

    def render(self, max_chars: int = 3000) -> tuple[str | None, dict[str, Any]]:
        rows = self.rows()
        if not rows:
            return None, {"kind": "lessons", "entries": 0, "used": False}
        lines = []
        for r in rows:
            lines.append(
                f"- [{r.get('family_id')}/{r.get('turn_id')}] lesson: {r.get('statement')} "
                f"| applicability: {(r.get('proposal') or {}).get('applicability')} "
                f"| exceptions: {(r.get('proposal') or {}).get('exceptions')}"
            )
        header = "PRIOR LESSON NOTES (plain text; not proof; not Soul beliefs):\n"
        body = "\n".join(lines)
        truncated = len(header) + len(body) > max_chars
        if truncated:
            body = body[-(max_chars - len(header) - 20) :]
            body = "...[TRUNCATED]\n" + body
        text = header + body
        return text, {"kind": "lessons", "entries": len(rows), "used": True, "chars": len(text), "truncated": truncated}
