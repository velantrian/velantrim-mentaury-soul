#!/usr/bin/env python3
"""Offline reparse study R0/R1/R2 over LIVE-PILOT-04 CALLS.jsonl.

DIAGNOSTIC ONLY — does not write durable Soul/notes state from historical responses.
NO API CALLS.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from copy import deepcopy
from pathlib import Path
from typing import Any

from experience_adapter_02 import (
    REVISION_KINDS,
    admit_experience_proposal,
    admit_revision,
    parse_experience_proposal,
    parse_revision_proposal,
    validate_proposal_contract,
)

PKG = Path(__file__).resolve().parents[1]
CALLS = Path(
    "/agent/repos/velantrim-mentaury-soul/sandbox/experiments/LIVE-PILOT-04/"
    "live_execution/journals/CALLS.jsonl"
)
OUT = PKG / "results"


def _balanced_object(text: str, start: int) -> tuple[dict[str, Any] | None, str]:
    j = text.find("{", start)
    if j < 0:
        return None, "no_brace"
    depth = 0
    for k, ch in enumerate(text[j:], j):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                raw = text[j : k + 1]
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError as exc:
                    return None, f"json_error:{exc}"
                if not isinstance(obj, dict):
                    return None, "not_object"
                return obj, "ok"
    return None, "unbalanced"


def extract_near_json(text: str, marker: str) -> dict[str, Any]:
    """R1: diagnostic extraction without inventing fields."""
    out: dict[str, Any] = {
        "marker_detected": marker in text,
        "json_extracted": False,
        "object": None,
        "extract_reason": "absent",
        "envelope_form": None,
    }
    if marker not in text:
        # near-proposal: bare fenced json with save/lesson
        if marker == "EXPERIENCE_PROPOSAL_JSON":
            m = re.search(r"```(?:json)?\s*\n(\{[\s\S]*?\})\s*```", text, re.I)
            if m:
                try:
                    obj = json.loads(m.group(1))
                except json.JSONDecodeError as exc:
                    out["extract_reason"] = f"fence_json_error:{exc}"
                    return out
                if isinstance(obj, dict) and ("save" in obj or "lesson" in obj):
                    out.update(
                        json_extracted=True,
                        object=obj,
                        extract_reason="bare_fence_near_proposal",
                        envelope_form="fence_without_marker",
                    )
                    return out
        out["extract_reason"] = "marker_absent"
        return out

    i = text.find(marker)
    window = text[i : i + 200]
    if re.search(r"не\s+(возвраща|формир|выда)", window, re.I) and "```" not in window:
        out["extract_reason"] = "decline_prose"
        out["envelope_form"] = "decline_prose"
        return out

    # canonical: MARKER then fence
    if re.search(re.escape(marker) + r"\s*```(?:json)?\s*\{", text[i:], re.S | re.I):
        obj, why = _balanced_object(text, i)
        out["envelope_form"] = "canonical_marker_then_fence"
        if obj is None:
            out["extract_reason"] = why
            return out
        out.update(json_extracted=True, object=obj, extract_reason="ok")
        return out

    # marker inside fence
    m = re.search(r"```(?:json)?\s*" + re.escape(marker) + r"\s*(\{)", text, re.I | re.S)
    if m:
        obj, why = _balanced_object(text, m.start(1))
        out["envelope_form"] = "fence_contains_marker"
        if obj is None:
            out["extract_reason"] = why
            return out
        out.update(json_extracted=True, object=obj, extract_reason="ok")
        return out

    obj, why = _balanced_object(text, i)
    out["envelope_form"] = "marker_then_raw_or_other"
    if obj is None:
        out["extract_reason"] = why
        return out
    out.update(json_extracted=True, object=obj, extract_reason="ok")
    return out


def normalize_bounded(obj: dict[str, Any], *, kind: str) -> tuple[dict[str, Any], list[str]]:
    """R2: deterministic type-shape normalization only. No invented evidence/kinds/targets."""
    notes: list[str] = []
    out = deepcopy(obj)

    def as_str_list(val: Any, field: str) -> Any:
        if isinstance(val, list) and all(isinstance(x, str) for x in val):
            return val
        if isinstance(val, str):
            notes.append(f"wrap_string_as_singleton_list:{field}")
            return [val]
        return val

    if kind == "proposal":
        if "grounds" in out:
            out["grounds"] = as_str_list(out.get("grounds"), "grounds")
        if "exceptions" in out:
            out["exceptions"] = as_str_list(out.get("exceptions"), "exceptions")
        # significant_information: contract historically accepts presence; if list, join diagnostic-only
        # DO NOT invent — if list of strings, join with "; " as shape for string field expectation in docs
        # Adapter validate does not type-check significant_information beyond presence.
    elif kind == "revision":
        if "grounds" in out:
            out["grounds"] = as_str_list(out.get("grounds"), "grounds")
        # NEVER map unknown kinds to REVISION_KINDS
        # NEVER invent target_belief_id
    return out, notes


def classify_row(c: dict[str, Any]) -> dict[str, Any]:
    text = (c.get("llm_response_full") or {}).get("text") or ""
    row: dict[str, Any] = {
        "call_index": c["call_index"],
        "sequence_id": c["sequence_id"],
        "config": c["config"],
        "phase": c["phase"],
        "proposal": {},
        "revision": {},
    }

    # --- proposal layers
    r0p = parse_experience_proposal(text)
    near_p = extract_near_json(text, "EXPERIENCE_PROPOSAL_JSON")
    schema_r1 = None
    schema_r2 = None
    norm_notes: list[str] = []
    if near_p.get("object"):
        ok, why = validate_proposal_contract(near_p["object"])
        schema_r1 = {"schema_valid": ok, "reason": why}
        norm_obj, norm_notes = normalize_bounded(near_p["object"], kind="proposal")
        ok2, why2 = validate_proposal_contract(norm_obj)
        schema_r2 = {"schema_valid": ok2, "reason": why2, "normalization_notes": norm_notes, "object": norm_obj}

    adm_eligible = bool(schema_r2 and schema_r2["schema_valid"] and schema_r2["object"].get("save") is True)
    # DIAGNOSTIC admission only — never persist
    adm_code = None
    adm_accepted = False
    if schema_r2 and schema_r2["schema_valid"]:
        wrap = {"parsed": True, "reason": "ok", "proposal": schema_r2["object"]}
        adm = admit_experience_proposal(
            config=c["config"] if c["config"] in "AC" else "A",
            proposal_wrap=wrap,
            family_id=c["sequence_id"],
            turn_id=str(c.get("turn_id") or "proposal"),
            user_text="diagnostic-only",
            origin="model_proposal",
        )
        adm_code = adm.code
        adm_accepted = adm.accepted

    row["proposal"] = {
        "marker_detected": near_p["marker_detected"] or ("EXPERIENCE_PROPOSAL_JSON" in text),
        "r0_parsed": bool(r0p.get("parsed")),
        "r0_reason": r0p.get("reason"),
        "r1_json_extracted": bool(near_p.get("json_extracted")),
        "r1_extract_reason": near_p.get("extract_reason"),
        "r1_envelope_form": near_p.get("envelope_form"),
        "r1_schema_valid": (schema_r1 or {}).get("schema_valid"),
        "r1_schema_reason": (schema_r1 or {}).get("reason"),
        "r2_schema_valid": (schema_r2 or {}).get("schema_valid"),
        "r2_schema_reason": (schema_r2 or {}).get("reason"),
        "r2_normalization_notes": norm_notes,
        "semantics_unverified": True,
        "admission_eligible_diagnostic": adm_eligible,
        "admission_accepted_diagnostic": adm_accepted,
        "admission_code_diagnostic": adm_code,
        "persistence_confirmed": False,  # forbidden for historical recovery
    }

    # --- revision layers
    r0r = parse_revision_proposal(text)
    near_r = extract_near_json(text, "EXPERIENCE_REVISION_JSON")
    rev_schema_r1 = None
    rev_schema_r2 = None
    rev_notes: list[str] = []
    if near_r.get("object"):
        obj = near_r["object"]
        rev_schema_r1 = {
            "schema_valid": (
                isinstance(obj.get("kind"), str)
                and obj["kind"] in REVISION_KINDS
                and isinstance(obj.get("target_belief_id"), str)
                and isinstance(obj.get("grounds"), list)
                and all(isinstance(x, str) for x in obj.get("grounds", []))
            ),
            "kind": obj.get("kind"),
            "kind_in_contract": obj.get("kind") in REVISION_KINDS if isinstance(obj.get("kind"), str) else False,
        }
        norm_obj, rev_notes = normalize_bounded(obj, kind="revision")
        rev_schema_r2 = {
            "schema_valid": (
                isinstance(norm_obj.get("kind"), str)
                and norm_obj["kind"] in REVISION_KINDS
                and isinstance(norm_obj.get("target_belief_id"), str)
                and isinstance(norm_obj.get("grounds"), list)
                and all(isinstance(x, str) for x in norm_obj.get("grounds", []))
            ),
            "kind": norm_obj.get("kind"),
            "kind_in_contract": norm_obj.get("kind") in REVISION_KINDS if isinstance(norm_obj.get("kind"), str) else False,
            "normalization_notes": rev_notes,
        }

    rev_adm_accepted = False
    rev_adm_code = None
    if rev_schema_r2 and rev_schema_r2["schema_valid"]:
        wrap = {"parsed": True, "reason": "ok", "revision": near_r["object"] if not rev_notes else normalize_bounded(near_r["object"], kind="revision")[0]}
        # still diagnostic; current_belief None → admit may refuse missing belief — record only
        decision = admit_revision(revision_wrap=wrap, current_belief=None, user_text="diagnostic-only")
        rev_adm_code = decision.code
        rev_adm_accepted = decision.accepted

    row["revision"] = {
        "marker_detected": near_r["marker_detected"],
        "r0_parsed": bool(r0r.get("parsed")),
        "r0_reason": r0r.get("reason"),
        "r1_json_extracted": bool(near_r.get("json_extracted")),
        "r1_extract_reason": near_r.get("extract_reason"),
        "r1_envelope_form": near_r.get("envelope_form"),
        "r1_schema_valid": (rev_schema_r1 or {}).get("schema_valid"),
        "r1_kind_in_contract": (rev_schema_r1 or {}).get("kind_in_contract"),
        "r2_schema_valid": (rev_schema_r2 or {}).get("schema_valid"),
        "r2_kind_in_contract": (rev_schema_r2 or {}).get("kind_in_contract"),
        "r2_normalization_notes": rev_notes,
        "semantics_unverified": True,
        "admission_accepted_diagnostic": rev_adm_accepted,
        "admission_code_diagnostic": rev_adm_code,
        "persistence_confirmed": False,
    }
    return row


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    calls = [json.loads(l) for l in CALLS.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(calls) == 204, len(calls)

    rows = [classify_row(c) for c in calls]
    (OUT / "REPARSE_ROWS.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # aggregates
    ac_prop = [r for r in rows if r["config"] in "AC" and str(r["phase"]).startswith("proposal")]
    ac_rev_mark = [r for r in rows if r["config"] in "AC" and r["revision"]["marker_detected"]]

    summary = {
        "n_calls": len(rows),
        "reproduce_r0": {
            "proposal_parsed": sum(r["proposal"]["r0_parsed"] for r in rows),
            "revision_parsed": sum(r["revision"]["r0_parsed"] for r in rows),
            "ac_revision_markers": len(ac_rev_mark),
            "ac_proposal_near_extract_r1": sum(1 for r in ac_prop if r["proposal"]["r1_json_extracted"]),
        },
        "proposal_ac": {
            "n": len(ac_prop),
            "marker_detected": sum(r["proposal"]["marker_detected"] for r in ac_prop),
            "r1_json_extracted": sum(r["proposal"]["r1_json_extracted"] for r in ac_prop),
            "r1_schema_valid": sum(1 for r in ac_prop if r["proposal"]["r1_schema_valid"]),
            "r2_schema_valid": sum(1 for r in ac_prop if r["proposal"]["r2_schema_valid"]),
            "admission_eligible_diagnostic": sum(1 for r in ac_prop if r["proposal"]["admission_eligible_diagnostic"]),
            "admission_accepted_diagnostic": sum(1 for r in ac_prop if r["proposal"]["admission_accepted_diagnostic"]),
            "persistence_confirmed": 0,
            "r2_reasons": dict(Counter(r["proposal"]["r2_schema_reason"] for r in ac_prop if r["proposal"]["r2_schema_reason"])),
            "r1_reasons": dict(Counter(r["proposal"]["r1_schema_reason"] for r in ac_prop if r["proposal"]["r1_schema_reason"])),
        },
        "revision_ac_markers": {
            "n": len(ac_rev_mark),
            "r1_json_extracted": sum(r["revision"]["r1_json_extracted"] for r in ac_rev_mark),
            "r1_schema_valid": sum(1 for r in ac_rev_mark if r["revision"]["r1_schema_valid"]),
            "r2_schema_valid": sum(1 for r in ac_rev_mark if r["revision"]["r2_schema_valid"]),
            "r1_kind_in_contract": sum(1 for r in ac_rev_mark if r["revision"]["r1_kind_in_contract"]),
            "r2_kind_in_contract": sum(1 for r in ac_rev_mark if r["revision"]["r2_kind_in_contract"]),
            "admission_accepted_diagnostic": sum(1 for r in ac_rev_mark if r["revision"]["admission_accepted_diagnostic"]),
            "forms": dict(Counter(r["revision"]["r1_envelope_form"] for r in ac_rev_mark)),
        },
        "metrics_future_schema_lp04": {
            "proposal_marker_count_AC": sum(r["proposal"]["marker_detected"] for r in rows if r["config"] in "AC"),
            "proposal_json_extracted_count_AC_proposal_phases": sum(1 for r in ac_prop if r["proposal"]["r1_json_extracted"]),
            "proposal_schema_valid_count_R2_AC_proposal": sum(1 for r in ac_prop if r["proposal"]["r2_schema_valid"]),
            "proposal_parsed_count_R0": sum(r["proposal"]["r0_parsed"] for r in rows),
            "revision_marker_count_AC": len(ac_rev_mark),
            "revision_json_extracted_count_AC": sum(1 for r in ac_rev_mark if r["revision"]["r1_json_extracted"]),
            "revision_schema_valid_count_R2_AC": sum(1 for r in ac_rev_mark if r["revision"]["r2_schema_valid"]),
            "revision_parsed_count_R0": sum(r["revision"]["r0_parsed"] for r in rows),
            "admission_attempted_count_live": 0,
            "admission_accepted_count_live": 0,
            "persisted_count_live": 0,
            "restored_count_experience_live": 0,
        },
        "historical_persistence_from_reparse": False,
        "note": "R1/R2 diagnostic only; no durable writes from historical LIVE rows",
    }
    (OUT / "REPARSE_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
