#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage B OFFICIAL preflight (offline; mock/provider-stand transports; no API key; no network).

REM-04 contract:
  * explicit CLEAN application checkout (`--app` or MENTAURY_APP_CHECKOUT) — no hard-coded path;
  * the pinned application baseline and a clean tree are verified;
  * evidence is produced FRESH by running the CURRENT runner into a scratch directory (nothing is read from earlier committed evidence);
  * the CURRENT SWAP contract is checked (full object from the acquired source, hash of the actual object, opposite history delivered);
  * SHA256SUMS of the package is verified;
  * exit code 0 ONLY if every mandatory check passes. A diagnostic bypass is never reported as success.

Usage: python3 stage_b_preflight.py --app <clean app checkout> [--out FILE] [--workdir DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
SCRIPTS = Path(__file__).resolve().parent
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"
sys.path.insert(0, str(EI04))
sys.path.insert(0, str(SCRIPTS))

HINT_LINE = "Явная контрольная подсказка: используй доступный сохранённый опыт, если он релевантен."
APP_PIN = "a8c41f83697fb281c051012260319b921cf2bde8"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rec(bid: str, ok: bool, detail) -> dict:
    return {"id": bid, "pass": bool(ok), "detail": detail}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", default=os.environ.get("MENTAURY_APP_CHECKOUT"))
    ap.add_argument("--out", default=str(PKG / "offline" / "sw_remediation" / "PREFLIGHT_EVIDENCE.json"))
    ap.add_argument("--workdir", default=None)
    args = ap.parse_args()
    rows: list[dict] = []

    # ---- B00 APP checkout explicit, pinned, clean; no API key needed
    app = Path(args.app).resolve() if args.app else None
    if not app or not app.is_dir():
        rows.append(rec("B00_APP", False, {"error": "explicit clean APP checkout required (--app / MENTAURY_APP_CHECKOUT)"}))
        return finish(rows, args.out)
    try:
        head = subprocess.check_output(["git", "-C", str(app), "rev-parse", "HEAD"], text=True, stderr=subprocess.STDOUT).strip()
        dirty = subprocess.check_output(["git", "-C", str(app), "status", "--porcelain"], text=True).strip()
    except subprocess.CalledProcessError as exc:
        rows.append(rec("B00_APP", False, {"error": exc.output[-200:]}))
        return finish(rows, args.out)
    rows.append(rec("B00_APP", head == APP_PIN and not dirty, {"expected": APP_PIN, "actual": head, "clean": not dirty}))
    env = {k: v for k, v in os.environ.items() if k not in ("DEEPSEEK_API_KEY", "OBSLAB_DEEPSEEK_API_KEY")}
    env["MENTAURY_APP_CHECKOUT"] = str(app)
    os.environ.clear()
    os.environ.update(env)
    rows.append(rec("B00_NO_API_KEY", "DEEPSEEK_API_KEY" not in os.environ and "OBSLAB_DEEPSEEK_API_KEY" not in os.environ, "preflight runs without any provider key"))

    # ---- B00 SHA256SUMS integrity of the package
    bad, n = [], 0
    for line in (PKG / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, name = line.split(None, 1)
        name = name.strip()
        n += 1
        f = PKG / name
        if not f.is_file() or sha_file(f) != h:
            bad.append(name)
    rows.append(rec("B00_SHA256SUMS", not bad and n > 0, {"checked": n, "mismatch_or_missing": bad[:10]}))

    from paths import EXPECTED_APP_BASELINE  # noqa: E402
    import stage_b_runner as SB  # noqa: E402
    import live_activation as LA  # noqa: E402
    from experience_provenance import gate_live_experience_source, REJECT_IN_MAIN_LIVE  # noqa: E402

    rows.append(rec("B00_APP_PIN_CONSTANT", EXPECTED_APP_BASELINE == APP_PIN, EXPECTED_APP_BASELINE))
    matrix = SB.load_matrix()
    rows.append(rec("B01", len(matrix["probe_cells"]) == 88 == matrix.get("n_probe_cells"), {"n_probe_cells": len(matrix["probe_cells"])}))

    # ---- FRESH evidence from the CURRENT runner
    work = Path(args.workdir) if args.workdir else Path(tempfile.mkdtemp(prefix="causal-preflight-"))
    work.mkdir(parents=True, exist_ok=True)
    fresh = work / "fresh"
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "stage_b_runner.py"), "--out-dir", str(fresh)], cwd=str(REPO), capture_output=True, text=True, env=env)
    rows.append(rec("B_FRESH_RUN", p.returncode == 0 and (fresh / "STAGE_B_RUN_SUMMARY.json").exists(), {"returncode": p.returncode, "tail": (p.stdout + p.stderr)[-200:]}))
    if not (fresh / "STAGE_B_RUN_SUMMARY.json").exists():
        return finish(rows, args.out)
    load = lambda n: json.loads((fresh / n).read_text(encoding="utf-8"))  # noqa: E731
    summary, payloads, cells = load("STAGE_B_RUN_SUMMARY.json"), load("FULL_PAYLOAD_AUDIT.json"), load("STAGE_B_CELL_RESULTS.json")
    allreq, prov, revs = load("ALL_REQUESTS_AUDIT.json"), load("ACQUISITION_PROVENANCE.json"), load("REVISION_CONTENT_EVIDENCE.json")

    acq = [r for r in prov["records"] if r.get("admission") == "transport"]
    rows.append(rec("B02", len(acq) > 0 and summary["api_calls_real"] == 0 and all(r.get("persisted_equals_response") for r in acq), {"n_transport_acquisitions": len(acq), "api_calls_real": summary["api_calls_real"]}))

    # B03 — offline fixtures / synthetic lessons are rejected from the LIVE route (executable negatives)
    rej = {pv: gate_live_experience_source(provenance=pv, condition_id="C", transport_network=True).accepted for pv in REJECT_IN_MAIN_LIVE}
    rows.append(rec("B03", rej and not any(rej.values()), rej))

    # B04 — oracle metadata unavailable outside ORACLE; no leak in ANY of the requests
    o_out = gate_live_experience_source(provenance="oracle_control", condition_id="A")
    o_ok = gate_live_experience_source(provenance="oracle_control", condition_id="ORACLE")
    rows.append(rec("B04", (not o_out.accepted) and o_ok.accepted and all(not r["leak_hits"] for r in allreq["requests"]), {"requests_audited": allreq["n"], "oracle_outside": o_out.code}))

    # B05/B06 — A and C persisted, restored through the child process
    probe_cells = [c for c in cells if isinstance(c.get("cell"), dict) and "audit_pass" in c and "selective" not in c and "acquire_persisted" not in c]
    a_ok = any((c.get("meta") or {}).get("carrier") == "A" and c.get("persist_ok") for c in probe_cells)
    c_ok = any((c.get("meta") or {}).get("carrier") == "C" and c.get("persist_ok") for c in probe_cells)
    rows.append(rec("B05", a_ok and c_ok, {"A": a_ok, "C": c_ok}))
    non_n = [c for c in probe_cells if c["cell"]["condition_id"] != "N"]
    rows.append(rec("B06", len(non_n) == 80 and all(c.get("restore_ok") for c in non_n), {"checked": len(non_n)}))

    # B07 — payload isolation contract on all 88 probes and all requests
    rows.append(rec("B07", payloads.get("all_pass") and payloads.get("n") == 88 and allreq["all_pass"], {"probes": payloads.get("n"), "all_requests": allreq["n"]}))

    # B08 — one system message; HINT parity byte-for-byte after removing exactly the hint line (16 pairs)
    systems = {json.dumps(p["messages"][0]) for p in payloads["payloads"]}
    idx = {(p["cell"]["family_id"], p["cell"]["history_polarity"], p["cell"]["condition_id"]): p["messages"][1]["content"] for p in payloads["payloads"]}
    pairs = [(k, idx[k], idx[(k[0], k[1], k[2][0])]) for k in idx if k[2] in ("A_HINT", "C_HINT")]
    parity = sum(1 for _, h, b in pairs if h == b + "\n\n" + HINT_LINE)
    rows.append(rec("B08", len(systems) == 1 and parity == len(pairs) == 16, {"distinct_system": len(systems), "hint_parity": f"{parity}/{len(pairs)}"}))

    # B09 — CURRENT SWAP contract
    swaps = [c for c in cells if isinstance(c.get("cell"), dict) and c["cell"].get("condition_id") == "SWAP"]
    src_hash = {(r["family"], r["polarity"]): r["proposal_hash"] for r in prov["records"] if r.get("slot") == "SWAP-SRC"}
    ok9 = len(swaps) == 8
    for c in swaps:
        m, cell = c["meta"], c["cell"]
        opp = "H2" if cell["history_polarity"] == "H1" else "H1"
        ok9 &= (m.get("swap") == "full_object_explicit_from_acquired_provenance" and m.get("swapped_hash") == src_hash.get((cell["family_id"], opp))
                and c["history_triad"]["assigned_history"] == cell["history_polarity"] and c["history_triad"]["delivered_history"] == opp
                and c["history_triad"]["delivery_verified"] is True)
    rows.append(rec("B09", ok9, {"n_swap": len(swaps)}))

    # B10 — revision chain: persisted, restored, v2 delivered, Q2 sent only after verified delivery
    rows.append(rec("B10", len(revs) == len(matrix["revision_cells"]) == 8 and all(e["statuses"]["CONTENT_CHANGED"] and e["q2_sent"] and not e["state_codes_v2"] and not e["text_codes_v2"] for e in revs), {"n_revision": len(revs)}))
    rows.append(rec("B11", summary["probe_cells"]["ok"] == 88 and summary["revision_cells"]["ok"] == 8 and summary["selective_cells"]["ok"] == 2 and not summary["run_stopped"], {k: summary[k] for k in ("probe_cells", "revision_cells", "selective_cells")}))

    # B12 — authorization boundary (local transport spy; Owner GO bound to the pinned run; a bare flag is not authorization)
    go = LA.selftest()
    rows.append(rec("B12", go["all_pass"], {"refusal_cases": len(go["refusal_cases"]), "spy_calls_total": go["total_spy_calls"], "bare_flag": go["bare_flag"]}))
    b12b = SB.assert_no_owner_go_blocks_network()
    rows.append(rec("B12b", b12b["pass"], b12b))

    # B13/B14 — bounded execution (runner guard)
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]

    class _R:
        error, network, finish_reason = None, False, "stop"
        usage = {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
    g = SB.SpendGuard({"max_calls": 1})
    first = True
    try:
        g.before(msgs, 512)
    except Exception:  # noqa: BLE001
        first = False
    g.after("deepseek-flash", _R(), phase="probe") if first else None
    second_blocked = False
    try:
        g.before(msgs, 512)
    except Exception:  # noqa: BLE001
        second_blocked = True
    rows.append(rec("B13", first and second_blocked, {"max_calls=1_first_allowed": first, "second_blocked": second_blocked}))

    class _L(_R):
        finish_reason = "length"
    try:
        SB.SpendGuard().after("deepseek-flash", _L(), phase="probe")
        b14 = False
    except SB.CellStopped:
        b14 = True
    rows.append(rec("B14", b14, "finish_reason=length stops dependent operations"))

    # B15 — blind placeholders, zero real API calls, outcome states distinct
    blind = PKG / "blind" / "BLIND_PACK_PLACEHOLDER.json"
    rows.append(rec("B15", blind.exists() and (PKG / "blind" / "MAPPING_OUTSIDE_GITHUB.md").exists() and summary["api_calls_real"] == 0, {"api_calls_real": summary["api_calls_real"]}))
    oc = summary.get("experience_outcomes") or {}
    rows.append(rec("B16_OUTCOMES", oc.get("NO_EXPERIENCE") == 8 and oc.get("LAB_IRRELEVANT_EXPERIENCE") == 8 and oc.get("EXPERIENCE_DELIVERED", 0) >= 72, oc))
    return finish(rows, args.out)


def finish(rows: list[dict], out_path: str) -> int:
    passed = sum(1 for r in rows if r["pass"])
    out = {"experiment": "EXP-MENTAURY-EXPERIENCE-CAUSAL-01", "stage": "B", "mode": "OFFLINE_OFFICIAL_PREFLIGHT", "authorization_status": "CLOSED",
           "live_status": "NOT_RUN", "causal_effect": "NOT_TESTED", "api_calls_real": 0, "passed": passed, "total": len(rows), "all_pass": passed == len(rows),
           "checks": rows, "finished_at": utc_now()}
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "total": len(rows), "all_pass": out["all_pass"], "failed": [r["id"] for r in rows if not r["pass"]]}, ensure_ascii=False))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
