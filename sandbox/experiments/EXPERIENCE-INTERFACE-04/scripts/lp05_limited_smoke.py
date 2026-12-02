#!/usr/bin/env python3
"""LP05 LIMITED LIVE SMOKE — Owner-approved one-shot (≠ full 408 matrix).

Caps: ≤24 calls · ≤1_000_000 tokens · ≤$5 · retries=0
Models: deepseek-flash + deepseek-v4-pro
Configs: A + C only
Chain: observe→form→grounds/admission→persist→process restart→extract→revise
No fixture substitution. Synthetic DEVELOPMENT corpus only.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from api_key import ApiKeyError, resolve_api_key
from auth_gates import AuthError, compute_scoring_hashes, validate_live_auth
from budget import (
    actual_call_cost_usd,
    adaptive_max_tokens,
    conservative_next_call_reserve,
    validate_spend_within_limits,
    validate_usage,
)
from corpus_verify import verify_application_baseline_clean, verify_corpus_integrity
from evidence import EvidenceJournal
from fixture_scripts import belief_id_for
from orchestrator import MODEL_IDS, PlannedCall, _belief_hint, _bump, utc_now
from paths import EXPECTED_APP_BASELINE, EXPECTED_CORPUS_ARCHIVE_SHA, ei03_scripts, lp04_corpus, offline_dir, pkg_root, repo_root
from prompt_build import build_messages, needs_experience_memory
from revision_verify import ledger_rows_for, snapshot_a_envelopes, snapshot_c_belief, verify_a_revision, verify_c_revision
from run_lock import RunIdentityError, assert_owner_go_single_use, reserve_run_dir
from transport import NetworkLiveTransport, TransportRequest

sys.path.append(str(ei03_scripts()))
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
from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from metrics import CellMetrics

SMOKE_MAX_CALLS = 24
SMOKE_MAX_TOKENS = 1_000_000
SMOKE_MAX_USD = 5.0
SMOKE_SEQS = ("D01",)  # 2 models × 2 configs × 3 phases = 12 ≤ 24
SMOKE_CONFIGS = ("A", "C")
SMOKE_MODELS = ("F", "P")


def git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_root()), text=True).strip()


def build_smoke_plan() -> list[PlannedCall]:
    corpus = lp04_corpus()
    plan: list[PlannedCall] = []
    g = 0
    for model in SMOKE_MODELS:
        for sid in SMOKE_SEQS:
            turns = load_dialogue_sequence(corpus / f"{sid}.jsonl")
            t_ids = [t.turn_id for t in turns]
            for cfg in SMOKE_CONFIGS:
                for phase, tid, session, restore in (
                    ("proposal_after_T01_T04", "proposal", "S1", False),
                    ("T05_transfer", t_ids[4], "S2", True),
                    ("T06_revision", t_ids[5], "S2", False),
                ):
                    g += 1
                    plan.append(
                        PlannedCall(g, g, model, sid, cfg, phase, tid, "D", session, restore)
                    )
    assert len(plan) <= SMOKE_MAX_CALLS, len(plan)
    return plan


def make_smoke_auth(*, run_id: str, head: str, nonce: str) -> dict[str, Any]:
    hashes = compute_scoring_hashes()
    return {
        "authorization_class": "REAL_LIVE",
        "owner_go": True,
        "live_authorization": "OPEN",
        "authorization_nonce": nonce,
        "owner_go_token": nonce,
        "experiment_id": "LIVE-PILOT-05",
        "expected_commit": head,
        "run_id": run_id,
        "expires_at": "2099-12-31T23:59:59Z",
        "authorized_models": ["deepseek-flash", "deepseek-v4-pro"],
        "application_baseline": EXPECTED_APP_BASELINE,
        "corpus_sha256": EXPECTED_CORPUS_ARCHIVE_SHA,
        "evaluation_criteria_frozen": True,
        "synthetic_data_only": True,
        "budget_usd_max": SMOKE_MAX_USD,
        "max_total_tokens": SMOKE_MAX_TOKENS,
        "max_calls": SMOKE_MAX_CALLS,
        "retries": 0,
        "fixture_credentials_for_live": False,
        "test_only_injected_transport": False,
        "smoke_scope": "LIMITED_LIVE_SMOKE_A_C_BOTH_MODELS",
        "full_matrix_requires_separate_go": True,
        **hashes,
    }


def process_restart_readback(config: str, state: Path, belief_id: str | None) -> dict[str, Any]:
    """Extract experience in a NEW process after persist/snapshot."""
    code = (
        "import json,sys\n"
        f"sys.path.append({str(ei03_scripts())!r})\n"
        "from pathlib import Path\n"
        "from durable_cycle import readback_a, readback_c\n"
        f"state=Path({str(state)!r})\n"
        f"cfg={config!r}\n"
        f"bid={belief_id!r}\n"
        "if cfg=='A':\n"
        "  rb=readback_a(state); print(json.dumps({'ok': rb.get('n_envelopes',0)>=1, 'n': rb.get('n_envelopes'), 'pid': __import__('os').getpid()}))\n"
        "else:\n"
        "  rb=readback_c(state, bid); print(json.dumps({'ok': bool(rb.get('found')), 'belief_id': (rb.get('belief') or {}).get('belief_id'), 'pid': __import__('os').getpid()}))\n"
    )
    out = subprocess.check_output([sys.executable, "-c", code], text=True)
    data = json.loads(out)
    data["cross_process"] = data.get("pid") != os.getpid()
    return data


def run_smoke(*, auth_file: Path | None, run_id: str, allow_network: bool, dry_run_offline: bool) -> dict[str, Any]:
    head = git_head()
    if auth_file:
        auth = json.loads(auth_file.read_text(encoding="utf-8"))
    else:
        raise SystemExit("auth-file required for LIVE smoke (bound to published HEAD)")

    if auth.get("expected_commit") != head:
        raise AuthError(f"LIVE smoke refused: auth expected_commit {auth.get('expected_commit')} != HEAD {head}")

    verify_corpus_integrity(
        declared_archive_sha=str(auth.get("corpus_sha256") or EXPECTED_CORPUS_ARCHIVE_SHA),
        require_existing_pin=True,
        allow_create_pin=False,
    )
    if allow_network and not dry_run_offline:
        verify_application_baseline_clean()

    if dry_run_offline:
        # Offline harness: same ceilings/HEAD checks without opening real network path
        offline_auth = dict(auth)
        offline_auth["authorization_class"] = "TEST_ONLY_INJECTED"
        offline_auth["test_only_injected_transport"] = True
        offline_auth["allow_network"] = False
        offline_auth["owner_go"] = False
        validate_live_auth(
            offline_auth,
            actual_head=head,
            transport_fixture=True,
            cli_run_id=run_id,
            allow_network=False,
            skip_disk_hash_verify=True,
        )
    else:
        validate_live_auth(
            auth,
            actual_head=head,
            transport_fixture=False,
            cli_run_id=run_id,
            allow_network=True,
            skip_disk_hash_verify=False,
        )

    root = reserve_run_dir(
        offline_dir() / "live_runs",
        run_id=run_id,
        meta={"mode": "LIMITED_LIVE_SMOKE", "authorization_class": auth.get("authorization_class"), "expected_commit": head},
    )
    assert_owner_go_single_use(auth, offline_dir() / "OWNER_GO_SMOKE_REGISTRY.json")
    evidence = EvidenceJournal(root / "EVIDENCE.jsonl")

    if dry_run_offline:
        # injected HTTP echo — no real network
        scripts: dict[int, str] = {}

        def fake_http(url, headers, body, timeout):  # type: ignore[no-untyped-def]
            req = json.loads(body.decode("utf-8"))
            idx = fake_http.n
            fake_http.n += 1
            text = scripts.get(idx) or (
                "EXPERIENCE_PROPOSAL_JSON\n```json\n"
                + json.dumps(
                    {
                        "lesson": "smoke offline",
                        "retention_flag": True,
                        "source_turn_ids": ["T01"],
                        "applicability": "dev",
                        "exceptions": [],
                        "confidence": 0.5,
                    },
                    ensure_ascii=False,
                )
                + "\n```\n"
            )
            pt, ct = 100, 50
            payload = {
                "id": f"off-{idx}",
                "model": req["model"],
                "choices": [
                    {
                        "message": {"content": text, "reasoning_content": "offline-reason"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": pt,
                    "completion_tokens": ct,
                    "total_tokens": pt + ct,
                    "prompt_tokens_details": {"cached_tokens": 0},
                    "completion_tokens_details": {"reasoning_tokens": 10},
                },
            }
            return 200, json.dumps(payload, ensure_ascii=False).encode("utf-8")

        fake_http.n = 0
        key = "sk-offline-synthetic-smoke-abcdefghijklmnopqrst"
        transport = NetworkLiveTransport(allow_network=False, http_transport=fake_http, api_key=key)
        live_network = False
    else:
        key = resolve_api_key()
        transport = NetworkLiveTransport(allow_network=True, api_key=key, timeout=180.0)
        live_network = True

    plans = build_smoke_plan()
    metrics = {(m, c): CellMetrics(m, c) for m in SMOKE_MODELS for c in SMOKE_CONFIGS}
    rows: list[dict[str, Any]] = []
    usage = {"calls": 0, "tokens": 0, "usd": 0.0, "reasoning_tokens": 0, "cached_prompt_tokens": 0}
    external_api = 0

    for pc in plans:
        model_id = MODEL_IDS[pc.model]
        state = cell_state_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        snap = cell_snap_dir(root, run_id=run_id, model=pc.model, config=pc.config, seq_id=pc.sequence_id)
        state.mkdir(parents=True, exist_ok=True)

        restore_meta = None
        if pc.needs_restore_before and snap.exists():
            restore_meta = restore_cell(state, snap)
            metrics[(pc.model, pc.config)].proposal.restored += 1

        memory_text = ""
        memory_meta: dict[str, Any] = {}
        if needs_experience_memory(config=pc.config, session=pc.session, phase=pc.phase, turn_id=pc.turn_id):
            memory_text, memory_meta = memory_block(pc.config, state)

        belief_hint = None
        route = classify_phase(pc.phase) if pc.config in ("A", "C") else "none"
        if route == "revision":
            belief_hint = _belief_hint(state, pc.config, pc.sequence_id)

        turn_id = pc.turn_id
        if turn_id == "proposal":
            turn_id = load_dialogue_sequence(lp04_corpus() / f"{pc.sequence_id}.jsonl")[3].turn_id

        messages, prompt_meta = build_messages(
            config=pc.config,
            phase=pc.phase,
            seq_id=pc.sequence_id,
            turn_id=turn_id,
            session=pc.session,
            memory=memory_text,
            call_index=0,
            belief_hint=belief_hint,
        )
        # strip any fixture markers for LIVE
        for m in messages:
            if m.get("role") == "user" and "SIM_CALL_INDEX=" in (m.get("content") or ""):
                m["content"] = "\n".join(
                    line for line in m["content"].splitlines() if not line.startswith("SIM_CALL_INDEX=")
                )

        call_max = adaptive_max_tokens(messages)
        reserve = conservative_next_call_reserve(model_id=model_id, messages=messages, max_tokens=call_max)
        try:
            if dry_run_offline:
                gate_auth = dict(auth)
                gate_auth["authorization_class"] = "TEST_ONLY_INJECTED"
                gate_auth["test_only_injected_transport"] = True
                gate_auth["allow_network"] = False
                gate_auth["owner_go"] = False
                validate_live_auth(
                    gate_auth,
                    actual_head=head,
                    transport_fixture=True,
                    cli_run_id=run_id,
                    requested_model=model_id,
                    calls_used=usage["calls"],
                    tokens_used=usage["tokens"],
                    usd_used=usage["usd"],
                    next_call_token_reserve=int(reserve["total_tokens_reserved"]),
                    next_call_usd_reserve=float(reserve["usd_reserved"]),
                    allow_network=False,
                    skip_disk_hash_verify=True,
                )
            else:
                validate_live_auth(
                    auth,
                    actual_head=head,
                    transport_fixture=False,
                    cli_run_id=run_id,
                    requested_model=model_id,
                    calls_used=usage["calls"],
                    tokens_used=usage["tokens"],
                    usd_used=usage["usd"],
                    next_call_token_reserve=int(reserve["total_tokens_reserved"]),
                    next_call_usd_reserve=float(reserve["usd_reserved"]),
                    allow_network=True,
                    skip_disk_hash_verify=True,
                )
        except AuthError as exc:
            evidence.append({"event": "blocked_before_transport", "error": str(exc), "global_index": pc.global_index}, fsync=True)
            rows.append({"global_index": pc.global_index, "blocked_before_transport": True, "auth_error": str(exc)})
            break

        evidence.append(
            {
                "event": "REQUEST_STARTED",
                "global_index": pc.global_index,
                "model_id_requested": model_id,
                "messages": messages,
                "max_tokens": call_max,
                "network": live_network,
                "config": pc.config,
                "phase": pc.phase,
                "sequence_id": pc.sequence_id,
            },
            fsync=True,
        )

        req = TransportRequest(
            model_id=model_id,
            messages=messages,
            call_index=pc.global_index,
            max_tokens=call_max,
            meta={"sequence_id": pc.sequence_id, "config": pc.config, "phase": pc.phase, "session": pc.session},
            forbid_fixture_markers=True,
        )
        try:
            result_t = transport.complete(req)
        except Exception as exc:  # noqa: BLE001
            evidence.append(
                {"event": "TRANSPORT_ERROR", "global_index": pc.global_index, "error": type(exc).__name__, "message": str(exc)},
                fsync=True,
            )
            rows.append({"global_index": pc.global_index, "transport_error": str(exc)})
            break

        evidence.append(
            {
                "event": "RESPONSE_RECEIVED" if result_t.http_status == 200 else "TRANSPORT_ERROR",
                "global_index": pc.global_index,
                "raw_response": result_t.raw,
                "model_output": result_t.text,
                "usage": result_t.usage,
                "http_status": result_t.http_status,
                "finish_reason": result_t.finish_reason,
                "model_id_requested": result_t.model_id_requested,
                "model_id_returned": result_t.model_id_returned,
                "error": result_t.error,
                "network": result_t.network,
            },
            fsync=True,
        )
        if result_t.network:
            external_api += 1

        usage_check = validate_usage(result_t.usage)
        if result_t.http_status == 200 and not usage_check.get("ok"):
            evidence.append({"event": "LIVE_STOP", "reason": usage_check}, fsync=True)
            rows.append({"global_index": pc.global_index, "live_stop": True, "reason": usage_check})
            break
        if result_t.model_id_returned and result_t.model_id_returned != model_id:
            evidence.append({"event": "LIVE_STOP", "reason": "MODEL_ID_MISMATCH"}, fsync=True)
            rows.append({"global_index": pc.global_index, "live_stop": True, "reason": "MODEL_ID_MISMATCH"})
            break
        if result_t.finish_reason and result_t.finish_reason != "stop":
            evidence.append({"event": "LIVE_STOP", "reason": "TRUNCATED", "finish_reason": result_t.finish_reason}, fsync=True)
            rows.append({"global_index": pc.global_index, "live_stop": True, "reason": "TRUNCATED"})
            break

        cost = actual_call_cost_usd(model_id, result_t.usage) if usage_check.get("ok") else None
        usage["calls"] += 1
        if cost:
            usage["tokens"] += int(cost["total_tokens"])
            usage["usd"] += float(cost["usd"])
            usage["reasoning_tokens"] += int(cost["reasoning_tokens"])
            usage["cached_prompt_tokens"] += int(cost["cached_prompt_tokens"])
        spend = validate_spend_within_limits(
            calls_used=usage["calls"],
            tokens_used=usage["tokens"],
            usd_used=usage["usd"],
            max_calls=SMOKE_MAX_CALLS,
            max_tokens=SMOKE_MAX_TOKENS,
            max_usd=SMOKE_MAX_USD,
        )
        if not spend.get("ok"):
            evidence.append({"event": "LIVE_STOP", "reason": spend}, fsync=True)
            rows.append({"global_index": pc.global_index, "live_stop": True, "reason": spend, "actual_cost": cost})
            break

        row: dict[str, Any] = {
            "global_index": pc.global_index,
            "model": pc.model,
            "model_id_requested": model_id,
            "model_id_returned": result_t.model_id_returned,
            "sequence_id": pc.sequence_id,
            "config": pc.config,
            "phase": pc.phase,
            "route": route,
            "session": pc.session,
            "restore": restore_meta,
            "memory_meta": memory_meta,
            "prompt_meta": prompt_meta,
            "http_status": result_t.http_status,
            "usage": result_t.usage,
            "actual_cost": cost,
            "finish_reason": result_t.finish_reason,
            "model_output": result_t.text,
            "raw_response": result_t.raw,
            "external_api": result_t.network,
            "latency_ms": result_t.latency_ms,
        }

        cell = metrics[(pc.model, pc.config)]
        if result_t.error or result_t.text is None:
            row["persist"] = {"skipped": True, "reason": "transport_or_parse_error"}
            rows.append(row)
            break

        if route == "proposal":
            before_state = {
                "A": snapshot_a_envelopes(state) if pc.config == "A" else None,
                "C": snapshot_c_belief(state, belief_id_for(pc.sequence_id)) if pc.config == "C" else None,
            }
            pr = persist_proposal(
                config=pc.config,
                state=state,
                text=result_t.text,
                seq_id=pc.sequence_id,
                turn_id="proposal",
                user_text=messages[1]["content"],
            )
            row["persist"] = pr
            row["state_before"] = before_state
            if pc.config == "A":
                row["state_after"] = {"envelopes": snapshot_a_envelopes(state)}
            else:
                row["state_after"] = {"belief": snapshot_c_belief(state, pr.get("belief_id") or belief_id_for(pc.sequence_id))}
            _bump(cell.proposal, pr, is_revision=False)
            if pr.get("persisted"):
                snapshot_cell(state, snap)
                # process restart extract
                row["process_restart_extract"] = process_restart_readback(
                    pc.config, state, pr.get("belief_id") or belief_id_for(pc.sequence_id)
                )
        elif route == "revision":
            target_id = belief_id_for(pc.sequence_id)
            before_c = snapshot_c_belief(state, target_id) if pc.config == "C" else None
            before_ledger = ledger_rows_for(state, target_id) if pc.config == "C" else []
            before_a = snapshot_a_envelopes(state) if pc.config == "A" else []
            rr = persist_revision(
                config=pc.config,
                state=state,
                text=result_t.text,
                user_text=messages[1]["content"],
                seq_id=pc.sequence_id,
            )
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
            if verified.get("substantive") and verified.get("verified"):
                rr["revision_applied"] = True
                rr["revision_verified"] = True
            else:
                rr["revision_applied"] = False
                rr["revision_verified"] = False
            rr["verification"] = verified
            row["persist"] = rr
            row["state_delta"] = {
                "before_a_n": len(before_a),
                "before_c": before_c.get("belief_id") if before_c else None,
                "verification_code": verified.get("code"),
            }
            _bump(cell.revision, rr, is_revision=True)
            if rr.get("revision_verified"):
                snapshot_cell(state, snap)

        # Correct rejects / insufficient grounds are valid research observations
        if (row.get("persist") or {}).get("rejection") or (row.get("persist") or {}).get("admission", {}).get("code") in {
            "INSUFFICIENT_GROUNDS",
            "NO_CHANGE_REQUESTED",
            "RETENTION_FLAG_FALSE",
        }:
            row["research_observation"] = "reject_or_insufficient_grounds_counted"

        rows.append(row)
        evidence.append({"event": "admission", "global_index": pc.global_index, "persist": row.get("persist")}, fsync=True)

    summary = {
        "run_id": run_id,
        "mode": "LIMITED_LIVE_SMOKE",
        "head": head,
        "planned_calls": len(plans),
        "completed_calls": usage["calls"],
        "external_api_calls": external_api,
        "usage": usage,
        "journal_counters": evidence.call_counters(),
        "metrics_by_cell": [metrics[(m, c)].as_dict() for m in SMOKE_MODELS for c in SMOKE_CONFIGS],
        "pass_engineering": usage["calls"] == len(plans) and evidence.call_counters().get("ambiguous", 0) == 0,
        "scientific_validation": "NOT_CLAIMED",
        "dlea_next": "DESIGN_ONLY_NOT_IMPLEMENTED",
        "at": utc_now(),
        "run_dir": str(root),
        "evidence_journal": str(root / "EVIDENCE.jsonl"),
        "caps": {"calls": SMOKE_MAX_CALLS, "tokens": SMOKE_MAX_TOKENS, "usd": SMOKE_MAX_USD, "retries": 0},
    }
    payload = {"summary": summary, "rows": rows, "transport_sent": getattr(transport, "sent", [])}
    (root / "SMOKE_RESULTS.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    (pkg_root() / "offline" / "SMOKE_RESULTS_POINTER.json").write_text(
        json.dumps({"run_id": run_id, "run_dir": str(root), "at": utc_now()}, indent=2) + "\n"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth-file", type=Path, required=True)
    ap.add_argument("--run-id", default="LP05-SMOKE-01")
    ap.add_argument("--allow-network", action="store_true")
    ap.add_argument("--dry-run-offline", action="store_true")
    args = ap.parse_args(argv)
    try:
        summary = run_smoke(
            auth_file=args.auth_file,
            run_id=args.run_id,
            allow_network=bool(args.allow_network),
            dry_run_offline=bool(args.dry_run_offline),
        )
    except (AuthError, ApiKeyError, RunIdentityError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"ok": bool(summary.get("pass_engineering")), **summary}, ensure_ascii=False, indent=2))
    return 0 if summary.get("pass_engineering") else 1


if __name__ == "__main__":
    raise SystemExit(main())
