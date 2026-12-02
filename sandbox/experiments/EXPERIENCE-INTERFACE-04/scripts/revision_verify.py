#!/usr/bin/env python3
"""Before/after verification of revision — не только «belief still found»."""
from __future__ import annotations

import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from paths import ei03_scripts

sys.path.append(str(ei03_scripts()))
from durable_cycle import find_belief, readback_a, readback_c  # noqa: E402


def snapshot_c_belief(state: Path, belief_id: str) -> dict[str, Any] | None:
    rb = readback_c(state, belief_id)
    if not rb.get("found"):
        return None
    return deepcopy(rb.get("belief"))


def snapshot_a_envelopes(state: Path) -> list[dict[str, Any]]:
    return deepcopy(readback_a(state).get("envelopes") or [])


def verify_c_revision(
    *,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
    ops_results: list[dict[str, Any]],
    kind: str | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "verified": False,
        "code": None,
        "changes": {},
    }
    if before is None or after is None:
        out["code"] = "MISSING_BEFORE_OR_AFTER"
        return out
    if before.get("belief_id") != after.get("belief_id"):
        out["code"] = "BELIEF_ID_CHANGED"
        return out

    # evidence ops should succeed
    if not ops_results or not all(r.get("accepted") for r in ops_results):
        out["code"] = "OPS_NOT_ALL_ACCEPTED"
        return out

    # Semantic checks supported by adapter (evidence-against / refine as evidence)
    # Compare evidence counts / status / statement preservation
    bef_ev = before.get("evidence") or before.get("evidences") or []
    aft_ev = after.get("evidence") or after.get("evidences") or []
    # Some snapshots expose evidence_count
    bef_n = before.get("evidence_count")
    aft_n = after.get("evidence_count")
    if isinstance(bef_n, int) and isinstance(aft_n, int):
        out["changes"]["evidence_count_delta"] = aft_n - bef_n
        if aft_n <= bef_n and kind in {"limit_applicability", "refine", "contradict", "refute"}:
            # may still be ok if nested differently — check status/statement
            pass
        elif aft_n > bef_n:
            out["verified"] = True
            out["code"] = "EVIDENCE_COUNT_INCREASED"
            return out

    if isinstance(bef_ev, list) and isinstance(aft_ev, list) and len(aft_ev) > len(bef_ev):
        out["verified"] = True
        out["code"] = "EVIDENCE_LIST_GREW"
        out["changes"]["evidence_len_delta"] = len(aft_ev) - len(bef_ev)
        return out

    # statement should remain for limit_applicability (evidence-against path)
    if before.get("statement") and after.get("statement") == before.get("statement"):
        # If we can't see evidence growth in snapshot schema, mark supported-but-opaque
        if kind == "limit_applicability":
            out["verified"] = True
            out["code"] = "STATEMENT_PRESERVED_OPS_OK"
            out["changes"]["statement_unchanged"] = True
            out["note"] = "Adapter records limit via evidence; snapshot may not expose nested evidence list"
            return out

    out["code"] = "NOT_SUPPORTED_OR_UNVERIFIABLE_SNAPSHOT_SHAPE"
    out["changes"]["before_keys"] = sorted(before.keys())
    out["changes"]["after_keys"] = sorted(after.keys())
    return out


def verify_a_revision(
    *,
    before_envs: list[dict[str, Any]],
    after_envs: list[dict[str, Any]],
    target_belief_id: str | None,
    kind: str | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"verified": False, "code": None}
    if kind == "no_change":
        out["code"] = "NO_CHANGE_NOOP"
        out["verified"] = False
        return out
    if not target_belief_id or target_belief_id == "UNKNOWN":
        out["code"] = "UNKNOWN_TARGET_REJECT_EXPECTED"
        return out

    before_rev = [e for e in before_envs if e.get("schema") == "notes-revision-v1"]
    after_rev = [e for e in after_envs if e.get("schema") == "notes-revision-v1"]
    if len(after_rev) <= len(before_rev):
        out["code"] = "NO_NEW_REVISION_RECORD"
        return out
    newest = after_rev[-1]
    if newest.get("target_belief_id") != target_belief_id:
        out["code"] = "REVISION_TARGET_MISMATCH"
        return out
    # effective memory includes revision
    blob = json.dumps(after_envs, ensure_ascii=False)
    if target_belief_id not in blob:
        out["code"] = "TARGET_NOT_IN_MEMORY"
        return out
    out["verified"] = True
    out["code"] = "NOTES_REVISION_RECORD_APPENDED"
    out["changes"] = {"revision_records_delta": len(after_rev) - len(before_rev)}
    return out
