#!/usr/bin/env python3
"""Run EXPERIENCE-INTERFACE-01 offline package: reparse + conformance + checksums."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = PKG / "scripts"
LP04 = Path("/agent/repos/velantrim-mentaury-soul/sandbox/experiments/LIVE-PILOT-04/scripts")


def main() -> int:
    env_python = sys.executable
    # ensure imports
    cmd_prefix = [env_python]
    # PYTHONPATH
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(LP04) + os.pathsep + str(SCRIPTS) + os.pathsep + env.get("PYTHONPATH", "")

    print("== offline_reparse ==")
    r1 = subprocess.run(cmd_prefix + [str(SCRIPTS / "offline_reparse.py")], cwd=str(PKG), env=env)
    print("== conformance_tests ==")
    r2 = subprocess.run(cmd_prefix + [str(SCRIPTS / "conformance_tests.py")], cwd=str(PKG), env=env)

    # SHA256SUMS for package deliverables (exclude large generated maybe include results)
    lines = []
    for path in sorted(PKG.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "SHA256SUMS":
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        rel = path.relative_to(PKG).as_posix()
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{h}  {rel}")
    (PKG / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

    meta = {
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reparse_exit": r1.returncode,
        "conformance_exit": r2.returncode,
        "sha256_files": len(lines),
    }
    (PKG / "results" / "RUN_META.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0 if r1.returncode == 0 and r2.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
