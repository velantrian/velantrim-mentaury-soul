#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Separate-process restore verification for CAUSAL-01 Stage A.1 final reconciliation.

Parent writes a snapshot, then spawns THIS script as a new Python process to restore
and render memory_block — not an in-process simulation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"))
sys.path.insert(0, str(REPO / "sandbox/experiments/EXPERIENCE-ADAPTER-02/scripts"))
from paths import ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import cell_state_dir, memory_block, restore_cell  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", required=True, choices=["A", "C"])
    ap.add_argument("--seq-id", required=True)
    ap.add_argument("--snap", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    root = Path(args.root)
    snap = Path(args.snap)
    state = cell_state_dir(root, run_id=args.run_id + "-CHILD-RESTORE", model="F", config=args.config, seq_id=args.seq_id)
    restore_meta = restore_cell(state, snap)
    mem, meta = memory_block(args.config, state)
    out = {
        "pid_note": "child_process",
        "config": args.config,
        "restore": restore_meta,
        "memory_meta": meta,
        "memory_used": bool(meta.get("used")),
        "memory_chars": len(mem or ""),
        "has_notes_marker": "СОХРАНЁННЫЙ ОПЫТ" in (mem or ""),
        "has_soul_marker": "SOUL CONTEXT" in (mem or ""),
        "has_oracle_field": "lesson_direction_for_offline_oracle_tests_only" in (mem or ""),
        "soul_proof": bool(meta.get("belief_count")) if args.config == "C" else False,
        "notes_proof": (meta.get("n") or 0) > 0 if args.config == "A" else False,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": out["memory_used"] and not out["has_oracle_field"], "config": args.config}, ensure_ascii=False))
    return 0 if out["memory_used"] and not out["has_oracle_field"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
