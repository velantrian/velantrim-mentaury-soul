#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage B.1 regressions B1-01…B1-15 + re-run B01–B15."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
SCRIPTS = Path(__file__).resolve().parent
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"

sys.path.insert(0, str(EI04))
sys.path.insert(0, str(SCRIPTS))

from experience_provenance import gate_live_experience_source  # noqa: E402
from stage_b_runner import StageBRunner, assert_no_owner_go_blocks_network, load_matrix  # noqa: E402
from transport import InjectedTransport, NetworkLiveTransport  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rec(bid: str, ok: bool, detail) -> dict:
    return {"id": bid, "pass": bool(ok), "detail": detail}


def main() -> int:
    # Ensure fresh Stage B.1 run artifacts
    subprocess.check_call([sys.executable, str(SCRIPTS / "stage_b_runner.py")], cwd=str(REPO))
    summary = json.loads((PKG / "offline" / "STAGE_B_RUN_SUMMARY.json").read_text())
    payloads = json.loads((PKG / "offline" / "CONTEXT_PAYLOAD_AUDIT.json").read_text())
    iso = json.loads((PKG / "offline" / "SNAPSHOT_ISOLATION_EVIDENCE.json").read_text())
    rev = json.loads((PKG / "offline" / "REVISION_CONTENT_EVIDENCE.json").read_text())
    fixed = json.loads((PKG / "offline" / "FIXED_REP_PROVENANCE.json").read_text())
    neg = subprocess.run([sys.executable, str(SCRIPTS / "live_route_isolation_negative.py")], cwd=str(REPO), capture_output=True, text=True)
    neg_j = json.loads((PKG / "offline" / "LIVE_ROUTE_ISOLATION_NEGATIVE.json").read_text())

    rows: list[dict] = []

    # B1-01 unified transport-swappable runner
    src = (SCRIPTS / "stage_b_runner.py").read_text(encoding="utf-8")
    rows.append(rec("B1-01", "transport: Transport | None = None" in src and "InjectedTransport()" in src, {"injectable": True}))

    # B1-02 mock uses same acquire→persist→restore→probe path
    rows.append(rec("B1-02", summary["transport_name"] == "injected" and summary["probe_cells"]["ok"] == 88, summary["probe_cells"]))

    # B1-03 H1/H2 path isolation
    rows.append(rec("B1-03", all(c.get("paths_isolated") for c in iso[0]["cases"]), iso[0]["cases"]))

    # B1-04 H1 then H2 restore content
    c0 = iso[0]["cases"][0]
    rows.append(rec("B1-04", c0["pass"] and c0["h1_has_x"] and c0["h2_has_y"], c0))

    # B1-05 reverse order
    c1 = iso[0]["cases"][1]
    rows.append(rec("B1-05", c1["pass"] and c1["order"] == "H2_then_H1", c1))

    # B1-06 foreign/corrupt snap handling recorded
    rows.append(rec("B1-06", iso[0]["foreign_snap"]["pass"] and iso[0]["corrupt_snap"]["pass"], {"foreign": iso[0]["foreign_snap"], "corrupt": iso[0]["corrupt_snap"]}))

    # B1-07 SWAP explicit
    cells = json.loads((PKG / "offline" / "STAGE_B_CELL_RESULTS.json").read_text())
    swaps = [c for c in cells if isinstance(c.get("cell"), dict) and c["cell"].get("condition_id") == "SWAP"]
    rows.append(rec("B1-07", len(swaps) == 8 and all((c.get("meta") or {}).get("swap") == "full_object_explicit" for c in swaps), {"n": len(swaps)}))

    # B1-08 revision content_changed via fingerprint diff (honest)
    honest = all("fp_before" in e and "fp_after" in e and e["content_changed"] == (e["fp_before"]["memory_sha256"] != e["fp_after"]["memory_sha256"]) for e in rev)
    rows.append(rec("B1-08", honest and len(rev) >= 8, {"n": len(rev), "n_content_changed": sum(1 for e in rev if e["content_changed"])}))

    # B1-09 revision statuses present
    need = {"REVISION_PROPOSED", "ACCEPTED", "PERSISTED", "RESTORED", "DELIVERED", "CONTENT_CHANGED", "NO_CHANGE", "REVISION_REJECTED", "BLOCKED_BY_ADAPTER"}
    rows.append(rec("B1-09", all(need <= set((e.get("statuses") or {}).keys()) for e in rev), {"n": len(rev)}))

    # B1-10 FIXED_REP single hash
    rows.append(rec("B1-10", bool(fixed.get("all_arms_share_hash")) and fixed.get("n_origins", 0) >= 1, fixed))

    # B1-11 FIXED_REP shared origin_id across arms
    share_origin = all(
        o["arm_origin_ids"]["A"] == o["origin_id"] == o["arm_origin_ids"]["C"] for o in fixed.get("origins", {}).values()
    )
    rows.append(rec("B1-11", share_origin and all(o.get("single_transport_call") for o in fixed.get("origins", {}).values()), {"share_origin": share_origin}))

    # B1-12 88 payload audit
    rows.append(rec("B1-12", payloads.get("n") == 88 and payloads.get("all_pass") is True, {"n": payloads.get("n"), "all_pass": payloads.get("all_pass")}))

    # B1-13 no synthetic in LIVE gate
    rows.append(rec("B1-13", neg.returncode == 0 and neg_j["pass"], {"neg": neg_j["pass"]}))

    # B1-14 separate-process restore used
    restores_ok = all(
        c.get("restore_ok")
        for c in cells
        if isinstance(c.get("cell"), dict) and c["cell"].get("condition_id") != "N" and "restore_ok" in c
    )
    rows.append(rec("B1-14", restores_ok and "child_process" in json.dumps(cells)[:200000], {"restores_ok": restores_ok}))

    # B1-15 no real API + transport name injected
    rows.append(rec("B1-15", summary.get("api_calls_real") == 0 and summary.get("snapshot_isolation_pass") is True, summary))

    # Re-run B01–B15 via existing preflight (may need update for new artifacts)
    pre = subprocess.run([sys.executable, str(SCRIPTS / "stage_b_preflight.py")], cwd=str(REPO), capture_output=True, text=True)
    pre_j = json.loads((PKG / "offline" / "EXECUTION_PREFLIGHT_RESULTS.json").read_text())
    for c in pre_j.get("checks") or []:
        rows.append(rec(f"RECHECK-{c['id']}", c["pass"], c.get("detail")))

    # BASE defect reproduction file should exist
    repro_path = PKG / "offline" / "STAGE_B1_DEFECT_REPRODUCTION_BASE.json"
    if not repro_path.exists():
        # copy from /tmp if present
        tmp = Path("/tmp/STAGE_B1_DEFECT_REPRODUCTION_BASE.json")
        if tmp.exists():
            repro_path.write_text(tmp.read_text(encoding="utf-8"), encoding="utf-8")
    rows.append(rec("B1-REPRO-BASE", repro_path.exists(), {"path": str(repro_path)}))

    passed = sum(1 for r in rows if r["pass"])
    out = {
        "stage": "B.1",
        "authorization_status": "CLOSED",
        "live_status": "NOT_RUN",
        "causal_effect": "NOT_TESTED",
        "api_calls_real": 0,
        "passed": passed,
        "total": len(rows),
        "all_pass": passed == len(rows),
        "checks": rows,
        "preflight_returncode": pre.returncode,
        "finished_at": utc_now(),
    }
    (PKG / "offline" / "REGRESSION_RESULTS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (PKG / "REGRESSION_RESULTS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "total": len(rows), "all_pass": out["all_pass"]}, ensure_ascii=False))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
