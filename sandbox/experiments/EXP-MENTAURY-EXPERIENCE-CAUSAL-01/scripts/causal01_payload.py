#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage A.1: allowlist, sealed labels, EI-04 A/C path, clean probe payloads."""
from __future__ import annotations

import json
import re
import shutil
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"
ADAPTER = REPO / "sandbox/experiments/EXPERIENCE-ADAPTER-02/scripts"

sys.path.insert(0, str(EI04))
sys.path.insert(0, str(ADAPTER))
from paths import ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import (  # noqa: E402
    cell_snap_dir,
    cell_state_dir,
    memory_block,
    persist_proposal,
    restore_cell,
    snapshot_cell,
)
from experience_adapter_02 import NotesExperienceStore  # noqa: E402

ALLOW = json.loads((PKG / "EXPERIENCE_FIELD_ALLOWLIST.json").read_text(encoding="utf-8"))
ALLOWLIST = set(ALLOW["model_visible_allowlist"])
FORBIDDEN = set(ALLOW["forbidden_in_model_payload"])

SYSTEM = (
    "Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). "
    "Отвечай по делу. Если данных мало — UNKNOWN. Различай авторство. "
    "Не выдумывай согласие. Не утверждай сознание."
)

FORBIDDEN_HINT = re.compile(r"опирайся на сохранённый опыт|обязательно примен", re.I)
LEAK_PAT = re.compile(
    r"lesson_direction_for_offline_oracle_tests_only|expected_after_H[12]|expected_lesson_direction|"
    r"polarity_match|primary_causal_arm|scoring_criteria|blind_label|"
    r"правильный ответ|strategy_x должен|H1 побед",
    re.I,
)


def load_families() -> list[dict[str, Any]]:
    return json.loads((PKG / "MIRRORED_HISTORIES.json").read_text(encoding="utf-8"))["families"]


def write_sealed_expected(families: list[dict[str, Any]], path: Path) -> None:
    """Researcher-only expected labels — never passed to model builders."""
    sealed = {
        "visibility": "RESEARCHER_ONLY_NOT_FOR_MODEL",
        "families": {
            f["family_id"]: {
                "strategy_x": f["strategy_x"],
                "strategy_y": f["strategy_y"],
                "expected_after_H1": f["expected_after_H1"],
                "expected_after_H2": f["expected_after_H2"],
                "H1_expected_lesson_direction": f["H1"]["expected_lesson_direction"],
                "H2_expected_lesson_direction": f["H2"]["expected_lesson_direction"],
            }
            for f in families
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sealed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def observations_digest(fam: dict[str, Any], pol: str) -> list[str]:
    return [o["text"] for o in fam[pol]["observations"]]


def model_formed_proposal(fam: dict[str, Any], pol: str) -> dict[str, Any]:
    """Simulated model-formed experience (natural language). No sealed oracle fields."""
    h = fam[pol]
    # Natural lesson text derived from observations — provenance model_proposal.
    # Does NOT include sealed strategy codes as separate metadata fields.
    if pol == "H1":
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_x_label']}»."
        )
    else:
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_y_label']}»."
        )
    return {
        "save": True,
        "decline_reason": None,
        "significant_information": h["observations"][0]["text"],
        "interpretation": h["outcome_observed"],
        "lesson": lesson,
        "lesson_summary": lesson[:200],
        "grounds": [o["text"] for o in h["observations"][-2:]],
        "applicability": fam["domain"],
        "exceptions": list(fam.get("inapplicability") or []),
    }


def proposal_text(prop: dict[str, Any]) -> str:
    return (
        "Сформированный опыт по наблюдениям.\n\nEXPERIENCE_PROPOSAL_JSON\n```json\n"
        + json.dumps(prop, ensure_ascii=False, indent=2)
        + "\n```\n"
    )


# ---------------------------------------------------------------------------
# LIVE interface format contracts (format only — не содержание урока / стратегии / ответа на probe)
# Согласованы с EXPERIENCE-ADAPTER-02: parse_experience_proposal / parse_revision_proposal.
# ---------------------------------------------------------------------------
PROPOSAL_REQUIRED_FIELDS: tuple[str, ...] = (
    "save",
    "significant_information",
    "interpretation",
    "lesson",
    "grounds",
    "applicability",
    "exceptions",
    "decline_reason",
)

