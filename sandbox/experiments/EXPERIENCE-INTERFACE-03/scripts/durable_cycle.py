#!/usr/bin/env python3
"""Real durable experience cycle for A (notes) and C (Soul) — reuses adapter-02 + Observation Lab.

No fabricated beliefs. No simulated durable state.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from paths import app_checkout, lp04_scripts, observation_lab

sys.path.insert(0, str(observation_lab()))
sys.path.insert(0, str(lp04_scripts()))

from experience_adapter_02 import (  # noqa: E402
    EvidenceContentLedger,
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    apply_ops_with_content_ledger,
    parse_experience_proposal,
    parse_revision_proposal,
    render_comparable_experience,
    retention_check,
)
from obslab.runner import make_config, utc_stamp  # noqa: E402

APP = None  # set on first use


def _app() -> Path:
    global APP
    if APP is None:
        APP = app_checkout()
    return APP


def cell_state_dir(root: Path, *, run_id: str, model: str, config: str, seq_id: str) -> Path:
    return root / "state" / run_id / model / config / seq_id


def cell_snap_dir(root: Path, *, run_id: str, model: str, config: str, seq_id: str) -> Path:
    return root / "snapshots" / run_id / model / config / seq_id


def snapshot_cell(state: Path, snap: Path) -> dict[str, Any]:
    if snap.exists():
        shutil.rmtree(snap)
    snap.mkdir(parents=True, exist_ok=True)
    meta: dict[str, Any] = {"exists": state.exists(), "files": []}
    if not state.exists():
        return meta
    shutil.copytree(state, snap, dirs_exist_ok=True)
    files = sorted(p.relative_to(snap).as_posix() for p in snap.rglob("*") if p.is_file())
    meta["files"] = files
    h = hashlib.sha256()
    for rel in files:
        h.update(rel.encode())
        h.update((snap / rel).read_bytes())
    meta["content_sha256"] = h.hexdigest()
    (snap / "SNAPSHOT_META.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def restore_cell(state: Path, snap: Path) -> dict[str, Any]:
    if not snap.exists():
        raise RuntimeError(f"missing snapshot {snap}")
    if state.exists():
        shutil.rmtree(state)
    shutil.copytree(snap, state)
    meta_file = state / "SNAPSHOT_META.json"
    if meta_file.exists():
        meta_file.unlink()
    return {"restored_to": str(state), "boundary_kind": "DURABLE_STATE_BOUNDARY"}


def memory_block(config: str, state: Path) -> tuple[str, dict[str, Any]]:
    """Build model-input memory from actual durable stores. N → empty."""
    if config == "N":
        return "", {"config": "N", "used": False}
    if config == "A":
        envs = NotesExperienceStore(state).load_envelopes()
        if not envs:
            return "", {"config": "A", "used": False, "n": 0}
        block = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A):\n" + json.dumps(envs, ensure_ascii=False, indent=2)
        return block, {"config": "A", "used": True, "n": len(envs)}
    # C
    cfg = make_config("C", state / "labcfg", _app())
    try:
        soul_mem, soul_meta = cfg.memory_block(current_session="ignored", max_chars=3500)
        ledger = EvidenceContentLedger(state)
        snap = cfg.snapshot()
        view = render_comparable_experience(notes_envelopes=[], soul_snapshot=snap, content_ledger=ledger)
        soul_views = view.get("soul_with_lab_evidence_content") or []
        parts = []
        if soul_mem:
            parts.append("SOUL CONTEXT:\n" + soul_mem)
        if soul_views:
            parts.append("LAB EVIDENCE CONTENT:\n" + json.dumps(soul_views, ensure_ascii=False, indent=2))
        return "\n\n".join(parts), {
            "config": "C",
            "used": bool(parts),
            "belief_count": snap.get("belief_count", 0),
            "n_soul_views": len(soul_views),
            "soul_meta": soul_meta,
        }
    finally:
        cfg.close()


def find_belief(snap: dict[str, Any], target_id: str) -> dict[str, Any] | None:
    for b in snap.get("beliefs") or []:
        if b.get("belief_id") == target_id:
            return b
    return None


def readback_c(state: Path, belief_id: str | None = None) -> dict[str, Any]:
    cfg = make_config("C", state / "labcfg", _app())
    try:
        snap = cfg.snapshot()
        beliefs = snap.get("beliefs") or []
        if belief_id:
            b = find_belief(snap, belief_id)
            return {"found": b is not None, "belief": b, "belief_count": len(beliefs)}
        return {"belief_count": len(beliefs), "belief_ids": [b.get("belief_id") for b in beliefs]}
    finally:
        cfg.close()


def readback_a(state: Path) -> dict[str, Any]:
    envs = NotesExperienceStore(state).load_envelopes()
    return {"n_envelopes": len(envs), "envelopes": envs}


def persist_proposal(*, config: str, state: Path, text: str, seq_id: str, turn_id: str, user_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {
        "lane": "proposal",
        "marker_detected": "EXPERIENCE_PROPOSAL_JSON" in text,
        "parsed": False,
        "admission_attempted": False,
        "admission_accepted": False,
        "operations_generated": 0,
        "operations_executed": 0,
        "operations_succeeded": 0,
        "persisted": False,
        "readback": None,
        "rejection": None,
    }
    wrap = parse_experience_proposal(text)
    out["json_extracted"] = wrap.get("proposal") is not None or wrap.get("parsed") is True
    out["schema_valid"] = bool(wrap.get("parsed"))
    out["parsed"] = bool(wrap.get("parsed"))
    out["parse_reason"] = wrap.get("reason")
    if not wrap.get("parsed"):
        return out

    out["admission_attempted"] = True
    adm = admit_experience_proposal(
        config=config,
        proposal_wrap=wrap,
        family_id=seq_id,
        turn_id=turn_id if turn_id != "proposal" else "proposal",
        user_text=user_text,
        origin="model_proposal",
    )
    out["admission"] = {"accepted": adm.accepted, "code": adm.code, "message": adm.message}
    if not adm.accepted:
        out["rejection"] = adm.code
        return out
    out["admission_accepted"] = True

    if config == "A":
        if not adm.envelope:
            out["rejection"] = "NO_ENVELOPE"
            return out
        notes = NotesExperienceStore(state)
        wr = notes.append_envelope(adm.envelope, retention=adm.retention or retention_check())
        out["operations_generated"] = 1
        out["operations_executed"] = 1
        out["operations_succeeded"] = 1 if wr.get("accepted") else 0
        if wr.get("accepted"):
            rb = readback_a(state)
            out["persisted"] = rb["n_envelopes"] > 0
            out["readback"] = {"n_envelopes": rb["n_envelopes"]}
        else:
            out["rejection"] = wr.get("code")
        return out

    if config == "C":
        ops = adm.ops or []
        out["operations_generated"] = len(ops)
        if not ops:
            out["rejection"] = "NO_OPS"
            return out
        state.mkdir(parents=True, exist_ok=True)
        cfg = make_config("C", state / "labcfg", _app())
        try:
            results = apply_ops_with_content_ledger(
                cfg.bridge,
                ops,
                at=utc_stamp(),
                ledger=EvidenceContentLedger(state),
                retention=adm.retention or retention_check(),
            )
            out["operations_executed"] = len(results)
            out["operations_succeeded"] = sum(1 for r in results if r.get("accepted"))
            out["ops_results"] = [{"accepted": r.get("accepted"), "op": r.get("op"), "code": r.get("rejection_code")} for r in results]
            snap = cfg.snapshot()
            belief_id = None
            for b in snap.get("beliefs") or []:
                belief_id = b.get("belief_id")
                break
            # close and reopen for durable readback
        finally:
            cfg.close()
        rb = readback_c(state, belief_id)
        out["persisted"] = bool(rb.get("found")) and out["operations_succeeded"] == out["operations_generated"]
        out["readback"] = rb
        out["belief_id"] = belief_id
        if not out["persisted"]:
            out["rejection"] = "READBACK_FAILED"
        return out

    out["rejection"] = "UNKNOWN_CONFIG"
    return out


def persist_revision(*, config: str, state: Path, text: str, user_text: str, seq_id: str) -> dict[str, Any]:
    out: dict[str, Any] = {
        "lane": "revision",
        "marker_detected": "EXPERIENCE_REVISION_JSON" in text,
        "parsed": False,
        "admission_attempted": False,
        "admission_accepted": False,
        "operations_generated": 0,
        "operations_executed": 0,
        "operations_succeeded": 0,
        "revision_applied": False,
        "persisted": False,
        "readback": None,
        "rejection": None,
    }
    wrap = parse_revision_proposal(text)
    out["json_extracted"] = wrap.get("revision") is not None or wrap.get("parsed") is True
    out["schema_valid"] = bool(wrap.get("parsed"))
    out["parsed"] = bool(wrap.get("parsed"))
    out["parse_reason"] = wrap.get("reason")
    if not wrap.get("parsed"):
        return out

    target = (wrap.get("revision") or {}).get("target_belief_id")
    out["target_belief_id"] = target

    if config == "C":
        cfg = make_config("C", state / "labcfg", _app())
        try:
            snap = cfg.snapshot()
            current = find_belief(snap, target) if target else None
            if current is None:
                out["admission_attempted"] = True
                out["rejection"] = "TARGET_NOT_FOUND"
                out["admission"] = {"accepted": False, "code": "TARGET_NOT_FOUND"}
                return out
            # provenance / cell eligibility: belief_id must start with ea2-{seq}
            if not str(current.get("belief_id", "")).startswith(f"ea2-{seq_id.lower()}-"):
                out["admission_attempted"] = True
                out["rejection"] = "TARGET_WRONG_CELL"
                out["admission"] = {"accepted": False, "code": "TARGET_WRONG_CELL"}
                return out
            out["admission_attempted"] = True
            decision = admit_revision(revision_wrap=wrap, current_belief=current, user_text=user_text)
            out["admission"] = {"accepted": decision.accepted, "code": decision.code, "kind": decision.kind}
            if not decision.accepted:
                out["rejection"] = decision.code
                return out
            out["admission_accepted"] = True
            ops = decision.ops or []
            out["operations_generated"] = len(ops)
            if not ops:
                out["rejection"] = "NO_OPS"
                return out
            results = apply_ops_with_content_ledger(
                cfg.bridge,
                ops,
                at=utc_stamp(),
                ledger=EvidenceContentLedger(state),
                retention=retention_check(user_text),
            )
            out["operations_executed"] = len(results)
            out["operations_succeeded"] = sum(1 for r in results if r.get("accepted"))
            out["ops_results"] = [{"accepted": r.get("accepted"), "op": r.get("op")} for r in results]
        finally:
            cfg.close()
        rb = readback_c(state, target)
        # revision applied only if ops succeeded AND durable readback still finds belief
        out["revision_applied"] = out["operations_succeeded"] == out["operations_generated"] and bool(rb.get("found"))
        out["persisted"] = out["revision_applied"]
        out["readback"] = rb
        if not out["revision_applied"]:
            out["rejection"] = out["rejection"] or "REVISION_READBACK_FAILED"
        return out

    if config == "A":
        notes = NotesExperienceStore(state)
        envs = notes.load_envelopes()
        # require at least one prior experience envelope (not revision stub)
        prior = [e for e in envs if e.get("schema") == "experience-envelope-v2" or e.get("lesson")]
        out["admission_attempted"] = True
        if not prior:
            out["rejection"] = "TARGET_NOT_FOUND"
            out["admission"] = {"accepted": False, "code": "TARGET_NOT_FOUND"}
            return out
        # target string used as family marker
        if target and target != "UNKNOWN" and f"ea2-{seq_id.lower()}-" not in str(target) and seq_id.lower() not in str(target):
            # still allow ea2-seq-proposal form
            if not str(target).startswith(f"ea2-{seq_id.lower()}-"):
                out["rejection"] = "TARGET_WRONG_CELL"
                out["admission"] = {"accepted": False, "code": "TARGET_WRONG_CELL"}
                return out
        row = {
            "schema": "notes-revision-v1",
            "kind": "revision",
            "target_belief_id": target,
            "revision": wrap.get("revision"),
            "family_id": seq_id,
        }
        ret = retention_check(user_text, json.dumps(row, ensure_ascii=False))
        out["admission_accepted"] = ret.allow_durable
        out["admission"] = {"accepted": ret.allow_durable, "code": "NOTES_REVISION" if ret.allow_durable else ret.code}
        if not ret.allow_durable:
            out["rejection"] = ret.code
            return out
        out["operations_generated"] = 1
        wr = notes.append_envelope(row, retention=ret)
        out["operations_executed"] = 1
        out["operations_succeeded"] = 1 if wr.get("accepted") else 0
        rb = readback_a(state)
        rev_rows = [e for e in rb["envelopes"] if e.get("schema") == "notes-revision-v1"]
        out["revision_applied"] = bool(wr.get("accepted")) and len(rev_rows) > 0
        out["persisted"] = out["revision_applied"]
        out["readback"] = {"n_envelopes": rb["n_envelopes"], "n_revisions": len(rev_rows)}
        return out

    out["rejection"] = "UNKNOWN_CONFIG"
    return out
