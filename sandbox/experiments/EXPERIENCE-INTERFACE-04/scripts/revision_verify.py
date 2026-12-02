#!/usr/bin/env python3
"""Before/after revision verification — без ложноположительных semantics."""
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


def _expected_refs_from_ops(ops_results: list[dict[str, Any]]) -> set[str]:
    refs: set[str] = set()
    for r in ops_results:
        op = r.get("op") if isinstance(r.get("op"), dict) else r
        if isinstance(op, dict):
            ref = op.get("evidence_ref")
            if isinstance(ref, str) and ref:
                refs.add(ref)
        # also nested
        if isinstance(r.get("evidence_ref"), str) and r["evidence_ref"]:
            refs.add(r["evidence_ref"])
    return refs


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
    out: dict[str, Any] = {
        "verified": False,
        "substantive": False,
        "revision_recorded": False,
        "expected_state_change_verified": False,
        "updated_experience_retrieved": False,
        "behavioral_effect": "BEHAVIORAL_EFFECT_NOT_TESTED",
        "code": None,
        "changes": {},
    }

    if kind == "no_change":
        out["code"] = "NO_CHANGE_NOOP"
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

    before_against = list(before.get("evidence_against") or [])
    after_against = list(after.get("evidence_against") or [])
    before_for = list(before.get("evidence_for") or [])
    after_for = list(after.get("evidence_for") or [])
    new_soul_refs = [x for x in after_against if x not in before_against] + [
        x for x in after_for if x not in before_for
    ]
    soul_grew = bool(new_soul_refs)

    ledger_grew = len(after_ledger) > len(before_ledger)
    new_rows = after_ledger[len(before_ledger) :] if ledger_grew else []
    expected_refs = _expected_refs_from_ops(ops_results)

    # Точное соответствие: новый ref должен быть среди ожидаемых ops evidence_ref
    soul_ref_match = bool(new_soul_refs) and all(ref in expected_refs for ref in new_soul_refs) if expected_refs else False
    # Если ops не экспортируют evidence_ref в results — требуем ledger content semantics
    ledger_refs = [r.get("evidence_ref") for r in new_rows if r.get("evidence_ref")]
    ledger_ref_match = bool(ledger_refs) and (
        all(ref in expected_refs for ref in ledger_refs) if expected_refs else True
    )

    joined = json.dumps(new_rows, ensure_ascii=False) if new_rows else ""
    expected_markers = {
        "limit_applicability": ["limit_applicability", "new_applicability"],
        "refine": ["refine", "refined_lesson"],
        "contradict": ["contradict"],
        "refute": ["refute"],
    }
    markers = expected_markers.get(kind or "", [kind or ""])
    # Содержание нового основания: все ключевые маркеры kind должны присутствовать в новом ledger
    content_ok = bool(new_rows) and all(m and m in joined for m in markers if m)

    if ledger_grew or soul_grew:
        out["revision_recorded"] = True
        out["code"] = "REVISION_RECORDED"

    if not ledger_grew and not soul_grew:
        if before.get("statement") and after.get("statement") == before.get("statement"):
            out["code"] = "STATEMENT_PRESERVED_OPS_OK"
            out["note"] = "statement preserved + ops accepted is NOT sufficient proof of substantive revision"
            return out
        out["code"] = "NO_LEDGER_OR_SOUL_EVIDENCE_GROWTH"
        return out

    # Без точного ref match + content — не substantive
    if expected_refs and not (soul_ref_match or ledger_ref_match):
        out["code"] = "EVIDENCE_REF_NOT_MATCHING_OPS"
        out["changes"] = {"new_soul_refs": new_soul_refs, "expected_refs": sorted(expected_refs)}
        return out
    if not content_ok and not (soul_ref_match and kind):
        # soul-only path: require kind marker in ops content if ledger empty of semantics
        ops_blob = json.dumps(ops_results, ensure_ascii=False)
        if not any(m and m in ops_blob for m in markers if m):
            out["code"] = "NEW_EVIDENCE_MISSING_EXPECTED_SEMANTICS"
            return out

    # Independent re-read of experience after mutation
    rb = readback_c(state, target_belief_id)
    retrieved = bool(rb.get("found")) and (rb.get("belief") or {}).get("belief_id") == target_belief_id
    out["updated_experience_retrieved"] = retrieved
    if not retrieved:
        out["code"] = "UPDATED_EXPERIENCE_NOT_RETRIEVED"
        return out

    out["expected_state_change_verified"] = True
    out["verified"] = True
    out["substantive"] = True
    out["code"] = "EXPECTED_STATE_CHANGE_VERIFIED"
    out["changes"] = {
        "ledger_delta": len(after_ledger) - len(before_ledger),
        "evidence_against_delta": len(after_against) - len(before_against),
        "evidence_for_delta": len(after_for) - len(before_for),
        "new_evidence_refs": ledger_refs or new_soul_refs,
    }
    return out


def verify_a_revision(
    *,
    before_envs: list[dict[str, Any]],
    after_envs: list[dict[str, Any]],
    target_belief_id: str | None,
    kind: str | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "verified": False,
        "substantive": False,
        "revision_recorded": False,
        "expected_state_change_verified": False,
        "updated_experience_retrieved": False,
        "behavioral_effect": "BEHAVIORAL_EFFECT_NOT_TESTED",
        "code": None,
    }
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
    out["revision_recorded"] = True
    if newest.get("target_belief_id") != target_belief_id:
        out["code"] = "REVISION_TARGET_MISMATCH"
        return out
    rev = newest.get("revision") or {}
    if kind and rev.get("kind") != kind:
        out["code"] = "REVISION_KIND_MISMATCH"
        return out
    # Содержание: grounds / kind must be present in recorded revision
    if not rev.get("kind") or not (rev.get("grounds") or rev.get("new_applicability") or rev.get("refined_lesson")):
        out["code"] = "REVISION_RECORDED_BUT_CONTENT_INCOMPLETE"
        return out

    # Updated experience retrieved = envelopes include newest revision and prior experience
    prior = [e for e in after_envs if e.get("schema") == "experience-envelope-v2" or e.get("lesson")]
    out["updated_experience_retrieved"] = bool(prior) and newest in after_envs
    if not out["updated_experience_retrieved"]:
        out["code"] = "UPDATED_EXPERIENCE_NOT_RETRIEVED"
        return out

    # Notes adapter: record append is REVISION_RECORDED; substantive only if content+target+kind match
    out["expected_state_change_verified"] = True
    out["verified"] = True
    out["substantive"] = True
    out["code"] = "EXPECTED_STATE_CHANGE_VERIFIED"
    out["changes"] = {"revision_records_delta": len(after_rev) - len(before_rev)}
    return out
