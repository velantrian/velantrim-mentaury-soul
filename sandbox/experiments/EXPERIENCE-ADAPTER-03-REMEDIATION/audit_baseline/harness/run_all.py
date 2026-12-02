"""Run ETR-01 series. Usage: run_all.py <out_dir> [series ...]   (series: b f r ctx d; default all)

Must be started via run.sh (bash run.sh) (sets env, uses python3.13 -B, no bytecode, no network, no LLM).
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import traceback
from pathlib import Path

out = Path(sys.argv[1]).resolve()
os.environ["ETR_OUT"] = str(out)
out.mkdir(parents=True, exist_ok=True)
wanted = sys.argv[2:] or ["b", "f", "r", "ctx", "d"]
summary = []
for s in wanted:
    mod = importlib.import_module(f"series_{s}")
    try:
        res = mod.run()
    except Exception:  # noqa: BLE001
        tb = traceback.format_exc()
        print(tb)
        res = [{"test_id": f"SERIES_{s}_CRASH", "verdict": "BLOCKED", "interpretation": tb}]
    for r in res:
        summary.append({"test_id": r["test_id"], "verdict": r["verdict"], "path": r.get("path")})
        print(f"{r['verdict']:38s} {r['test_id']}")
(out / f"SUMMARY_{'_'.join(wanted)}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
