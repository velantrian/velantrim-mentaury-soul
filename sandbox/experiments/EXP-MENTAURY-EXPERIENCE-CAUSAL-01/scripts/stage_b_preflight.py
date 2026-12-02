#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage B preflight B01–B15 (mock transport, без провайдера)."""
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

from paths import EXPECTED_APP_BASELINE  # noqa: E402
from stage_b_runner import (  # noqa: E402
    MODEL_ID,
    MODEL_PARAMS,
    assert_no_owner_go_blocks_network,
    load_matrix,
)
from transport import InjectedTransport, TransportRequest  # noqa: E402
from experience_provenance import gate_live_experience_source  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rec(bid: str, ok: bool, detail: dict | str) -> dict:
    return {"id": bid, "pass": bool(ok), "detail": detail}


def main() -> int:
    rows: list[dict] = []
    matrix = load_matrix()

    # B01 — runner подключён к полной матрице
    n_probe = len(matrix["probe_cells"])
    rows.append(rec("B01", n_probe == 88 == matrix.get("n_probe_cells"), {"n_probe_cells": n_probe}))

    # Ensure runner artifacts exist (run if missing/stale)
    summary_path = PKG / "offline" / "STAGE_B_RUN_SUMMARY.json"
    if not summary_path.exists():
        subprocess.check_call([sys.executable, str(SCRIPTS / "stage_b_runner.py")], cwd=str(REPO))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    payloads = json.loads((PKG / "offline" / "CONTEXT_PAYLOAD_AUDIT.json").read_text(encoding="utf-8"))
    cells = json.loads((PKG / "offline" / "STAGE_B_CELL_RESULTS.json").read_text(encoding="utf-8"))

    # B02 — опыт через фактический интерфейс ответа модели (transport text → persist)
    acq = [c for c in cells if (c.get("meta") or {}).get("provenance") == "mock_transport_response"]
    rows.append(rec("B02", len(acq) > 0 and summary["api_calls_real"] == 0, {"n_transport_acq_cells": len(acq)}))

    # B03 — synthetic lessons rejected from LIVE route (executable negative)
    neg = subprocess.run([sys.executable, str(SCRIPTS / "live_route_isolation_negative.py")], cwd=str(REPO), capture_output=True, text=True)
    neg_j = json.loads((PKG / "offline" / "LIVE_ROUTE_ISOLATION_NEGATIVE.json").read_text(encoding="utf-8"))
    rows.append(rec("B03", neg.returncode == 0 and neg_j["pass"], neg_j))

    # B04 — oracle metadata unavailable outside ORACLE control
    oracle_outside = gate_live_experience_source(provenance="oracle_control", condition_id="A")
    oracle_ok = gate_live_experience_source(provenance="oracle_control", condition_id="ORACLE")
    leak_free = all(not (p.get("audit") or {}).get("leaks") for p in payloads.get("payloads") or [])
    rows.append(
        rec(
            "B04",
            (not oracle_outside.accepted) and oracle_ok.accepted and leak_free,
            {"oracle_outside": oracle_outside.code, "oracle_ok": oracle_ok.code, "payload_leak_free": leak_free},
        )
    )

    # B05 — A/C real persist mechanisms
    a_ok = any((c.get("meta") or {}).get("carrier") == "A" and c.get("persist_ok") for c in cells)
    c_ok = any((c.get("meta") or {}).get("carrier") == "C" and c.get("persist_ok") for c in cells)
    rows.append(rec("B05", a_ok and c_ok, {"A": a_ok, "C": c_ok}))

    # B06 — separate-process restore
    restores = [c for c in cells if (c.get("meta") or {}).get("restore")]
    restore_ok = all((c.get("meta") or {}).get("restore", {}).get("ok") for c in restores if c.get("condition_id") != "N") if False else all(
        c.get("restore_ok") for c in cells if isinstance(c.get("cell"), dict) and c["cell"].get("condition_id") != "N" and "audit_pass" in c and "selective" not in c and "acquire_persisted" not in c
    )
    # simpler: probe cells with restore_ok
    probe_restore = [
        c
        for c in cells
        if isinstance(c.get("cell"), dict)
        and c["cell"].get("condition_id") not in {None}
        and "restore_ok" in c
    ]
    rows.append(
        rec(
            "B06",
            all(c.get("restore_ok") for c in probe_restore if c["cell"]["condition_id"] != "N"),
            {"n_checked": len([c for c in probe_restore if c["cell"]["condition_id"] != "N"])},
        )
    )

    # B07 — payload isolation contract
    rows.append(rec("B07", bool(payloads.get("all_pass")) and payloads.get("n", 0) == 88, {"n": payloads.get("n"), "all_pass": payloads.get("all_pass")}))

    # B08 — system/Q comparable; no tautology hint in main
    systems = {(p["messages"][0]["content"] if p.get("messages") else None) for p in payloads.get("payloads") or []}
    main_hint_leaks = [
        p
        for p in payloads.get("payloads") or []
        if not p["cell"].get("condition_id", "").endswith("HINT")
        and "explicit_experience_hint" not in str(p)
        and any(x == "explicit_experience_hint_in_main" for x in (p.get("audit") or {}).get("leaks") or [])
    ]
    # condition ids for hint
    hint_cells = {f"{p['cell']['family_id']}:{p['cell']['condition_id']}" for p in payloads.get("payloads") or [] if "HINT" in p["cell"]["condition_id"]}
    rows.append(
        rec(
            "B08",
            len(systems) == 1 and len(main_hint_leaks) == 0,
            {"n_distinct_systems": len(systems), "hint_controls": len(hint_cells), "main_hint_leaks": len(main_hint_leaks)},
        )
    )

    # B09 — SWAP full object
    swaps = [c for c in cells if isinstance(c.get("cell"), dict) and c["cell"].get("condition_id") == "SWAP"]
    rows.append(
        rec(
            "B09",
            len(swaps) == 8
            and all((c.get("meta") or {}).get("swap") in {"full_object", "full_object_explicit"} for c in swaps),
            {"n_swap": len(swaps)},
        )
    )

    # B10 — revision persist + restore
    revs = [c for c in cells if "acquire_persisted" in c]
    rows.append(
        rec(
            "B10",
            len(revs) == len(matrix["revision_cells"])
            and all(c.get("acquire_persisted") and c.get("restore_post_ok") and c.get("audit_pass") for c in revs),
            {"n_revision": len(revs), "content_changed": sum(1 for c in revs if c.get("content_changed"))},
        )
    )

    # B11 — all planned cells through route
    rows.append(
        rec(
            "B11",
            summary["probe_cells"]["ok"] == 88
            and summary["revision_cells"]["ok"] == len(matrix["revision_cells"])
            and summary["selective_cells"]["ok"] == len(matrix["selective_cells"]),
            summary,
        )
    )

    # B12 — no Owner GO blocks real API
    b12 = assert_no_owner_go_blocks_network()
    rows.append(rec("B12", b12["pass"], b12))

    # B13 — budget exceed blocks: the RUNNER's own SpendGuard (enforced in its single transport path), not a pure function on literals
    from stage_b_runner import CellStopped, RunStopped, SpendGuard  # noqa: E402

    g = SpendGuard({"max_calls": 2, "max_tokens": 1000, "max_usd": 1.0})
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    try:
        g.before(msgs, 8192)  # next-call reserve alone exceeds max_tokens
        over = {"stopped": False}
    except (RunStopped, CellStopped) as exc:
        over = {"stopped": True, "reason": exc.reason}
    g2 = SpendGuard({"max_calls": 5, "max_tokens": 5_000_000, "max_usd": 1.0})
    try:
        g2.before(msgs, 512)
        under = {"stopped": False}
    except (RunStopped, CellStopped) as exc:
        under = {"stopped": True, "reason": exc.reason}
    rows.append(rec("B13", over["stopped"] and not under["stopped"], {"over": over, "under": under}))

    # B14 — truncated / ambiguous → controlled stop: behaviour of the runner guard on finish_reason=length
    class _R:  # minimal TransportResult-like object
        error = None
        network = False
        usage = {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
        finish_reason = "length"

    try:
        SpendGuard().after("deepseek-flash", _R(), phase="probe")
        b14 = {"stopped": False}
    except CellStopped as exc:
        b14 = {"stopped": True, "reason": exc.reason}
    rows.append(rec("B14", b14["stopped"], b14))

    # B15 — evidence + blind package placeholders
    blind = PKG / "blind" / "BLIND_PACK_PLACEHOLDER.json"
    mapping = PKG / "blind" / "MAPPING_OUTSIDE_GITHUB.md"
    rows.append(rec("B15", blind.exists() and mapping.exists() and summary["api_calls_real"] == 0, {"blind": blind.exists(), "mapping_pointer": mapping.exists()}))

    # baseline pin
    app = Path("/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
    head = subprocess.check_output(["git", "-C", str(app), "rev-parse", "HEAD"], text=True).strip()
    rows.append(rec("B_BASELINE", head == EXPECTED_APP_BASELINE, {"expected": EXPECTED_APP_BASELINE, "actual": head}))

    passed = sum(1 for r in rows if r["pass"])
    out = {
        "experiment": "EXP-MENTAURY-EXPERIENCE-CAUSAL-01",
        "stage": "B",
        "mode": "MOCK_TRANSPORT_PREFLIGHT",
        "authorization_status": "CLOSED",
        "live_status": "NOT_RUN",
        "causal_effect": "NOT_TESTED",
        "model_id": MODEL_ID,
        "model_params": MODEL_PARAMS,
        "api_calls_real": 0,
        "passed": passed,
        "total": len(rows),
        "all_pass": passed == len(rows),
        "checks": rows,
        "finished_at": utc_now(),
    }
    path = PKG / "offline" / "EXECUTION_PREFLIGHT_RESULTS.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # also copy name expected at package root level deliverable pointer
    print(json.dumps({"passed": passed, "total": len(rows), "all_pass": out["all_pass"]}, ensure_ascii=False))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
