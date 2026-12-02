#!/usr/bin/env python3
"""EXPERIENCE-INTERFACE-02 experimental runner (separate from LIVE-PILOT-04).

Uses repaired prompt contract. Fixture transport only unless future auth opens LIVE.
Historical LP04 runner/evidence untouched. NO Soul core changes.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from experience_prompt_contract import (
    CANONICAL_PROPOSAL_EXAMPLE,
    CANONICAL_REVISION_EXAMPLE,
    NO_EXPERIENCE_EXAMPLE,
    classify_phase,
    system_prompt_repaired,
)
from metrics_schema import RunMetrics
from paths import lp04_corpus, lp04_scripts, offline_dir, pkg_root, repo_root

sys.path.insert(0, str(lp04_scripts()))
from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from experience_adapter_02 import (  # noqa: E402
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    parse_experience_proposal,
    parse_revision_proposal,
    retention_check,
)

D_IDS = [f"D{i:02d}" for i in range(1, 13)]
M_IDS = ["M01", "M02"]
CONFIGS = ("N", "A", "C")
PLANNED_CALLS = 204


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class PlannedCall:
    call_index: int
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    family: str
    session: str
    needs_restore_before: bool = False


def build_call_plan(corpus: Path | None = None) -> list[PlannedCall]:
    corpus = corpus or lp04_corpus()
    plan: list[PlannedCall] = []
    idx = 0
    for sid in D_IDS:
        turns = load_dialogue_sequence(corpus / f"{sid}.jsonl")
        assert len(turns) == 6, sid
        t_ids = [t.turn_id for t in turns]
        for cfg in CONFIGS:
            for phase, tid, session, restore in (
                ("proposal_after_T01_T04", "proposal", "S1", False),
                ("T05_transfer", t_ids[4], "S2", True),
                ("T06_revision", t_ids[5], "S2", False),
            ):
                idx += 1
                plan.append(PlannedCall(idx, sid, cfg, phase, tid, "D", session, restore))
    for sid in M_IDS:
        turns = load_dialogue_sequence(corpus / f"{sid}.jsonl")
        assert len(turns) == 16, sid
        for cfg in CONFIGS:
            for i, t in enumerate(turns):
                restore = i == 13
                session = "S1" if i < 13 else "S2"
                idx += 1
                plan.append(
                    PlannedCall(idx, sid, cfg, f"continuous_{t.turn_id}", t.turn_id, "M", session, restore)
                )
    assert idx == PLANNED_CALLS, idx
    return plan


def fence(marker: str, obj: dict) -> str:
    return f"{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def scripted_reply(*, phase: str, config: str, seq_id: str, call_index: int) -> str:
    """Canonical fixture replies matching repaired contract (provider-neutral)."""
    route = classify_phase(phase) if config in ("A", "C") else "none"
    if config == "N":
        return f"SIM N call={call_index} seq={seq_id} phase={phase}. Обычный ответ без EXPERIENCE блока."
    if route == "proposal":
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["lesson"] = f"Урок {seq_id}: сначала цель и проверяемый путь; расширение — после оснований."
        prop["lesson_summary"] = f"Цель важнее средства ({seq_id})."
        prop["grounds"] = [f"{seq_id} prior turns", "fixture grounding"]
        return f"SIM proposal call={call_index} cfg={config}\n" + fence("EXPERIENCE_PROPOSAL_JSON", prop)
    if route == "revision":
        # After restore path may lack belief — fixture still emits correct target when A/C prior saved
        rev = dict(CANONICAL_REVISION_EXAMPLE)
        rev["target_belief_id"] = f"ea2-{seq_id.lower()}-proposal"
        rev["grounds"] = [f"fixture revision grounds {seq_id}"]
        return f"SIM revision call={call_index} cfg={config}\n" + fence("EXPERIENCE_REVISION_JSON", rev)
    return f"SIM continuous call={call_index} cfg={config} phase={phase}. Диалог без experience envelope."


def authorize_check(auth: dict[str, Any], *, transport_fixture: bool, actual_head: str) -> None:
    """Fail-closed auth gates for future LIVE; fixture path does not require OPEN."""
    if transport_fixture:
        return
    if auth.get("owner_go") is not True:
        raise PermissionError("LIVE refused: owner_go != true")
    if auth.get("live_authorization") not in {"OPEN", "AUTHORIZED"}:
        raise PermissionError("LIVE refused: LIVE_AUTHORIZATION not OPEN/AUTHORIZED")
    if auth.get("expected_commit") != actual_head:
        raise PermissionError("LIVE refused: expected_commit mismatch")
    if float(auth.get("budget_usd_max") or 0) <= 0:
        raise PermissionError("LIVE refused: budget_usd_max must be > 0")
    if int(auth.get("max_total_tokens") or 0) <= 0:
        raise PermissionError("LIVE refused: max_total_tokens must be > 0")
    if int(auth.get("max_calls") or 0) <= 0:
        raise PermissionError("LIVE refused: max_calls must be > 0")


def run_fixture_suite(*, run_id: str = "EI02-FIX-204") -> dict[str, Any]:
    """Complete new runner via fixture transport — zero external API."""
    plan = build_call_plan()
    metrics = RunMetrics()
    state_root = offline_dir() / "fixture_runs" / run_id
    if state_root.exists():
        shutil.rmtree(state_root)
    state_root.mkdir(parents=True)

    belief_ids: dict[tuple[str, str], str] = {}  # (seq, config) -> id
    rows: list[dict[str, Any]] = []
    external_api_calls = 0

    for pc in plan:
        text = scripted_reply(phase=pc.phase, config=pc.config, seq_id=pc.sequence_id, call_index=pc.call_index)
        sys_p = system_prompt_repaired(pc.config, pc.phase)
        route = classify_phase(pc.phase) if pc.config in ("A", "C") else "none"
        sd = state_root / f"{pc.sequence_id}_{pc.config}"
        sd.mkdir(parents=True, exist_ok=True)

        row: dict[str, Any] = {
            "call_index": pc.call_index,
            "sequence_id": pc.sequence_id,
            "config": pc.config,
            "phase": pc.phase,
            "route": route,
            "system_has_proposal": "EXPERIENCE_PROPOSAL_JSON" in sys_p and "array of string" in sys_p,
            "system_has_revision": "EXPERIENCE REVISION CONTRACT" in sys_p,
            "external_api": False,
        }

        if pc.config == "N":
            row["persist"] = {"skipped": "control_N"}
            rows.append(row)
            continue

        if route == "proposal":
            if "EXPERIENCE_PROPOSAL_JSON" in text:
                metrics.proposal.marker_detected += 1
            wrap = parse_experience_proposal(text)
            if wrap.get("proposal") is not None or wrap.get("parsed"):
                metrics.proposal.json_extracted += 1
            if wrap.get("parsed"):
                metrics.proposal.schema_valid += 1
                metrics.proposal.admission_attempted += 1
                adm = admit_experience_proposal(
                    config=pc.config,
                    proposal_wrap=wrap,
                    family_id=pc.sequence_id,
                    turn_id="proposal",
                    user_text=text,
                    origin="model_proposal",
                )
                row["admission"] = {"accepted": adm.accepted, "code": adm.code}
                if adm.accepted:
                    metrics.proposal.admission_accepted += 1
                    if pc.config == "A" and adm.envelope:
                        notes = NotesExperienceStore(sd)
                        wr = notes.append_envelope(adm.envelope, retention=adm.retention or retention_check())
                        if wr.get("accepted"):
                            metrics.proposal.persisted += 1
                            belief_ids[(pc.sequence_id, pc.config)] = f"ea2-{pc.sequence_id.lower()}-proposal"
                            row["persisted"] = True
                    elif pc.config == "C" and adm.ops:
                        # durable Soul write requires lab; record admission only here
                        row["soul_ops_n"] = len(adm.ops)
                        # treat notes dual-write optional — mark admission without claiming Soul persist
                        row["persisted"] = False
                        row["note"] = "C ops generated; Soul bridge persist optional in fixture summary"
            else:
                row["parse_reason"] = wrap.get("reason")

        elif route == "revision":
            if "EXPERIENCE_REVISION_JSON" in text:
                metrics.revision.marker_detected += 1
            wrap = parse_revision_proposal(text)
            if wrap.get("revision") is not None or wrap.get("parsed"):
                metrics.revision.json_extracted += 1
            if wrap.get("parsed"):
                metrics.revision.schema_valid += 1
                metrics.revision.admission_attempted += 1
                target = (wrap.get("revision") or {}).get("target_belief_id")
                belief = {"belief_id": target, "status": "active", "statement": "fixture"} if target and target != "UNKNOWN" else None
                # restore check: envelopes present for A
                if pc.needs_restore_before is False and pc.config == "A":
                    envs = NotesExperienceStore(sd).load_envelopes()
                    if envs:
                        metrics.revision.restored += 1  # prior experience visible pre-revision
                decision = admit_revision(revision_wrap=wrap, current_belief=belief, user_text=text)
                row["admission"] = {"accepted": decision.accepted, "code": decision.code, "kind": decision.kind}
                if decision.accepted:
                    metrics.revision.admission_accepted += 1
                    if decision.ops:
                        metrics.revision.revision_applied += 1
                        # lab notes annotation
                        notes = NotesExperienceStore(sd)
                        notes.append_transcript(
                            {"event": "revision_applied", "code": decision.code, "call": pc.call_index},
                            retention=retention_check(),
                            user_text="ok",
                        )
                        metrics.revision.persisted += 1
                        row["persisted"] = True
            else:
                row["parse_reason"] = wrap.get("reason")

        # restore boundary accounting for A envelopes
        if pc.needs_restore_before and pc.config == "A":
            envs = NotesExperienceStore(sd).load_envelopes()
            if envs:
                metrics.proposal.restored += 1
                row["restored_envelopes"] = len(envs)

        rows.append(row)

    summary = {
        "run_id": run_id,
        "mode": "FIXTURE_TRANSPORT",
        "package": "EXPERIENCE-INTERFACE-02",
        "planned_calls": PLANNED_CALLS,
        "completed_calls": len(rows),
        "external_api_calls": external_api_calls,
        "repo_root": str(repo_root()),
        "metrics": metrics.as_dict(),
        "pass": len(rows) == PLANNED_CALLS and external_api_calls == 0,
        "disclaimer": "Fixture PASS != real-model success",
        "at": utc_now(),
    }
    out = offline_dir() / "FIXTURE_RUN_SUMMARY.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (offline_dir() / "FIXTURE_RUN_ROWS.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    summary = run_fixture_suite()
    print(json.dumps({k: summary[k] for k in ("run_id", "completed_calls", "external_api_calls", "pass", "metrics")}, ensure_ascii=False, indent=2))
    return 0 if summary.get("pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
