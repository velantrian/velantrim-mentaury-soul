"""Child-process helper (real process boundary / real process termination). Offline.

  child.py crash <route> <state> <point> [config]   persist the D01 proposal, terminate the process (exit 137) at <point>
  child.py deliver <route> <state> <snap> <config> <run_id> <seq> [trusted_head|-] [trusted_manifest|-]   restore (route semantics) + deliver; print JSON
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import routes as R  # noqa: E402

mode, route_name = sys.argv[1], sys.argv[2]
route = R.ROUTES[route_name]()

if mode == "crash":
    state, point = Path(sys.argv[3]), sys.argv[4]
    config = sys.argv[5] if len(sys.argv) > 5 else "C"
    cell = R.Cell(state, state.parent / "snap", {"run_id": "RUN-A", "model": "F", "config": config, "seq_id": R.SEQ},
                  config, R.SEQ)
    if route_name == "head":
        def _boom(p: str) -> None:
            if p == point:
                print(f"CRASH_POINT {p}", flush=True)
                os._exit(137)
        R.core._fault = _boom
    else:  # base: crash at the first lab-ledger write (between Soul write and ledger write)
        orig = R.legacy.EvidenceContentLedger.record

        def _rec(self, *a, **k):  # noqa: ANN001
            print("CRASH_POINT ledger.record", flush=True)
            os._exit(137)
        R.legacy.EvidenceContentLedger.record = _rec
    route.persist_proposal(cell, R.proposal())
    print("NO_CRASH")
elif mode == "deliver":
    state, snap, config, run_id, seq = Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5], sys.argv[6], sys.argv[7]
    th = sys.argv[8] if len(sys.argv) > 8 and sys.argv[8] != "-" else None
    tm = sys.argv[9] if len(sys.argv) > 9 and sys.argv[9] != "-" else None
    cell = R.Cell(state, snap, {"run_id": run_id, "model": "F", "config": config, "seq_id": seq}, config, seq, th, tm)
    d = route.deliver(cell, restore=True, target=state)
    print(json.dumps({"status": d["status"], "user": d["user"], "restore": d["restore"]}, ensure_ascii=False))
