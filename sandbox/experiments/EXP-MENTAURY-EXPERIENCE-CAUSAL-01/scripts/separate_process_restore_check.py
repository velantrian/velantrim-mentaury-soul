#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Separate-process restore via EA3 restore_verified + всегда neutral render (W01/W03).

Результат привязан к child_run_id. Старый JSON другого запуска не принимается.
Parent fallback запрещён.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(PKG / "scripts"))
sys.path.insert(0, str(REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"))

import ea3_bind  # noqa: E402
from paths import ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import cell_state_dir  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", required=True, choices=["A", "C"])
    ap.add_argument("--seq-id", required=True)
    ap.add_argument("--snap", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell-json", required=True)
    ap.add_argument("--trust-json", required=True)
    ap.add_argument("--child-run-id", required=True, help="уникальный id этого дочернего запуска (W01)")
    args = ap.parse_args()

    out_path = Path(args.out)
    # Не переиспользовать чужой файл: пишем только в указанный out для этого child_run_id
    if out_path.exists():
        out_path.unlink()

    root = Path(args.root)
    snap = Path(args.snap)
    cell = json.loads(Path(args.cell_json).read_text(encoding="utf-8"))
    trusted = json.loads(Path(args.trust_json).read_text(encoding="utf-8"))
    state = cell_state_dir(
        root, run_id=args.run_id + "-CHILD-" + args.child_run_id[:12], model="F", config=args.config, seq_id=args.seq_id
    )

    missing = ea3_bind.validate_trusted_anchors(trusted)
    if missing:
        out = {
            "pid_note": "child_process",
            "child_run_id": args.child_run_id,
            "config": args.config,
            "restore": {"ok": False, "codes": missing, "stage": "PRE_COPY"},
            "memory_used": False,
            "stopped": True,
            "reason": "TRUSTED_ANCHORS_INCOMPLETE",
            "codes": missing,
            "parent_fallback_forbidden": True,
        }
        out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": False, "codes": missing}, ensure_ascii=False))
        return 2

    restore_meta = ea3_bind.restore_verified(state, snap, cell, args.config, trusted)
    if not restore_meta.get("ok"):
        out = {
            "pid_note": "child_process",
            "child_run_id": args.child_run_id,
            "config": args.config,
            "restore": restore_meta,
            "memory_meta": {},
            "memory_used": False,
            "memory_chars": 0,
            "stopped": True,
            "reason": "RESTORE_VERIFIED_FAILED",
            "codes": restore_meta.get("codes"),
            "parent_fallback_forbidden": True,
        }
        out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": False, "config": args.config, "codes": restore_meta.get("codes")}, ensure_ascii=False))
        return 2

    mem, meta = ea3_bind.render_memory(state, args.config)  # always neutral
    incomplete = bool(meta.get("withheld")) and not meta.get("used")
    out = {
        "pid_note": "child_process",
        "child_run_id": args.child_run_id,
        "config": args.config,
        "restore": restore_meta,
        "memory_meta": meta,
        "memory_used": bool(meta.get("used")),
        "memory_chars": len(mem or ""),
        "memory_text": mem or "",
        "has_notes_marker": "СОХРАНЁННЫЕ ЗАПИСИ" in (mem or "") or "СОХРАНЁННЫЙ ОПЫТ" in (mem or ""),
        "has_soul_marker": "EXP-" in (mem or ""),
        "has_oracle_field": "lesson_direction_for_offline_oracle_tests_only" in (mem or ""),
        "soul_proof": bool(meta.get("belief_count")) if args.config == "C" else False,
        "notes_proof": (meta.get("n") or 0) > 0 if args.config == "A" else False,
        "incomplete_withheld_only": incomplete,
        "parent_fallback_forbidden": True,
        "profile": "neutral",
    }
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok = out["memory_used"] and not out["has_oracle_field"] and not incomplete
    print(json.dumps({"ok": ok, "config": args.config, "child_run_id": args.child_run_id}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
