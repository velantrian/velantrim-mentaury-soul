#!/usr/bin/env python3
"""Общий orchestration path LP05: fixture/injected/REAL_LIVE отличаются только transport."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from auth_gates import AuthError, validate_live_auth
from budget import conservative_next_call_reserve
from corpus_verify import verify_application_baseline_clean, verify_corpus_integrity
from evidence import EvidenceJournal
from fixture_scripts import belief_id_for, build_script_map
from metrics import CellMetrics, LaneMetrics
from paths import ei02_scripts, ei03_scripts, lp04_corpus, lp04_scripts, offline_dir, pkg_root
from prompt_build import build_messages, needs_experience_memory
from revision_verify import (
    ledger_rows_for,
    snapshot_a_envelopes,
    snapshot_c_belief,
    verify_a_revision,
    verify_c_revision,
)
from run_lock import assert_owner_go_single_use, reserve_run_dir
from transport import InjectedTransport, Transport, TransportRequest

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
DEFAULT_MAX_TOKENS = 512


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
    live_mode: bool = False,
    clean_tree_required: bool = True,
) -> dict[str, Any]:
    # P0-06 corpus integrity (content, not only manifest string)
    corpus_info = verify_corpus_integrity(
        declared_archive_sha=str(
            auth.get("corpus_sha256") or "138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c"
        )
    )
    app_clean: dict[str, Any] | None = None
    if live_mode and clean_tree_required:
        # LIVE: закреплённый application baseline + чистое дерево checkout
        app_clean = verify_application_baseline_clean()

    runs_root = offline_dir() / "matrix_runs"
    # P0-03: atomic reserve, NEVER rmtree existing run_id
    root = reserve_run_dir(
        runs_root,
        run_id=run_id,
        meta={
            "authorization_class": auth.get("authorization_class"),
            "expected_commit": actual_head,
            "owner_go": auth.get("owner_go"),
            "transport": getattr(transport, "name", "?"),
            "mode": "LIVE" if live_mode else "FIXTURE_OR_INJECTED",
        },
    )

    if live_mode and auth.get("owner_go") is True:
        assert_owner_go_single_use(auth, offline_dir() / "OWNER_GO_REGISTRY.json")

    evidence = EvidenceJournal(root / "EVIDENCE.jsonl")

    plans = build_model_plan("F", index_offset=0) + build_model_plan("P", index_offset=PLANNED_PER_MODEL)
    assert len(plans) == PLANNED_TOTAL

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

        # P0-07: LIVE requests must not include fixture markers (SIM_CALL_INDEX)
        call_index_for_prompt = 0 if live_mode else pc.global_index
        messages, prompt_meta = build_messages(
            config=pc.config,
            phase=pc.phase,
            seq_id=pc.sequence_id,
            turn_id=pc.turn_id
            if pc.turn_id != "proposal"
            else load_dialogue_sequence(lp04_corpus() / f"{pc.sequence_id}.jsonl")[3].turn_id,
            session=pc.session,
            memory=memory_text,
            call_index=call_index_for_prompt,
            belief_hint=belief_hint,
        )
        if live_mode:
            # strip SIM marker if prompt_build added with call_index 0 still has it
            for m in messages:
                if m.get("role") == "user" and "SIM_CALL_INDEX=" in (m.get("content") or ""):
                    m["content"] = "\n".join(
                        line for line in m["content"].splitlines() if not line.startswith("SIM_CALL_INDEX=")
                    )

        reserve = conservative_next_call_reserve(
            model_id=model_id, messages=messages, max_tokens=DEFAULT_MAX_TOKENS
        )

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
                next_call_token_reserve=int(reserve["total_tokens_reserved"]),
                next_call_usd_reserve=float(reserve["usd_reserved"]),
                allow_network=allow_network and getattr(transport, "network", False),
                skip_disk_hash_verify=True,
            )
        except AuthError as exc:
            rec = {
                "global_index": pc.global_index,
                "blocked_before_transport": True,
                "auth_error": str(exc),
                "model": pc.model,
                "config": pc.config,
                "budget_reserve": reserve,
            }
            evidence.append({"event": "blocked_before_transport", **rec})
            rows.append(rec)
            break

        req = TransportRequest(
            model_id=model_id,
            messages=messages,
            call_index=pc.global_index,
            max_tokens=DEFAULT_MAX_TOKENS,
            meta={
                "sequence_id": pc.sequence_id,
                "config": pc.config,
                "phase": pc.phase,
                "session": pc.session,
            },
            forbid_fixture_markers=live_mode,
        )

        try:
            result_t = transport.complete(req)
        except Exception as exc:  # noqa: BLE001
            evidence.append(
                {
                    "event": "transport_exception",
                    "global_index": pc.global_index,
                    "error": type(exc).__name__,
                    "message": str(exc),
                    "messages": messages,
                    "model_id_requested": model_id,
                }
            )
            rows.append(
                {
                    "global_index": pc.global_index,
                    "transport_error": str(exc),
                    "model": pc.model,
                    "config": pc.config,
                }
            )
            break

        if result_t.network:
            external_api += 1
        usage["calls"] += 1
        used_tokens = int(result_t.usage.get("total_tokens") or reserve["total_tokens_reserved"])
        usage["tokens"] += used_tokens
        # charge conservative reserve (worst-case) for budget accounting integrity
        usage["usd"] += float(reserve["usd_reserved"])

        model_output = result_t.text
        row: dict[str, Any] = {
            "global_index": pc.global_index,
            "call_index": pc.call_index,
            "model": pc.model,
            "model_id_requested": result_t.model_id_requested,
            "model_id_returned": result_t.model_id_returned,
            "sequence_id": pc.sequence_id,
            "config": pc.config,
            "phase": pc.phase,
            "route": route,
            "session": pc.session,
            "restore": restore_meta,
            "memory_meta": memory_meta,
            "memory_injected": bool(memory_text),
            "prompt_meta": prompt_meta,
            "transport": getattr(transport, "name", "?"),
            "external_api": result_t.network,
            "blocked_before_transport": False,
            "http_status": result_t.http_status,
            "usage": result_t.usage,
            "started_at": result_t.started_at,
            "finished_at": result_t.finished_at,
            "latency_ms": result_t.latency_ms,
            "budget_reserve": reserve,
            "model_output_chars": len(model_output or ""),
            "transport_error": result_t.error,
        }

        # P0-02 full evidence (including partial/error)
        evidence.append(
            {
                "event": "call",
                "global_index": pc.global_index,
                "messages": messages,
                "raw_response": result_t.raw,
                "model_output": model_output,
                "model_id_requested": result_t.model_id_requested,
                "model_id_returned": result_t.model_id_returned,
                "usage": result_t.usage,
                "http_status": result_t.http_status,
                "started_at": result_t.started_at,
                "finished_at": result_t.finished_at,
                "error": result_t.error,
                "config": pc.config,
                "phase": pc.phase,
                "sequence_id": pc.sequence_id,
            }
        )

        cell = metrics[(pc.model, pc.config)]
        if result_t.error or model_output is None:
            row["persist"] = {"skipped": True, "reason": "transport_or_parse_error"}
            rows.append(row)
            continue

        if pc.config == "N" or route == "none":
            rows.append(row)
            continue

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
            evidence.append({"event": "admission_proposal", "global_index": pc.global_index, "persist": pr})
            _bump(cell.proposal, pr, is_revision=False)
            if pr.get("persisted"):
                snapshot_cell(state, snap)
                row["snapshot"] = True
        elif route == "revision":
            target_id = belief_id_for(pc.sequence_id)
            before_c = snapshot_c_belief(state, target_id) if pc.config == "C" else None
            before_ledger = ledger_rows_for(state, target_id) if pc.config == "C" else []
            before_a = snapshot_a_envelopes(state) if pc.config == "A" else []

            # eligibility before mutation
            if pc.config == "C" and before_c is None:
                rr = {
                    "revision_applied": False,
                    "revision_verified": False,
                    "rejection": "TARGET_NOT_FOUND_BEFORE",
                    "admission_attempted": True,
                }
            else:
                rr = persist_revision(
                    config=pc.config,
                    state=state,
                    text=model_output,
                    user_text=dialogue_user,
                    seq_id=pc.sequence_id,
                )
                if pc.config == "A":
                    tgt = rr.get("target_belief_id")
                    if tgt in (None, "UNKNOWN") or (rr.get("admission") or {}).get("code") in {
                        "NO_CHANGE_REQUESTED",
                    }:
                        rr["revision_applied"] = False
                        if tgt == "UNKNOWN":
                            rr["rejection"] = rr.get("rejection") or "TARGET_NOT_FOUND"
                        if (rr.get("admission") or {}).get("code") == "NO_CHANGE_REQUESTED":
                            # canon unchanged
                            after_a = snapshot_a_envelopes(state)
                            rr["canon_unchanged"] = after_a == before_a

                verified = {"verified": False, "substantive": False, "code": "SKIPPED"}
                if rr.get("operations_succeeded", 0) > 0 or rr.get("revision_applied"):
                    if pc.config == "C":
                        after_c = snapshot_c_belief(state, target_id)
                        after_ledger = ledger_rows_for(state, target_id)
                        verified = verify_c_revision(
                            state=state,
                            before=before_c,
                            after=after_c,
                            before_ledger=before_ledger,
                            after_ledger=after_ledger,
                            ops_results=rr.get("ops_results") or [],
                            kind=(rr.get("admission") or {}).get("kind"),
                            target_belief_id=target_id,
                        )
                    else:
                        after_a = snapshot_a_envelopes(state)
                        verified = verify_a_revision(
                            before_envs=before_a,
                            after_envs=after_a,
                            target_belief_id=rr.get("target_belief_id"),
                            kind=(rr.get("admission") or {}).get("kind"),
                        )
                # P0-05: only substantive verified revisions count as revision_applied
                if verified.get("substantive") and verified.get("verified"):
                    rr["revision_applied"] = True
                    rr["revision_verified"] = True
                else:
                    # ops may have run; do not claim applied without substantive readback
                    if verified.get("code") == "STATEMENT_PRESERVED_OPS_OK":
                        rr["revision_note"] = "STATEMENT_PRESERVED_OPS_OK_NOT_SUBSTANTIVE"
                    if verified.get("code") == "NO_CHANGE_NOOP":
                        rr["revision_applied"] = False
                    elif not verified.get("substantive"):
                        rr["revision_applied"] = False
                    rr["revision_verified"] = False
                rr["verification"] = verified

            row["persist"] = rr
            evidence.append({"event": "admission_revision", "global_index": pc.global_index, "persist": rr})
            _bump(cell.revision, rr, is_revision=True)
            if rr.get("revision_applied") and rr.get("revision_verified"):
                snapshot_cell(state, snap)

        rows.append(row)

    completed = len([r for r in rows if not r.get("blocked_before_transport") and not r.get("transport_error")])
    # P0-07: fixture requires external_api==0; LIVE success allows external_api_calls>0
    if live_mode:
        matrix_pass = completed == PLANNED_TOTAL
    else:
        matrix_pass = completed == PLANNED_TOTAL and external_api == 0

    summary = {
        "run_id": run_id,
        "mode": "SHARED_ORCHESTRATION",
        "live_mode": live_mode,
        "transport": getattr(transport, "name", "?"),
        "transport_fixture": transport_fixture,
        "package": "EXPERIENCE-INTERFACE-04",
        "planned_calls": PLANNED_TOTAL,
        "completed_calls": completed,
        "blocked_before_transport": sum(1 for r in rows if r.get("blocked_before_transport")),
        "external_api_calls": external_api,
        "usage": usage,
        "memory_injections": memory_injections,
        "s2_memory_turns": s2_memory_turns,
        "captured_transport_requests": len(getattr(transport, "sent", []) or []),
        "metrics_by_cell": [metrics[(m, c)].as_dict() for m in MODELS for c in CONFIGS],
        "corpus_integrity": corpus_info,
        "application_baseline_clean": app_clean,
        "pass": matrix_pass,
        "disclaimer": "Injected success does not establish real-model conformance",
        "at": utc_now(),
        "evidence_journal": str(root / "EVIDENCE.jsonl"),
    }

    offline_dir().mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "rows": rows, "transport_sent": getattr(transport, "sent", [])}
    (offline_dir() / "FULL_MATRIX_RESULTS.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n")
    (pkg_root() / "FULL_MATRIX_RESULTS.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n")
    (pkg_root() / "METRICS.json").write_text(json.dumps(summary["metrics_by_cell"], ensure_ascii=False, indent=2) + "\n")
    return summary
