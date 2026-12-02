#!/usr/bin/env python3
"""LIVE-PILOT-05 full 408-call fixture matrix with real A/C durable cycle.

Transport = injected fixtures only. Shared orchestration path for future REAL_LIVE.
External API calls = 0.
"""
from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from durable_cycle import (
    cell_snap_dir,
    cell_state_dir,
    memory_block,
    persist_proposal,
    persist_revision,
    restore_cell,
    snapshot_cell,
)
from fixture_replies import scripted_reply
from metrics import CellMetrics, LaneMetrics
from paths import ei02_scripts, lp04_corpus, lp04_scripts, offline_dir, pkg_root

sys.path.insert(0, str(ei02_scripts()))
sys.path.insert(0, str(lp04_scripts()))
from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from experience_prompt_contract import classify_phase, system_prompt_repaired  # noqa: E402

MODELS = ("F", "P")  # Flash / Pro — fixture labels; no API
CONFIGS = ("N", "A", "C")
D_IDS = [f"D{i:02d}" for i in range(1, 13)]
M_IDS = ("M01", "M02")
PLANNED_PER_MODEL = 204
PLANNED_TOTAL = 408


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class PlannedCall:
    call_index: int  # 1..204 within model
    global_index: int  # 1..408
    model: str
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    family: str
    session: str
    needs_restore_before: bool


def build_model_plan(model: str, *, index_offset: int) -> list[PlannedCall]:
    corpus = lp04_corpus()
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
                plan.append(
                    PlannedCall(idx, index_offset + idx, model, sid, cfg, phase, tid, "D", session, restore)
                )
    for sid in M_IDS:
        turns = load_dialogue_sequence(corpus / f"{sid}.jsonl")
        assert len(turns) == 16, sid
        for cfg in CONFIGS:
            for i, t in enumerate(turns):
                restore = i == 13
                session = "S1" if i < 13 else "S2"
                idx += 1
                plan.append(
                    PlannedCall(
                        idx,
                        index_offset + idx,
                        model,
                        sid,
                        cfg,
                        f"continuous_{t.turn_id}",
                        t.turn_id,
                        "M",
                        session,
                        restore,
                    )
                )
    assert idx == PLANNED_PER_MODEL, idx
    return plan


def _bump(lane: LaneMetrics, result: dict[str, Any], *, is_revision: bool) -> None:
    if result.get("marker_detected"):
        lane.marker_detected += 1
    if result.get("json_extracted"):
        lane.json_extracted += 1
    if result.get("schema_valid"):
        lane.schema_valid += 1
    if result.get("parsed"):
        lane.parsed += 1
    if result.get("admission_attempted"):
        lane.admission_attempted += 1
    if result.get("admission_accepted"):
        lane.admission_accepted += 1
    lane.operations_generated += int(result.get("operations_generated") or 0)
    lane.operations_executed += int(result.get("operations_executed") or 0)
    lane.operations_succeeded += int(result.get("operations_succeeded") or 0)
    if result.get("persisted"):
        lane.persisted += 1
    if is_revision and result.get("revision_applied"):
        lane.revision_applied += 1