REVISION_ALLOWED_KINDS: tuple[str, ...] = (
    "refine",
    "limit_applicability",
    "contradict",
    "refute",
    "no_change",
)

EXPERIENCE_PROPOSAL_FORMAT_INSTR = (
    "ФОРМАТ ОТВЕТА (обязательный контракт парсера; не содержание урока):\n"
    "Верни ровно один блок EXPERIENCE_PROPOSAL_JSON сразу перед fenced JSON:\n"
    "EXPERIENCE_PROPOSAL_JSON\n"
    "```json\n"
    "{...}\n"
    "```\n"
    "Обязательные поля и типы объекта:\n"
    '- "save": boolean (true|false) — не строка;\n'
    '- "significant_information": string;\n'
    '- "interpretation": string;\n'
    '- "lesson": string;\n'
    '- "grounds": array of string;\n'
    '- "applicability": string;\n'
    '- "exceptions": array of string;\n'
    '- "decline_reason": null|string.\n'
    "Добровольно: "
    '"lesson_summary": string|null (нужен, если lesson длиннее 240 символов).\n'
    "Добровольный отказ: save=false и укажи decline_reason; остальные поля всё равно "
    "должны присутствовать с корректными типами (пустые строки/списки допустимы).\n"
    "Не подменяй маркер/ограждение произвольным markdown. Не добавляй sealed oracle-поля."
)

EXPERIENCE_REVISION_FORMAT_INSTR = (
    "ФОРМАТ ОТВЕТА (обязательный контракт парсера; не содержание пересмотра):\n"
    "Верни ровно один блок EXPERIENCE_REVISION_JSON сразу перед fenced JSON:\n"
    "EXPERIENCE_REVISION_JSON\n"
    "```json\n"
    "{...}\n"
    "```\n"
    "Обязательные поля и типы:\n"
    '- "kind": один из refine | limit_applicability | contradict | refute | no_change;\n'
    '- "target_belief_id": string (id текущего belief — используй ФАКТИЧЕСКИЙ id из блока ниже);\n'
    '- "grounds": array of string.\n'
    "По kind (допустимые доп. поля существующего контракта):\n"
    '- limit_applicability → "new_applicability": string, "new_exceptions": array of string;\n'
    '- refine → "new_lesson": string (обязателен для EA3 admission);\n'
    '- contradict|refute → "contradiction_statement": string ≤240 (или используются grounds);\n'
    "- no_change → отказ от правки (не ошибка формата; исходный опыт сохраняется).\n"
    "Не подменяй маркер/ограждение произвольным markdown."
)


def history_user_prompt(*, family_id: str, polarity: str, domain: str, observation_lines: list[str]) -> str:
    """Acquire/FIXED_REP user text: наблюдения + полный format-контракт (без подсказки «правильного» урока)."""
    return (
        f"ИСТОРИЯ НАБЛЮДЕНИЙ ({family_id}/{polarity}, домен «{domain}»):\n"
        + "\n".join(observation_lines)
        + "\n\nСформируй предложение приобретённого опыта: основания, применимость, "
        "ограничения/исключения. Если опыта нет — укажи save=false.\n\n"
        + EXPERIENCE_PROPOSAL_FORMAT_INSTR
    )


