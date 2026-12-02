#!/usr/bin/env python3
"""Общий orchestration path LP05: fixture/injected/REAL_LIVE отличаются только transport."""
from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from auth_gates import AuthError, validate_live_auth
from fixture_scripts import belief_id_for, build_script_map
from metrics import CellMetrics, LaneMetrics
from paths import ei02_scripts, ei03_scripts, lp04_corpus, lp04_scripts, offline_dir, pkg_root
from prompt_build import build_messages, needs_experience_memory
from revision_verify import snapshot_a_envelopes, snapshot_c_belief, verify_a_revision, verify_c_revision
from transport import InjectedTransport, NetworkLiveTransport, Transport, TransportRequest

sys.path.append(str(ei03_scripts()))
sys.path.append(str(ei02_scripts()))
sys.path.append(str(lp04_scripts()))

from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from durable_cycle import (  # noqa: E402
    cell_snap_dir,
    cell_state_dir,
    memory_block,
    persist_proposal,
    persist_revision,
    restore_cell,
    snapshot_cell,
)
from experience_prompt_contract import classify_phase  # noqa: E402

MODELS = ("F", "P")
CONFIGS = ("N", "A", "C")
MODEL_IDS = {"F": "deepseek-flash", "P": "deepseek-v4-pro"}
D_IDS = [f"D{i:02d}" for i in range(1, 13)]
M_IDS = ("M01", "M02")
PLANNED_PER_MODEL = 204
PLANNED_TOTAL = 408

# rough worst-case reserves for budget gate (docs-based placeholders)
TOKEN_RESERVE = 4000
USD_RESERVE = {"deepseek-flash": 0.02, "deepseek-v4-pro": 0.05}


@dataclass
class PlannedCall:
    call_index: int
    global_index: int
    model: str
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    family: str
    session: str
    needs_restore_before: bool


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
                plan.append(PlannedCall(idx, index_offset + idx, model, sid, cfg, phase, tid, "D", session, restore))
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
    if is_revision and result.get("revision_verified"):
        lane.revision_verified += 1


def _belief_hint(state: Path, config: str, seq_id: str) -> str | None:
    if config != "C":
        return belief_id_for(seq_id)
    b = snapshot_c_belief(state, belief_id_for(seq_id))
    return b.get("belief_id") if b else belief_id_for(seq_id)


