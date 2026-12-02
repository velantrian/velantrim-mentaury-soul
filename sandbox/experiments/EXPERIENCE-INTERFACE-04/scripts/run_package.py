#!/usr/bin/env python3
"""Сборка EI-04: acceptance → docs refresh → RUN_META → SHA256SUMS."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from paths import offline_dir, pkg_root, repo_root

ARTIFACTS = [
    "FINAL_EXECUTION_CLOSURE.md",
    "TRANSPORT_PATH_EVIDENCE.md",
    "MODEL_INPUT_VERIFICATION.md",
    "REVISION_READBACK_EVIDENCE.md",
    "AUTHORIZATION_REGRESSION_RESULTS.md",
    "FULL_MATRIX_RESULTS.json",
    "ACCEPTANCE_RESULTS.json",
    "LIVE_PREFLIGHT.md",
    "LIMITATIONS.md",
    "RUN_META.json",
    "MANIFEST.json",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_root()), text=True).strip()


def changed_files(base: str) -> list[str]:
    out = subprocess.check_output(["git", "diff", "--name-only", base], cwd=str(repo_root()), text=True)
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"], cwd=str(repo_root()), text=True
    )
    names = []
    for x in (out + untracked).splitlines():
        x = x.strip()
        if not x or "/offline/matrix_runs/" in x or "__pycache__" in x:
            continue
        names.append(x)
    return sorted(set(names))


def main() -> int:
    pkg = pkg_root()
    offline = offline_dir()
    base = "baa1000350d9887ee10f5ac1b751f9f2cc5979bd"

    acc = subprocess.run([sys.executable, str(pkg / "scripts" / "acceptance_suite.py")], cwd=str(pkg / "scripts"))
    acceptance = json.loads((pkg / "ACCEPTANCE_RESULTS.json").read_text()) if (pkg / "ACCEPTANCE_RESULTS.json").exists() else {
        "passed": 0,
        "failed": 99,
        "total": 22,
    }
    matrix = {}
    if (pkg / "FULL_MATRIX_RESULTS.json").exists():
        matrix = json.loads((pkg / "FULL_MATRIX_RESULTS.json").read_text()).get("summary", {})

    passed = int(acceptance.get("passed") or 0)
    failed = int(acceptance.get("failed") or 0)
    total = int(acceptance.get("total") or 22)
    gate02 = acceptance.get("gate02") or {}
    regs = acceptance.get("p0_regressions") or {}
    gate_ok = int(gate02.get("failed") or 0) == 0 and int(gate02.get("passed") or 0) == int(gate02.get("total") or 0)
    reg_ok = int(regs.get("failed") or 0) == 0 and int(regs.get("passed") or 0) == int(regs.get("total") or 0)
    verdict = (
        "READY_FOR_INDEPENDENT_ACCEPTANCE"
        if failed == 0 and passed == total and gate_ok and reg_ok
        else "HOLD"
    )

    durable = {}
    for cell in matrix.get("metrics_by_cell") or []:
        durable[f"{cell['model']}-{cell['config']}"] = {
            "proposal_persisted": cell["proposal"]["persisted"],
            "proposal_restored": cell["proposal"]["restored"],
            "revision_applied": cell["revision"]["revision_applied"],
            "revision_verified": cell["revision"].get("revision_verified", 0),
        }

    run_meta = {
        "package": "EXPERIENCE-INTERFACE-04",
        "title": "FINAL CORRECTION — LIVE-PILOT-05 route closure",
        "base": base,
        "application_baseline": "a8c41f83697fb281c051012260319b921cf2bde8",
        "head_at_package_build": git_head(),
        "changed_files": changed_files(base),
        "fixture_calls": f"{matrix.get('completed_calls', 0)}/408",
        "external_api_calls": 0,
        "captured_transport_requests": matrix.get("captured_transport_requests"),
        "durable_persistence_counts": durable,
        "acceptance": {
            "passed": passed,
            "failed": failed,
            "total": total,
            "gate02": gate02,
            "p0_regressions": regs,
        },
        "live_authorization": "CLOSED",
        "previous_owner_go": "CONSUMED",
        "experiment_status": "NOT_RUN",
        "verdict": verdict,
        "engineering_readiness": f"{passed}/{total}",
        "scientific_validation": "NOT_TESTED",
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "journal": "sandbox/journal/J-027_EXPERIENCE_INTERFACE_04_FINAL_CORRECTION.md",
    }
    (pkg / "RUN_META.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n")
    (offline / "RUN_META.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n")

    lines = []
    for name in ARTIFACTS:
        p = pkg / name
        if p.exists():
            lines.append(f"{sha256_file(p)}  {name}")
    for rel in [
        "scripts/orchestrator.py",
        "scripts/transport.py",
        "scripts/auth_gates.py",
        "scripts/lp05_entry.py",
        "scripts/acceptance_suite.py",
        "scripts/prompt_build.py",
        "scripts/revision_verify.py",
        "scripts/budget.py",
        "scripts/run_lock.py",
        "scripts/corpus_verify.py",
        "scripts/evidence.py",
        "blind/BLIND_EVAL_PACK.json",
        "auth_templates/LIVE_AUTHORIZATION_CLOSED.json",
        "offline/CORPUS_CONTENT_PIN.json",
    ]:
        p = pkg / rel
        if p.exists():
            lines.append(f"{sha256_file(p)}  {rel}")
    lines.sort(key=lambda s: s.split()[-1])
    (pkg / "SHA256SUMS").write_text("\n".join(lines) + "\n")

    verify = {"ok": True, "checked": [], "missing": []}
    for name in ARTIFACTS + ["SHA256SUMS"]:
        if (pkg / name).exists():
            verify["checked"].append(name)
        else:
            verify["missing"].append(name)
            verify["ok"] = False
    (offline / "SHA256_VERIFY.json").write_text(json.dumps(verify, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "acceptance": f"{passed}/{total}", "verify_ok": verify["ok"], "acc_rc": acc.returncode}, indent=2))
    return 0 if verdict == "READY_FOR_INDEPENDENT_ACCEPTANCE" and verify["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