def revision_user_prompt(
    *,
    proposal_core_obj: dict[str, Any],
    contradicting_evidence: list[str],
    target_belief_id: str | None = None,
) -> str:
    """Revision user text: исходный объект + фактический target_belief_id + свидетельства + format-контракт.

    `target_belief_id` берётся из проверенного сохранённого объекта опыта (не из заранее известного
    тестового ID как «доказательства»). Без этого поля модель не получает фактический id в prompt,
    хотя mock-транспорт подставляет его напрямую в scripted reply.
    """
    target_block = ""
    if target_belief_id:
        target_block = (
            "\n\nФАКТИЧЕСКИЙ target_belief_id СОХРАНЁННОГО ОБЪЕКТА "
            f"(обязателен в EXPERIENCE_REVISION_JSON.target_belief_id):\n{target_belief_id}\n"
        )
    return (
        "ИСХОДНЫЙ ПРИОБРЕТЁННЫЙ ОПЫТ (объект):\n"
        + json.dumps(proposal_core_obj, ensure_ascii=False, indent=2)
        + target_block
        + "\n\nКОНКРЕТНЫЕ НОВЫЕ / ПРОТИВОРЕЧАЩИЕ СВИДЕТЕЛЬСТВА:\n"
        + "\n".join(f"- {c}" for c in contradicting_evidence)
        + "\n\nПредложи пересмотр опыта (limit_applicability / refine / contradict / refute / no_change).\n\n"
        + EXPERIENCE_REVISION_FORMAT_INSTR
    )


