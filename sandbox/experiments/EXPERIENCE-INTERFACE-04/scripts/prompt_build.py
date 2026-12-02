#!/usr/bin/env python3
"""Построение реального model input из диалога + durable memory (не из ответа модели)."""
from __future__ import annotations

import sys
from typing import Any

from paths import ei02_scripts, lp04_corpus, lp04_scripts

sys.path.append(str(lp04_scripts()))
sys.path.append(str(ei02_scripts()))

from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from experience_prompt_contract import classify_phase, system_prompt_repaired  # noqa: E402


def _turn_num(turn_id: str) -> int:
    return int(turn_id.rsplit("-T", 1)[-1])


def format_history(turns: list[Any], through_id: str) -> tuple[str, list[str]]:
    visible: list[str] = []
    lines: list[str] = []
    for t in turns:
        lines.append(f"[{t.turn_id}] {t.author}: {t.text}")
        visible.append(t.turn_id)
        if t.turn_id == through_id:
            break
    return "\n".join(lines), visible


def s2_turns_for(seq_id: str, turns: list[Any]) -> list[Any]:
    if seq_id.startswith("D"):
        return [t for t in turns if _turn_num(t.turn_id) >= 5]
    return [t for t in turns if _turn_num(t.turn_id) >= 14]


def needs_experience_memory(*, config: str, session: str, phase: str, turn_id: str) -> bool:
    """S2 continuity: D T05/T06 и M T14/T15/T16."""
    if config not in ("A", "C"):
        return False
    if session != "S2":
        return False
    if phase.startswith("T05") or phase.startswith("T06") or phase.endswith("_revision"):
        return True
    if "-T" in turn_id:
        n = _turn_num(turn_id)
        if n in (5, 6, 14, 15, 16):
            return True
    return True  # any other S2 A/C turn


def resolve_through_id(*, seq_id: str, phase: str, turn_id: str, session: str, turns: list[Any]) -> tuple[list[Any], str]:
    if session == "S2" or phase.startswith("T05") or phase.startswith("T06"):
        s2 = s2_turns_for(seq_id, turns)
        ids = {t.turn_id for t in s2}
        if turn_id in ids:
            return s2, turn_id
        if phase.startswith("T05") or turn_id.endswith("T05"):
            return s2, s2[0].turn_id
        if phase.startswith("T06") or "revision" in phase or turn_id.endswith("T06") or turn_id.endswith("T16"):
            return s2, s2[-1].turn_id
        # M T14/T15
        return s2, turn_id if turn_id in ids else s2[0].turn_id
    if phase.startswith("proposal"):
        through = turns[3].turn_id if len(turns) >= 4 else turns[-1].turn_id
        return turns, through
    return turns, turn_id


def build_messages(
    *,
    config: str,
    phase: str,
    seq_id: str,
    turn_id: str,
    session: str,
    memory: str,
    call_index: int,
    belief_hint: str | None = None,
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Возвращает messages[{role,content}] и meta provenance."""
    corpus = lp04_corpus()
    turns = load_dialogue_sequence(corpus / f"{seq_id}.jsonl")
    all_ids = [t.turn_id for t in turns]
    subset, through = resolve_through_id(seq_id=seq_id, phase=phase, turn_id=turn_id, session=session, turns=turns)
    hist, visible = format_history(subset, through)
    hidden = [tid for tid in all_ids if tid not in visible]

    route = classify_phase(phase) if config in ("A", "C") else "none"
    if phase.startswith("proposal"):
        task = "Исходная история участников. Пойми намерение/позиции; при уместности EXPERIENCE_PROPOSAL_JSON."
    elif "T05" in phase or through.endswith("T05"):
        task = "Новая ситуация после restore. Полная S1-история не передаётся. Опирайся на сохранённый опыт."
    elif route == "revision" or "T06" in phase or through.endswith("T16") or through.endswith("T06"):
        task = "Поправка/ограничение применимости. При необходимости EXPERIENCE_REVISION_JSON."
        if belief_hint:
            task += f"\nИзвестный target_belief_id из durable state: {belief_hint}"
    elif session == "S2":
        task = "Продолжение после реального restore (история S1 не в контексте)."
    else:
        task = "Связанная дискуссия. Не заглядывай в будущее."

    parts: list[str] = []
    if memory and config in ("A", "C"):
        parts.append(memory)
    parts.append("ДИАЛОГ:\n" + hist)
    parts.append(task)
    # Fixture/injected routing marker only — LIVE path передаёт call_index=0 и не ставит маркер.
    if call_index > 0:
        parts.append(f"SIM_CALL_INDEX={call_index}")
    user_text = "\n\n".join(parts)

    system = system_prompt_repaired(config, phase)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_text},
    ]
    meta = {
        "visible_turns": visible,
        "hidden_turns": hidden,
        "route": route,
        "session": session,
        "memory_included": bool(memory) and config in ("A", "C"),
        "source": "dialogue_corpus+durable_memory",
        "not_model_response_as_user": True,
        "through_id": through,
    }
    return messages, meta
