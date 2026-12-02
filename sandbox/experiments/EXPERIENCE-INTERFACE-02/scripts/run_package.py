#!/usr/bin/env python3
"""Run EI-02 acceptance; write RUN_META.json BEFORE SHA256SUMS (F03)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from paths import offline_dir, pkg_root, repo_root


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_checksums(pkg: Path) -> list[str]:
    lines: list[str] = []
    for path in sorted(pkg.rglob("*")):
        if not path.is_file():
            continue
        if path.name in {"SHA256SUMS", "SHA256_VERIFY.json"}:
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if "fixture_runs" in path.parts:
            continue
        rel = path.relative_to(pkg).as_posix()
        lines.append(f"{sha256_file(path)}  {rel}")
    (pkg / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def verify_checksums(pkg: Path) -> dict:
    sums = pkg / "SHA256SUMS"
    if not sums.exists():
        return {"ok": False, "error": "SHA256SUMS missing"}
    mismatches = []
    missing = []
    checked = 0
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        path = pkg / rel
        if not path.exists():
            missing.append(rel)
            continue
        checked += 1
        if sha256_file(path) != digest:
            mismatches.append(rel)
    return {
        "ok": not mismatches and not missing,
        "checked": checked,
        "mismatches": mismatches,
        "missing": missing,
    }


def main() -> int:
    pkg = pkg_root()
    offline_dir().mkdir(parents=True, exist_ok=True)
    scripts = pkg / "scripts"
    env = os.environ.copy()
    env["MENTAURY_SOUL_REPO"] = str(repo_root())
    env["PYTHONPATH"] = str(scripts) + os.pathsep + env.get("PYTHONPATH", "")
    # Optional Soul paths only via pre-set env (OBSLAB_ROOT, MENTAURY_APP_CHECKOUT).

    print("== acceptance_suite ==")
    r = subprocess.run([sys.executable, str(scripts / "acceptance_suite.py")], cwd=str(pkg), env=env)

    # F03: RUN_META first, then SHA256SUMS (checksums include RUN_META; RUN_META not mutated after).
    meta = {
        "package": "EXPERIENCE-INTERFACE-02",
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base_commit": "6a06c299a9010f3e156fbd31858929dd33ec5eee",
        "repo_root": str(repo_root()),
        "acceptance_exit": r.returncode,
        "external_api_calls": 0,
        "experiment_status": "NOT_RUN",
        "live_authorization": "CLOSED",
        "owner_go": False,
        "artifact_order": ["RUN_META.json", "SHA256SUMS", "SHA256_VERIFY.json"],
        "note": "RUN_META written before SHA256SUMS; verify written after checksums",
    }
    run_meta_pkg = pkg / "RUN_META.json"
    run_meta_offline = offline_dir() / "RUN_META.json"
    run_meta_pkg.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run_meta_offline.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = write_checksums(pkg)
    verify = verify_checksums(pkg)
    verify_doc = {
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256_files": len(lines),
        "sha256_verify": verify,
        "zero_mismatches_required": True,
        "excluded_from_sums": ["SHA256SUMS", "SHA256_VERIFY.json"],
    }
    (pkg / "SHA256_VERIFY.json").write_text(json.dumps(verify_doc, indent=2) + "\n", encoding="utf-8")
    (offline_dir() / "SHA256_VERIFY.json").write_text(json.dumps(verify_doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"acceptance_exit": r.returncode, "sha256_files": len(lines), "sha256_verify": verify}, indent=2))
    if not verify["ok"]:
        return 2
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