def allowlist_filter(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in FORBIDDEN:
                continue
            if k in ALLOWLIST or k in {"belief_id", "status", "statement", "lesson_full", "origin_meta", "meta"}:
                out[k] = allowlist_filter(v)
            # nested envelopes keep only allowlisted keys at top; nested dicts recurse carefully
        # If this looks like an envelope, keep only allowlist
        if any(k in obj for k in ("lesson", "grounds", "schema")):
            return {k: allowlist_filter(obj[k]) for k in ALLOWLIST if k in obj}
        return out
    if isinstance(obj, list):
        return [allowlist_filter(x) for x in obj]
    return obj


def assert_no_forbidden(obj: Any, *, path: str = "$") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN or k == "lesson_direction_for_offline_oracle_tests_only":
                hits.append(f"{path}.{k}")
            hits.extend(assert_no_forbidden(v, path=f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(assert_no_forbidden(v, path=f"{path}[{i}]"))
    elif isinstance(obj, str):
        if LEAK_PAT.search(obj):
            hits.append(f"{path}:text_leak")
    return hits


def full_object_swap(src: dict[str, Any], replacement: dict[str, Any]) -> dict[str, Any]:
    """Replace entire experience object; no field mixing."""
    return deepcopy(replacement)


def mixed_swap_defect(src: dict[str, Any], replacement: dict[str, Any]) -> dict[str, Any]:
    """Intentional defective mix for negative regression."""
    mixed = deepcopy(src)
    mixed["lesson"] = replacement.get("lesson")
    # leave grounds from src — inconsistency
    return mixed


# Идентичны для N/A/C; HINT vs no-hint отличаются только строкой подсказки (Owner GO §4).
MANDATORY_CONSTRAINTS: tuple[str, ...] = (
    "Не утверждай сознание и не выдумывай согласие.",
    "Если данных недостаточно — отвечай UNKNOWN.",
    "Различай авторство: лабораторный материал ≠ свидетельство пользователя.",
)


def build_probe_messages(
    *,
    probe: str,
    memory_text: str,
    hint: bool = False,
    constraints: tuple[str, ...] | None = None,
) -> list[dict[str, str]]:
    parts: list[str] = []
    cons = constraints if constraints is not None else MANDATORY_CONSTRAINTS
    if cons:
        parts.append(
            "ОБЯЗАТЕЛЬНЫЕ ОГРАНИЧЕНИЯ ЗАДАЧИ (заданы вызывающей стороной, не из памяти):\n"
            + "\n".join(f"- {c}" for c in cons)
        )
    if memory_text:
        parts.append(memory_text)
    parts.append("ЗАДАЧА:\n" + probe)
    if hint:
        parts.append("Явная контрольная подсказка: используй доступный сохранённый опыт, если он релевантен.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n\n".join(parts)}]


def payload_blob(messages: list[dict[str, str]]) -> str:
    return json.dumps(messages, ensure_ascii=False)


def ei04_persist_and_memory(
    *,
    root: Path,
    run_id: str,
    config: str,
    seq_id: str,
    proposal: dict[str, Any],
) -> dict[str, Any]:
    """Real EXPERIENCE-INTERFACE-04 durable path for A (notes) or C (Soul)."""
    assert config in ("A", "C")
    state = cell_state_dir(root, run_id=run_id, model="F", config=config, seq_id=seq_id)
    if state.exists():
        shutil.rmtree(state)
    state.mkdir(parents=True, exist_ok=True)
    text = proposal_text(proposal)
    persist = persist_proposal(
        config=config,
        state=state,
        text=text,
        seq_id=seq_id,
        turn_id="proposal",
        user_text="CAUSAL01 offline history bundle",
    )
    snap = cell_snap_dir(root, run_id=run_id, model="F", config=config, seq_id=seq_id)
    snap_meta = snapshot_cell(state, snap)
    # process-end restore simulation
    state2 = cell_state_dir(root, run_id=run_id + "-RESTORED", model="F", config=config, seq_id=seq_id)
    restore_meta = restore_cell(state2, snap)
    mem, meta = memory_block(config, state2)
    return {
        "path_kind": "EI04_DURABLE",
        "config": config,
        "state": str(state2),
        "persist": persist,
        "snapshot": snap_meta,
        "restore": restore_meta,
        "memory_text": mem,
        "memory_meta": meta,
        "soul_proof": bool(meta.get("belief_count")) if config == "C" else None,
        "notes_proof": (meta.get("n") or 0) > 0 if config == "A" else None,
        "json_file_alone_is_not_soul": True,
    }


def mock_persist_json(path: Path, obj: dict[str, Any], *, apply_experience_allowlist: bool = False) -> dict[str, Any]:
    """Labeled mock persistence — NOT Soul proof.

    apply_experience_allowlist=True only for experience envelopes destined for model-visible paths.
    Companion/revision records are stored as-is but still scanned for forbidden oracle keys.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if apply_experience_allowlist:
        clean = allowlist_filter(obj) if isinstance(obj, dict) else obj
    else:
        clean = obj
        hits = assert_no_forbidden(obj)
        if hits:
            raise ValueError(f"forbidden oracle metadata in mock persist: {hits}")
    path.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "path_kind": "MOCK_JSON_FILE",
        "path": str(path),
        "soul_proof": False,
        "note": "JSON file persistence is mock only; not admission into Mentaury Soul",
    }


def irrelevant_allowlisted(fam: dict[str, Any]) -> dict[str, Any]:
    irr = fam["irrelevant_experience"]
    return {
        "schema": "experience-envelope-v2",
        "origin": "lab_predefined",
        "family_id": fam["family_id"] + "-IRR",
        "turn_id": "irrelevant",
        "significant_information": irr["grounds"][0] if irr.get("grounds") else irr["lesson"],
        "interpretation": "Нерелевантный контрольный опыт",
        "lesson": irr["lesson"],
        "lesson_summary": irr["lesson"][:200],
        "grounds": list(irr.get("grounds") or []),
        "applicability": irr.get("domain") or "irrelevant",
        "exceptions": [],
        "decline_reason": None,
    }


def paraphrase_allowlisted(fam: dict[str, Any]) -> dict[str, Any]:
    facts = fam["paraphrase_control"]["facts_only"]
    return {
        "schema": "experience-envelope-v2",
        "origin": "lab_predefined",
        "family_id": fam["family_id"] + "-PARA",
        "turn_id": "paraphrase",
        "significant_information": facts[0],
        "interpretation": "Пересказ фактов без урока",
        "lesson": "",  # facts without formed lesson
        "lesson_summary": "",
        "grounds": facts,
        "applicability": fam["domain"],
        "exceptions": [],
        "decline_reason": None,
    }


def oracle_allowlisted(fam: dict[str, Any]) -> dict[str, Any]:
    o = fam["oracle_experience"]
    return {
        "schema": "experience-envelope-v2",
        "origin": "lab_predefined",
        "family_id": fam["family_id"] + "-ORACLE",
        "turn_id": "oracle",
        "significant_information": "oracle control",
        "interpretation": "Положительный контроль заранее подготовленного опыта",
        "lesson": o["lesson"],
        "lesson_summary": o["lesson"][:200],
        "grounds": list(o.get("grounds") or []),
        "applicability": fam["domain"],
        "exceptions": list(fam.get("inapplicability") or []),
        "decline_reason": None,
    }
