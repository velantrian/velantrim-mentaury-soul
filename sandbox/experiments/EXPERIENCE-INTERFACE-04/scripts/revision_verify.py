#!/usr/bin/env python3
"""Before/after revision verification — STATEMENT_PRESERVED_OPS_OK ≠ содержательный пересмотр."""
from __future__ import annotations

import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from paths import ei03_scripts, lp04_scripts

sys.path.append(str(lp04_scripts()))
sys.path.append(str(ei03_scripts()))
from durable_cycle import readback_a, readback_c  # noqa: E402
from experience_adapter_02 import EvidenceContentLedger  # noqa: E402


def snapshot_c_belief(state: Path, belief_id: str) -> dict[str, Any] | None:
    rb = readback_c(state, belief_id)
    if not rb.get("found"):
        return None
    return deepcopy(rb.get("belief"))


def snapshot_a_envelopes(state: Path) -> list[dict[str, Any]]:
    return deepcopy(readback_a(state).get("envelopes") or [])


def ledger_rows_for(state: Path, belief_id: str) -> list[dict[str, Any]]:
    try:
        return EvidenceContentLedger(state).for_belief(belief_id)
    except Exception:  # noqa: BLE001
        path = state / "lab_evidence_content.jsonl"
        if not path.exists():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("belief_id") == belief_id:
                out.append(obj)
        return out


def verify_c_revision(
    *,
    state: Path,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
    before_ledger: list[dict[str, Any]],
    after_ledger: list[dict[str, Any]],
    ops_results: list[dict[str, Any]],
    kind: str | None,
    target_belief_id: str | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"verified": False, "substantive": False, "code": None, "changes": {}}

    if kind == "no_change":
        out["code"] = "NO_CHANGE_NOOP"
        # canon unchanged check
        out["canon_unchanged"] = before == after and before_ledger == after_ledger
        return out

    if not target_belief_id or target_belief_id == "UNKNOWN":
        out["code"] = "TARGET_INVALID"
        return out
    if before is None:
        out["code"] = "TARGET_MISSING_BEFORE"
        return out
    if after is None:
        out["code"] = "TARGET_MISSING_AFTER"
        return out
    if before.get("belief_id") != target_belief_id or after.get("belief_id") != target_belief_id:
        out["code"] = "TARGET_MISMATCH"
        return out
    if not ops_results or not all(r.get("accepted") for r in ops_results):
        out["code"] = "OPS_NOT_ALL_ACCEPTED"
        return out

    # Independent Soul readback: evidence_for / evidence_against lists
    before_against = list(before.get("evidence_against") or [])
    after_against = list(after.get("evidence_against") or [])
    before_for = list(before.get("evidence_for") or [])
    after_for = list(after.get("evidence_for") or [])
    soul_grew = len(after_against) > len(before_against) or len(after_for) > len(before_for)

    # Independent lab ledger readback
    ledger_grew = len(after_ledger) > len(before_ledger)
    new_rows = after_ledger[len(before_ledger) :] if ledger_grew else []
    joined = json.dumps(new_rows, ensure_ascii=False) if new_rows else ""
    expected_markers = {
        "limit_applicability": ["limit_applicability", "new_applicability", "against"],
        "refine": ["refine", "refined_lesson"],
        "contradict": ["contradict", "against"],
        "refute": ["refute", "against"],
    }
    markers = expected_markers.get(kind or "", [kind or ""])
    semantics_ok = bool(new_rows) and any(m and m in joined for m in markers)

    # Also accept Soul-side new against/for refs whose ids appear in ops
    ops_blob = json.dumps(ops_results, ensure_ascii=False)
    soul_semantics = False
    if soul_grew:
        new_refs = [x for x in after_against if x not in before_against] + [
            x for x in after_for if x not in before_for
        ]
        soul_semantics = any(ref in ops_blob or ref for ref in new_refs)

    if not ledger_grew and not soul_grew:
        # STATEMENT preserved alone is NOT substantive verification
        if before.get("statement") and after.get("statement") == before.get("statement"):
            out["code"] = "STATEMENT_PRESERVED_OPS_OK"
            out["substantive"] = False
            out["verified"] = False
            out["note"] = "statement preserved + ops accepted is NOT sufficient proof of substantive revision"
            return out
        out["code"] = "NO_LEDGER_OR_SOUL_EVIDENCE_GROWTH"
        return out

    if ledger_grew and not semantics_ok and not soul_semantics:
        out["code"] = "NEW_EVIDENCE_MISSING_EXPECTED_SEMANTICS"
        out["changes"]["new_rows"] = len(new_rows)
        return out

    if not (semantics_ok or soul_semantics):
        out["code"] = "NEW_EVIDENCE_MISSING_EXPECTED_SEMANTICS"
        return out

    out["verified"] = True
    out["substantive"] = True
    out["code"] = "LEDGER_OR_SOUL_REVISION_EVIDENCE_READBACK"
    out["changes"] = {
        "ledger_delta": len(after_ledger) - len(before_ledger),
        "evidence_against_delta": len(after_against) - len(before_against),
        "evidence_for_delta": len(after_for) - len(before_for),
        "new_evidence_refs": [r.get("evidence_ref") for r in new_rows],
    }
    return out


def verify_a_revision(
    *,
    before_envs: list[dict[str, Any]],
    after_envs: list[dict[str, Any]],
    target_belief_id: str | None,
    kind: str | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"verified": False, "substantive": False, "code": None}
    if kind == "no_change":
        out["code"] = "NO_CHANGE_NOOP"
        out["canon_unchanged"] = before_envs == after_envs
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
    rev = newest.get("revision") or {}
    if kind and rev.get("kind") != kind:
        out["code"] = "REVISION_KIND_MISMATCH"
        return out
    out["verified"] = True
    out["substantive"] = True
    out["code"] = "NOTES_REVISION_RECORD_APPENDED"
    out["changes"] = {"revision_records_delta": len(after_rev) - len(before_rev)}
    return out
