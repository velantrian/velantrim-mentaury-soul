#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W02: реальный crash между уводом старого снимка и установкой нового.

CRASH_POINT=after_old_moved → SIGKILL после rename(snap→snap.bak), до установки нового.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(PKG / "scripts"))
sys.path.insert(0, str(REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"))
import ea3_bind  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--snap", required=True)
    ap.add_argument("--cell-json", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--crash-point", default="after_old_moved", choices=["after_old_moved", "none"])
    ap.add_argument("--status-out", required=True)
    args = ap.parse_args()

    state = Path(args.state)
    snap = Path(args.snap)
    cell = json.loads(Path(args.cell_json).read_text(encoding="utf-8"))
    status: dict = {"phase": "start", "crashed": False, "installed": False}

    stage = snap.with_name(snap.name + ".new-stage")
    bak = snap.with_name(snap.name + ".bak")
    if stage.exists():
        shutil.rmtree(stage)
    if bak.exists():
        shutil.rmtree(bak)

    # Подготовить новый снимок во временный каталог (через EA3 write в stage path)
    # Сначала пишем в stage как будто это snap
    ck = ea3_bind.write_checkpoint(state, stage, cell, args.config)
    status["new_checkpoint_ok"] = ck["ok"]
    status["new_trusted"] = ck.get("trusted")
    if not ck["ok"]:
        Path(args.status_out).write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 1

    # Уводим старый снимок
    if snap.exists():
        snap.rename(bak)
        status["phase"] = "old_moved"
        Path(args.status_out).write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.crash_point == "after_old_moved":
            status["crashed"] = True
            Path(args.status_out).write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.kill(os.getpid(), signal.SIGKILL)

    # Установка нового
    stage.rename(snap)
    status["phase"] = "installed"
    status["installed"] = True
    Path(args.status_out).write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