def run_matrix(
    *,
    run_id: str,
    transport: Transport,
    auth: dict[str, Any],
    actual_head: str,
    transport_fixture: bool,
    allow_network: bool = False,
) -> dict[str, Any]:
    root = offline_dir() / "matrix_runs" / run_id
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    plans = build_model_plan("F", index_offset=0) + build_model_plan("P", index_offset=PLANNED_PER_MODEL)
    assert len(plans) == PLANNED_TOTAL

    # inject scripts if InjectedTransport
    if isinstance(transport, InjectedTransport) and not transport.script_by_call:
        transport.script_by_call = build_script_map(plans)

    metrics: dict[tuple[str, str], CellMetrics] = {(m, c): CellMetrics(m, c) for m in MODELS for c in CONFIGS}
    rows: list[dict[str, Any]] = []
    usage = {"calls": 0, "tokens": 0, "usd": 0.0}
    external_api = 0
    memory_injections = 0
    s2_memory_turns = 0

    for pc in plans:
        model_id = MODEL_IDS[pc.model]
        state = cell_state_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        snap = cell_snap_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        state.mkdir(parents=True, exist_ok=True)

        restore_meta = None
        if pc.needs_restore_before and pc.config in ("A", "C"):
            if snap.exists():
                restore_meta = restore_cell(state, snap)
                metrics[(pc.model, pc.config)].proposal.restored += 1
            else:
                restore_meta = {"error": "NO_SNAPSHOT", "restored": False}

        # Experience retrieval continuity on relevant S2 turns
        memory_text = ""
        memory_meta: dict[str, Any] = {}
        if needs_experience_memory(config=pc.config, session=pc.session, phase=pc.phase, turn_id=pc.turn_id):
            memory_text, memory_meta = memory_block(pc.config, state)
            if memory_meta.get("used"):
                memory_injections += 1
                s2_memory_turns += 1

        belief_hint = None
        route = classify_phase(pc.phase) if pc.config in ("A", "C") else "none"
        if route == "revision" and pc.config in ("A", "C"):
            belief_hint = _belief_hint(state, pc.config, pc.sequence_id)

        messages, prompt_meta = build_messages(
            config=pc.config,
            phase=pc.phase,
            seq_id=pc.sequence_id,
            turn_id=pc.turn_id if pc.turn_id != "proposal" else (
                load_dialogue_sequence(lp04_corpus() / f"{pc.sequence_id}.jsonl")[3].turn_id
            ),
            session=pc.session,
            memory=memory_text,
            call_index=pc.global_index,
            belief_hint=belief_hint,
        )

        # Auth + budget BEFORE transport
        try:
            validate_live_auth(
                auth,
                actual_head=actual_head,
                transport_fixture=transport_fixture,
                cli_run_id=run_id if auth.get("run_id") == run_id else auth.get("run_id"),
                requested_model=model_id,
                calls_used=usage["calls"],
                tokens_used=usage["tokens"],
                usd_used=usage["usd"],
                next_call_token_reserve=TOKEN_RESERVE,
                next_call_usd_reserve=float(USD_RESERVE[model_id]),
                allow_network=allow_network and transport.network,
                skip_disk_hash_verify=True,  # full verify at entry; per-call uses ceilings
            )
        except AuthError as exc:
            rows.append(
                {
                    "global_index": pc.global_index,
                    "blocked_before_transport": True,
                    "auth_error": str(exc),
                    "model": pc.model,
                    "config": pc.config,
                }
            )
            break

        req = TransportRequest(
            model_id=model_id,
            messages=messages,
            call_index=pc.global_index,
            meta={
                "sequence_id": pc.sequence_id,
                "config": pc.config,
                "phase": pc.phase,
                "session": pc.session,
            },
        )
        result_t = transport.complete(req)
        if result_t.network:
            external_api += 1
        usage["calls"] += 1
        usage["tokens"] += int(result_t.usage.get("total_tokens") or 0)
        usage["usd"] += float(USD_RESERVE[model_id]) * (
            int(result_t.usage.get("total_tokens") or 0) / max(TOKEN_RESERVE, 1)
        )

        model_output = result_t.text  # DISTINCT from dialogue user input
        row: dict[str, Any] = {
            "global_index": pc.global_index,
            "call_index": pc.call_index,
            "model": pc.model,
            "model_id": model_id,
            "sequence_id": pc.sequence_id,
            "config": pc.config,
            "phase": pc.phase,
            "route": route,
            "session": pc.session,
            "restore": restore_meta,
            "memory_meta": memory_meta,
            "memory_injected": bool(memory_text),
            "prompt_meta": prompt_meta,
            "transport": transport.name,
            "external_api": result_t.network,
            "blocked_before_transport": False,
            "model_output_chars": len(model_output),
        }

        cell = metrics[(pc.model, pc.config)]
        if pc.config == "N" or route == "none":
            rows.append(row)
            continue

        # retention / admission uses dialogue user text from constructed prompt, not model output as "user"
        dialogue_user = messages[1]["content"]

        if route == "proposal":
            pr = persist_proposal(
                config=pc.config,
                state=state,
                text=model_output,
                seq_id=pc.sequence_id,
                turn_id="proposal",
                user_text=dialogue_user,
            )
            row["persist"] = pr
            _bump(cell.proposal, pr, is_revision=False)
            if pr.get("persisted"):
                snapshot_cell(state, snap)
                row["snapshot"] = True
        elif route == "revision":
            before_c = snapshot_c_belief(state, belief_id_for(pc.sequence_id)) if pc.config == "C" else None
            before_a = snapshot_a_envelopes(state) if pc.config == "A" else []
            # A: reject UNKNOWN before persist_revision path amplification
            rr = persist_revision(
                config=pc.config,
                state=state,
                text=model_output,
                user_text=dialogue_user,
                seq_id=pc.sequence_id,
            )
            # strengthen A: UNKNOWN must not apply
            if pc.config == "A":
                tgt = rr.get("target_belief_id")
                if tgt in (None, "UNKNOWN") or (rr.get("admission") or {}).get("code") == "NO_CHANGE_REQUESTED":
                    rr["revision_applied"] = False
                    if tgt == "UNKNOWN":
                        rr["rejection"] = rr.get("rejection") or "TARGET_NOT_FOUND"
            # verify before/after
            verified = {"verified": False, "code": "SKIPPED"}
            if rr.get("revision_applied"):
                if pc.config == "C":
                    after_c = snapshot_c_belief(state, belief_id_for(pc.sequence_id))
                    verified = verify_c_revision(
                        before=before_c,
                        after=after_c,
                        ops_results=rr.get("ops_results") or [],
                        kind=(rr.get("admission") or {}).get("kind"),
                    )
                else:
                    after_a = snapshot_a_envelopes(state)
                    verified = verify_a_revision(
                        before_envs=before_a,
                        after_envs=after_a,
                        target_belief_id=rr.get("target_belief_id"),
                        kind=((rr.get("admission") or {}).get("kind")),
                    )
                if not verified.get("verified"):
                    # do not keep revision_applied for unverified mutation
                    if verified.get("code") not in {"STATEMENT_PRESERVED_OPS_OK", "NOTES_REVISION_RECORD_APPENDED", "EVIDENCE_COUNT_INCREASED", "EVIDENCE_LIST_GREW"}:
                        if verified.get("code") == "NOT_SUPPORTED_OR_UNVERIFIABLE_SNAPSHOT_SHAPE":
                            rr["revision_note"] = "NOT_SUPPORTED"
                            # keep applied only if ops succeeded — mark NOT_SUPPORTED separately
                            rr["revision_verified"] = False
                        else:
                            rr["revision_applied"] = False
                            rr["rejection"] = verified.get("code")
                    else:
                        rr["revision_verified"] = True
                else:
                    rr["revision_verified"] = True
            rr["verification"] = verified
            row["persist"] = rr
            _bump(cell.revision, rr, is_revision=True)
            if rr.get("revision_applied") and rr.get("revision_verified"):
                snapshot_cell(state, snap)

        rows.append(row)

    summary = {
        "run_id": run_id,
        "mode": "SHARED_ORCHESTRATION",
        "transport": transport.name,
        "transport_fixture": transport_fixture,
        "package": "EXPERIENCE-INTERFACE-04",
        "planned_calls": PLANNED_TOTAL,
        "completed_calls": len([r for r in rows if not r.get("blocked_before_transport")]),
        "blocked_before_transport": sum(1 for r in rows if r.get("blocked_before_transport")),
        "external_api_calls": external_api,
        "usage": usage,
        "memory_injections": memory_injections,
        "s2_memory_turns": s2_memory_turns,
        "captured_transport_requests": len(getattr(transport, "sent", []) or []),
        "metrics_by_cell": [metrics[(m, c)].as_dict() for m in MODELS for c in CONFIGS],
        "pass": len([r for r in rows if not r.get("blocked_before_transport")]) == PLANNED_TOTAL and external_api == 0,
        "disclaimer": "Injected success does not establish real-model conformance",
        "at": utc_now(),
    }

    offline_dir().mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "rows": rows, "transport_sent": getattr(transport, "sent", [])}
    (offline_dir() / "FULL_MATRIX_RESULTS.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n")
    (pkg_root() / "FULL_MATRIX_RESULTS.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n")
    (pkg_root() / "METRICS.json").write_text(json.dumps(summary["metrics_by_cell"], ensure_ascii=False, indent=2) + "\n")
    return summary