def run_matrix(*, run_id: str = "LP05-FIX-408") -> dict[str, Any]:
    root = offline_dir() / "matrix_runs" / run_id
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    plans = build_model_plan("F", index_offset=0) + build_model_plan("P", index_offset=PLANNED_PER_MODEL)
    assert len(plans) == PLANNED_TOTAL

    metrics: dict[tuple[str, str], CellMetrics] = {
        (m, c): CellMetrics(m, c) for m in MODELS for c in CONFIGS
    }
    rows: list[dict[str, Any]] = []
    external_api_calls = 0

    # track last memory injection for restore verification
    restore_with_memory = 0

    for pc in plans:
        state = cell_state_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        snap = cell_snap_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        state.mkdir(parents=True, exist_ok=True)

        restore_meta = None
        memory_text = ""
        memory_meta: dict[str, Any] = {}
        if pc.needs_restore_before and pc.config in ("A", "C"):
            # snapshot should already exist after S1 proposal (D) or T13 (M)
            if snap.exists():
                restore_meta = restore_cell(state, snap)
                memory_text, memory_meta = memory_block(pc.config, state)
                if memory_meta.get("used"):
                    restore_with_memory += 1
                    metrics[(pc.model, pc.config)].proposal.restored += 1
            else:
                restore_meta = {"error": "NO_SNAPSHOT", "restored": False}

        route = classify_phase(pc.phase) if pc.config in ("A", "C") else "none"
        sys_p = system_prompt_repaired(pc.config, pc.phase)
        text = scripted_reply(
            phase=pc.phase, config=pc.config, seq_id=pc.sequence_id, call_index=pc.call_index, model=pc.model
        )
        # Include restored memory in "user" side for S2 (documentation of injection)
        user_text = text
        if memory_text:
            user_text = memory_text + "\n\n---\n" + text

        row: dict[str, Any] = {
            "global_index": pc.global_index,
            "call_index": pc.call_index,
            "model": pc.model,
            "sequence_id": pc.sequence_id,
            "config": pc.config,
            "phase": pc.phase,
            "route": route,
            "system_route": classify_phase(pc.phase),
            "memory_injected": bool(memory_text),
            "memory_meta": memory_meta,
            "restore": restore_meta,
            "external_api": False,
        }

        cell = metrics[(pc.model, pc.config)]
        if pc.config == "N" or route == "none":
            # after proposal on A/C, take snapshot for later restore boundary
            if pc.config in ("A", "C") and route == "none" and pc.phase.endswith("T13"):
                # M T13 is proposal route actually — handled below
                pass
            rows.append(row)
            # still snapshot after S1 continuous? only after proposal phases
            continue

        if route == "proposal":
            # Стабильный belief_id: ea2-{seq}-proposal (D и M), сопоставим с fixture revision.
            result = persist_proposal(
                config=pc.config,
                state=state,
                text=text,
                seq_id=pc.sequence_id,
                turn_id="proposal",
                user_text=user_text,
            )
            row["persist"] = result
            _bump(cell.proposal, result, is_revision=False)
            # snapshot after successful proposal (S1 boundary prep)
            if result.get("persisted"):
                snapshot_cell(state, snap)
                row["snapshot"] = True
        elif route == "revision":
            result = persist_revision(
                config=pc.config,
                state=state,
                text=text,
                user_text=user_text,
                seq_id=pc.sequence_id,
            )
            row["persist"] = result
            _bump(cell.revision, result, is_revision=True)
            if result.get("revision_applied"):
                snapshot_cell(state, snap)

        rows.append(row)

    summary = {
        "run_id": run_id,
        "mode": "FIXTURE_TRANSPORT_SHARED_ORCHESTRATION",
        "package": "EXPERIENCE-INTERFACE-03",
        "planned_calls": PLANNED_TOTAL,
        "completed_calls": len(rows),
        "external_api_calls": external_api_calls,
        "restore_with_memory_injections": restore_with_memory,
        "metrics_by_cell": [metrics[(m, c)].as_dict() for m in MODELS for c in CONFIGS],
        "pass": len(rows) == PLANNED_TOTAL and external_api_calls == 0,
        "disclaimer": "Fixture success does not establish real-model conformance",
        "at": utc_now(),
    }
    offline_dir().mkdir(parents=True, exist_ok=True)
    (offline_dir() / "FULL_MATRIX_FIXTURE_RESULTS.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (pkg_root() / "FULL_MATRIX_FIXTURE_RESULTS.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (pkg_root() / "METRICS.json").write_text(json.dumps(summary["metrics_by_cell"], ensure_ascii=False, indent=2) + "\n")
    (offline_dir() / "METRICS.json").write_text(json.dumps(summary["metrics_by_cell"], ensure_ascii=False, indent=2) + "\n")
    return summary


def main() -> int:
    summary = run_matrix()
    print(json.dumps({k: summary[k] for k in ("run_id", "completed_calls", "external_api_calls", "pass", "restore_with_memory_injections")}, indent=2))
    for cell in summary["metrics_by_cell"]:
        print(cell["model"], cell["config"], "prop_persisted", cell["proposal"]["persisted"], "rev_applied", cell["revision"]["revision_applied"])
    return 0 if summary.get("pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
