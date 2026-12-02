#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Separate-process restore via EA3 restore_verified + neutral/annotated render.

Родитель НЕ делает fallback restore. Нет trusted якорей / отказ → exit≠0, модель не вызывается.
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
    ap.add_argument("--cell-json", required=True, help="полная идентичность ячейки JSON")
    ap.add_argument("--trust-json", required=True, help="внешние якоря expected_journal_head + expected_manifest_hash")
    ap.add_argument("--hint", action="store_true")
    ap.add_argument("--nonce", required=True, help="per-call nonce echoed in the result (W2: a stale/foreign result file is rejected)")
    args = ap.parse_args()

    root = Path(args.root)
    snap = Path(args.snap)
    cell = json.loads(Path(args.cell_json).read_text(encoding="utf-8"))
    trusted = json.loads(Path(args.trust_json).read_text(encoding="utf-8"))
    state = cell_state_dir(root, run_id=args.run_id + "-CHILD-RESTORE", model="F", config=args.config, seq_id=args.seq_id)

    restore_meta = ea3_bind.restore_verified(state, snap, cell, args.config, trusted)
    if not restore_meta.get("ok"):
        out = {
            "pid_note": "child_process",
            "nonce": args.nonce,
            "config": args.config,
            "restore": restore_meta,
            "memory_meta": {},
            "memory_used": False,
            "memory_chars": 0,
            "has_notes_marker": False,
            "has_soul_marker": False,
            "has_oracle_field": False,
            "soul_proof": False,
            "notes_proof": False,
            "stopped": True,
            "reason": "RESTORE_VERIFIED_FAILED",
            "codes": restore_meta.get("codes"),
            "parent_fallback_forbidden": True,
        }
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": False, "config": args.config, "codes": restore_meta.get("codes")}, ensure_ascii=False))
        return 2

    mem, meta = ea3_bind.render_memory(state, args.config, hint=bool(args.hint))
    incomplete = bool(meta.get("withheld")) and not meta.get("used")
    out = {
        "pid_note": "child_process",
        "nonce": args.nonce,
        "config": args.config,
        "restore": restore_meta,
        "memory_meta": meta,
        "memory_used": bool(meta.get("used")),
        "memory_chars": len(mem or ""),
        "memory_text": mem or "",
        "has_notes_marker": "СОХРАНЁННЫЙ ОПЫТ" in (mem or "") or "СОХРАНЁННЫЕ ЗАПИСИ" in (mem or ""),
        "has_soul_marker": "SOUL CONTEXT" in (mem or "") or "EXP-" in (mem or ""),
        "has_oracle_field": "lesson_direction_for_offline_oracle_tests_only" in (mem or ""),
        "soul_proof": bool(meta.get("belief_count")) if args.config == "C" else False,
        "notes_proof": (meta.get("n") or 0) > 0 if args.config == "A" else False,
        "incomplete_withheld_only": incomplete,
        "parent_fallback_forbidden": True,
        "profile": meta.get("profile"),
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok = out["memory_used"] and not out["has_oracle_field"] and not incomplete
    print(json.dumps({"ok": ok, "config": args.config}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
