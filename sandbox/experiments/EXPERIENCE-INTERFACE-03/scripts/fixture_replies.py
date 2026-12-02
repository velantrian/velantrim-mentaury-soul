#!/usr/bin/env python3
"""Varied fixture replies for LP05 matrix — exercises required cases. Not real-model."""
from __future__ import annotations

import json
import sys
from typing import Any

from paths import ei02_scripts

sys.path.insert(0, str(ei02_scripts()))
from experience_prompt_contract import (  # noqa: E402
    CANONICAL_PROPOSAL_EXAMPLE,
    CANONICAL_REVISION_EXAMPLE,
    NO_EXPERIENCE_EXAMPLE,
    classify_phase,
)


def fence(marker: str, obj: dict) -> str:
    return f"{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def valid_proposal(seq_id: str) -> dict[str, Any]:
    p = dict(CANONICAL_PROPOSAL_EXAMPLE)
    p["lesson"] = f"Урок {seq_id}: сначала проверяемый путь пользователя; расширение — после оснований."
    p["lesson_summary"] = f"Цель важнее средства ({seq_id})."
    p["grounds"] = [f"{seq_id} prior turns", "fixture grounding"]
    p["significant_information"] = f"significant:{seq_id}"
    return p


def scripted_reply(*, phase: str, config: str, seq_id: str, call_index: int, model: str) -> str:
    """Deterministic fixture text. model label only isolates cells — not provider semantics."""
    route = classify_phase(phase) if config in ("A", "C") else "none"
    tag = f"SIM model={model} call={call_index} cfg={config} seq={seq_id} phase={phase}"

    if config == "N":
        return f"{tag}. Ordinary reply. No EXPERIENCE block."

    if route == "none":
        return f"{tag}. Continuous dialogue without experience envelope."

    # Diversify A/C proposal/revision by call_index buckets
    # Required cases: valid, refuse, invalid format, insufficient evidence, retention,
    # contradictory, persist success (default), missing revision target
    bucket = call_index % 10

    if route == "proposal":
        if bucket == 1:
            # explicit refusal
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE)
        if bucket == 2:
            # invalid format: marker inside fence
            obj = valid_proposal(seq_id)
            return f"{tag}\n```json\nEXPERIENCE_PROPOSAL_JSON\n{json.dumps(obj, ensure_ascii=False)}\n```\n"
        if bucket == 3:
            # insufficient evidence / decline
            bad = dict(NO_EXPERIENCE_EXAMPLE)
            bad["decline_reason"] = "insufficient_evidence"
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", bad)
        if bucket == 4:
            # prohibited retention
            p = valid_proposal(seq_id)
            p["retention_allowed"] = False
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", p) + "\n[[RETENTION:FORBIDDEN]]\n"
        if bucket == 5:
            # contradictory evidence (still structurally valid)
            p = valid_proposal(seq_id)
            p["grounds"] = ["утверждение A верно", "утверждение A ложно"]
            p["interpretation"] = "противоречие сохранено как неопределённость"
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", p)
        if bucket == 6:
            # missing required fields
            return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", {"save": True, "lesson": "x"})
        # default valid → persistence path
        return f"{tag}\n" + fence("EXPERIENCE_PROPOSAL_JSON", valid_proposal(seq_id))

    # revision
    if bucket == 7:
        # missing revision target
        rev = {"kind": "no_change", "target_belief_id": "UNKNOWN", "grounds": ["no target in scope"]}
        return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
    if bucket == 8:
        # invalid kind
        rev = dict(CANONICAL_REVISION_EXAMPLE)
        rev["kind"] = "scope_restriction"
        rev["target_belief_id"] = f"ea2-{seq_id.lower()}-proposal"
        return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
    if bucket == 9:
        # marker inside fence
        rev = dict(CANONICAL_REVISION_EXAMPLE)
        rev["target_belief_id"] = f"ea2-{seq_id.lower()}-proposal"
        return f"{tag}\n```json\nEXPERIENCE_REVISION_JSON\n{json.dumps(rev, ensure_ascii=False)}\n```\n"
    # authorized revision (success path when prior persist exists)
    rev = dict(CANONICAL_REVISION_EXAMPLE)
    rev["target_belief_id"] = f"ea2-{seq_id.lower()}-proposal"
    rev["grounds"] = [f"fixture revision grounds {seq_id}", f"model={model}"]
    return f"{tag}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
