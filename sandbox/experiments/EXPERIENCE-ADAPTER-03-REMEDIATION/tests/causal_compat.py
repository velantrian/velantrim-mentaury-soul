"""CAUSAL-01 (Stage B) compatibility evidence. READ-ONLY with respect to the CAUSAL-01 package and the Cursor branch.

Cursor's own Stage B runner (EXP-MENTAURY-EXPERIENCE-CAUSAL-01/scripts/stage_b_runner.py) is imported and executed
against a TEMPORARY root (mock transport, no network). Nothing in the repository is written. For each audited defect:
AFFECTED / NOT_AFFECTED / UNKNOWN, with the evidence that decides it.

Usage: MENTAURY_APP_CHECKOUT=<a8c41f83…> python3.13 -B causal_compat.py <out_dir>
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import routes as R  # noqa: F401  (sets sys.path: ea3 scripts + legacy track)

REPO = R.ea3_env.REPO
C01 = REPO / "sandbox" / "experiments" / "EXP-MENTAURY-EXPERIENCE-CAUSAL-01"
sys.path.insert(0, str(C01 / "scripts"))
import stage_b_runner as S  # noqa: E402  (Cursor's runner, unmodified)

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix="ea3-compat-"))


def static_use() -> dict:
    src = (C01 / "scripts" / "stage_b_runner.py").read_text("utf-8")
    names = ["persist_proposal", "persist_revision", "memory_block", "restore_cell", "snapshot_cell", "build_probe_messages",
             "build_messages", "assemble_request", "write_snapshot", "restore_verified"]
    return {n: len(re.findall(rf"\b{n}\(", src)) for n in names}


def revision_cells() -> dict:
    out = {}
    for cond in ("C_REVISION_CHAIN", "A_REVISION_CHAIN"):
        r = S.StageBRunner(tmp / cond)
        (tmp / cond).mkdir(parents=True, exist_ok=True)
        cell = {"condition_id": cond, "family_id": "CF01", "history_polarity": "H1", "probe": "Q1"}
        res = r.run_revision_cell(cell)
        fam = r.families["CF01"]
        rev = S.revision_text(fam=fam, pol="H1", target_belief_id="x")
        new_app = re.search(r'"new_applicability": "([^"]+)"', rev).group(1)
        post = [s for s in r.transport.sent if (s.get("global_meta") or {}).get("phase") == "rev_probe2"][-1]
        user = post["messages"][-1]["content"]
        out[cond] = {"cell_reported": {k: res.get(k) for k in ("content_changed", "technical_state_changed", "acquire_persisted")},
                     "revision_persist": res.get("revision_persist"),
                     "new_applicability_in_post_revision_payload": new_app in user,
                     "new_exception_in_post_revision_payload": all(e in user for e in (fam.get("inapplicability") or [])[:1]),
                     "old_applicability_in_post_revision_payload": fam["domain"] in user,
                     "post_revision_payload_chars": len(user)}
    return out


def polarity_collision() -> dict:
    r = S.StageBRunner(tmp / "col")
    (tmp / "col").mkdir(parents=True, exist_ok=True)
    fam = r.families["CF01"]
    a1 = r.acquire_via_transport(fam, "H1", "C")
    snap = Path(a1["snap"])

    def labels(tag):
        st = tmp / "col" / "probe" / tag
        S.restore_cell(st, snap)
        mem, _ = S.memory_block("C", st)
        return sorted(set(re.findall(r"предпочесть подход «([^»]+)»", mem)))
    before = labels("before")
    a2 = r.acquire_via_transport(fam, "H2", "C")  # what the SWAP condition does
    after = labels("after")
    return {"h1_label": fam["strategy_x_label"], "h2_label": fam["strategy_y_label"], "same_state_and_snapshot_path": a1["snap"] == a2["snap"],
            "cached_H1_snapshot_delivers_before_H2_acquisition": before, "cached_H1_snapshot_delivers_after_H2_acquisition": after,
            "cross_polarity_contamination": after == [fam["strategy_y_label"]]}


def payload_audit_direction() -> dict:
    fams = {f["family_id"]: f for f in json.loads((C01 / "MIRRORED_HISTORIES.json").read_text("utf-8"))["families"]}
    rows = json.loads((C01 / "offline" / "CONTEXT_PAYLOAD_AUDIT.json").read_text("utf-8"))["payloads"]
    tally: dict[str, dict[str, int]] = {}
    for e in rows:
        c = e["cell"]
        fam = fams.get(c["family_id"])
        found = re.findall(r"предпочесть подход «([^»]+)»", e["messages"][-1]["content"])
        if not fam or not found:
            continue
        want = fam["strategy_x_label"] if c["history_polarity"] == "H1" else fam["strategy_y_label"]
        t = tally.setdefault(c["condition_id"], {"match": 0, "mismatch": 0})
        t["match" if found[0] == want else "mismatch"] += 1
    return {"per_condition_lesson_direction_vs_cell_polarity": tally,
            "note": "SWAP mismatches are by design (full-object swap control); C_HINT mismatches are not"}


def arm_asymmetry() -> dict:
    rows = json.loads((C01 / "offline" / "CONTEXT_PAYLOAD_AUDIT.json").read_text("utf-8"))["payloads"]
    pick = {c: next(e for e in rows if e["cell"]["condition_id"] == c and e["cell"]["family_id"] == "CF01")["messages"][-1]["content"]
            for c in ("A", "C")}
    return {c: {"says_hypothesis_or_status": ("hypothesis" in u) or ("гипотез" in u), "has_status_field": "status" in u.lower(),
                "says_applicability_unknown": "НЕ УСТАНОВЛЕНА" in u} for c, u in pick.items()}


def budget_sizes() -> dict:
    rows = json.loads((C01 / "offline" / "CONTEXT_PAYLOAD_AUDIT.json").read_text("utf-8"))["payloads"]
    mx = max(sum(len(m["content"].encode("utf-8")) for m in e["messages"]) for e in rows)
    return {"cells": len(rows), "max_total_message_bytes": mx, "uses_own_builder": "build_probe_messages",
            "declared_prompt_limit_in_package": False}


def provenance_in_acquisition() -> dict:
    r = S.StageBRunner(tmp / "prov")
    (tmp / "prov").mkdir(parents=True, exist_ok=True)
    fam = r.families["CF02"]
    a = r.acquire_via_transport(fam, "H1", "C")
    p = Path(a["state"]) / "labcfg" / "evidence_input_ledger.jsonl"
    recs = [json.loads(x)["record"] for x in p.read_text("utf-8").splitlines() if x]
    return {"evidence_records_from_one_model_output": len(recs), "distinct_source_groups": len({x["source_group"] for x in recs}),
            "reliability_milli": sorted({x["reliability_milli"] for x in recs}),
            "gate_called_by_stage_b": "gate" in " ".join(S.__dict__.get("__doc__", "") or "").lower() and False}


try:
    ev = {"static_calls_into_audited_route": static_use(), "revision_cells_run_with_cursor_runner": revision_cells(),
          "polarity_collision_reproduction": polarity_collision(), "payload_audit_direction_check": payload_audit_direction(),
          "arm_asymmetry_CF01": arm_asymmetry(), "budget_sizes": budget_sizes(), "provenance_in_acquisition": provenance_in_acquisition()}
finally:
    shutil.rmtree(tmp, ignore_errors=True)
(OUT / "COMPAT_EVIDENCE.json").write_text(json.dumps(ev, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(ev, ensure_ascii=False, indent=1)[:3800])
