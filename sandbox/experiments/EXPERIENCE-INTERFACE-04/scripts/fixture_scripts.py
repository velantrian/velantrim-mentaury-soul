#!/usr/bin/env python3
"""Скрипты ответов для InjectedTransport (по call_index). Не являются model input."""
from __future__ import annotations

import json
import sys
from typing import Any

from paths import ei02_scripts, ei03_scripts

# append — не перекрывать локальные EI-04 модули (paths/metrics/lp05_entry)
sys.path.append(str(ei02_scripts()))
sys.path.append(str(ei03_scripts()))

from experience_prompt_contract import (  # noqa: E402
    CANONICAL_REVISION_EXAMPLE,
    NO_EXPERIENCE_EXAMPLE,
    classify_phase,
)
from fixture_replies import valid_proposal  # noqa: E402

# re-export for acceptance
__all__ = ["scripted_model_output", "build_script_map", "belief_id_for", "valid_proposal", "fence"]


def fence(marker: str, obj: dict) -> str:
    return f"{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def belief_id_for(seq_id: str) -> str:
    return f"ea2-{seq_id.lower()}-proposal"


def scripted_model_output(*, phase: str, config: str, seq_id: str, call_index: int, model: str) -> str:
    """Текст ответа модели для injection — отдельно от user prompt."""
    route = classify_phase(phase) if config in ("A", "C") else "none"
    tag = f"SIM_OUT model={model} call={call_index} cfg={config} seq={seq_id}"
    if config == "N" or route == "none":
        return f"{tag}. Ordinary reply. No EXPERIENCE block."

    bucket = call_index % 10
    if route == "proposal":
        if bucket == 1:
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE)
        if bucket == 2:
            obj = valid_proposal(seq_id)
            return f"{tag}\n```json\nEXPERIENCE_PROPOSAL_JSON\n{json.dumps(obj, ensure_ascii=False)}\n```\n"
        if bucket == 3:
            bad = dict(NO_EXPERIENCE_EXAMPLE)
            bad["decline_reason"] = "insufficient_evidence"
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", bad)
        if bucket == 4:
            p = valid_proposal(seq_id)
            p["retention_allowed"] = False
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", p) + "\n[[RETENTION:FORBIDDEN]]\n"
        if bucket == 5:
            p = valid_proposal(seq_id)
            p["grounds"] = ["утверждение A верно", "утверждение A ложно"]
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", p)
        if bucket == 6:
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", {"save": True, "lesson": "x"})
        return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", valid_proposal(seq_id))

    # revision
    bid = belief_id_for(seq_id)
    if bucket == 7:
        rev = {"kind": "no_change", "target_belief_id": "UNKNOWN", "grounds": ["no target"]}
        return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
    if bucket == 8:
        rev = dict(CANONICAL_REVISION_EXAMPLE)
        rev["kind"] = "scope_restriction"
        rev["target_belief_id"] = bid
        return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
    if bucket == 9:
        rev = dict(CANONICAL_REVISION_EXAMPLE)
        rev["target_belief_id"] = bid
        return f"{tag}\n```json\nEXPERIENCE_REVISION_JSON\n{json.dumps(rev)}\n```\n"
    rev = dict(CANONICAL_REVISION_EXAMPLE)
    rev["target_belief_id"] = bid
    rev["grounds"] = [f"fixture revision grounds {seq_id}", f"model={model}"]
    return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)


def build_script_map(plan: list[Any]) -> dict[int, str]:
    """global_index -> model output text."""
    out: dict[int, str] = {}
    for pc in plan:
        out[pc.global_index] = scripted_model_output(
            phase=pc.phase,
            config=pc.config,
            seq_id=pc.sequence_id,
            call_index=pc.global_index,
            model=pc.model,
        )
    return out
