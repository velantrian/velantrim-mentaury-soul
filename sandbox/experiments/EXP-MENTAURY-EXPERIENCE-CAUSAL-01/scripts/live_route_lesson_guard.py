#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confirm CAUSAL-01 offline model_formed_proposal lessons cannot enter EI-04 LIVE route."""
from __future__ import annotations

import json
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04"


def main() -> int:
    hits = []
    # 1) No import of causal01 offline helpers from EI-04
    for p in EI04.rglob("*.py"):
        text = p.read_text(encoding="utf-8", errors="replace")
        if "model_formed_proposal" in text or "causal01_payload" in text or "EXP-MENTAURY-EXPERIENCE-CAUSAL-01" in text:
            hits.append({"file": str(p.relative_to(REPO)), "kind": "ei04_references_causal01_offline"})
        if "lesson_direction_for_offline_oracle_tests_only" in text:
            hits.append({"file": str(p.relative_to(REPO)), "kind": "oracle_field_in_ei04"})

    # 2) Offline helper is only under CAUSAL-01 package
    src = (PKG / "scripts" / "causal01_payload.py").read_text(encoding="utf-8")
    assert "def model_formed_proposal" in src

    # 3) LIVE entrypoints do not load CAUSAL histories as corpus
    for name in ("orchestrator.py", "lp05_entry.py", "lp05_limited_smoke.py"):
        text = (EI04 / "scripts" / name).read_text(encoding="utf-8")
        if "CF01" in text or "MIRRORED_HISTORIES" in text:
            hits.append({"file": f"EXPERIENCE-INTERFACE-04/scripts/{name}", "kind": "loads_causal_histories"})

    out = {
        "guard": "LIVE_ROUTE_OFFLINE_LESSON_ISOLATION",
        "ei04_hits": hits,
        "pass": len(hits) == 0,
        "note": "model_formed_proposal is Stage A/A.1 offline scaffold only; LIVE must form lessons via model responses + admission.",
    }
    path = PKG / "offline" / "LIVE_ROUTE_LESSON_GUARD.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pass": out["pass"], "hits": len(hits)}, ensure_ascii=False))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
