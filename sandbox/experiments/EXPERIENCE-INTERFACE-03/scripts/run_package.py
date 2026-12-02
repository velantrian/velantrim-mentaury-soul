#!/usr/bin/env python3
"""Сборка артефактов EXPERIENCE-INTERFACE-03: acceptance → docs → RUN_META → SHA256SUMS."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from paths import offline_dir, pkg_root, repo_root


ARTIFACTS = [
    "REAL_EXECUTION_INTEGRATION.md",
    "EXECUTION_PATH_EVIDENCE.md",
    "DURABLE_STATE_VERIFICATION.md",
    "REVISION_INTEGRITY_REPORT.md",
    "FULL_MATRIX_FIXTURE_RESULTS.json",
    "METRICS.json",
    "AUTHORIZATION_GATE_RESULTS.md",
    "BLIND_EVALUATION_PROTOCOL.md",
    "PREFLIGHT_ACCEPTANCE.md",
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
    out = subprocess.check_output(
        ["git", "diff", "--name-only", base],
        cwd=str(repo_root()),
        text=True,
    )
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=str(repo_root()),
        text=True,
    )
    names = []
    for x in (out + untracked).splitlines():
        x = x.strip()
        if not x:
            continue
        # не инвентаризировать эфемерные matrix state trees
        if "/offline/matrix_runs/" in x or x.endswith("__pycache__") or x.endswith(".pyc"):
            continue
        names.append(x)
    return sorted(set(names))


def main() -> int:
    pkg = pkg_root()
    offline = offline_dir()
    base = "10507a9cf0ef32c80dcaaa57b9208dbac34d9647"

    # 1) acceptance
    acc = subprocess.run([sys.executable, str(pkg / "scripts" / "acceptance_suite.py")], cwd=str(pkg / "scripts"))
    if acc.returncode != 0:
        print("ACCEPTANCE FAILED", file=sys.stderr)
        # still write HOLD meta if results exist
    acc_path = offline / "ACCEPTANCE_RESULTS.json"
    acceptance = json.loads(acc_path.read_text()) if acc_path.exists() else {"passed": 0, "failed": 99, "total": 22}

    metrics = json.loads((pkg / "METRICS.json").read_text()) if (pkg / "METRICS.json").exists() else []
    matrix_summary = {}
    if (pkg / "FULL_MATRIX_FIXTURE_RESULTS.json").exists():
        matrix_summary = json.loads((pkg / "FULL_MATRIX_FIXTURE_RESULTS.json").read_text()).get("summary", {})

    # durable counts
    durable = {}
    for cell in metrics:
        key = f"{cell['model']}-{cell['config']}"
        durable[key] = {
            "proposal_persisted": cell["proposal"]["persisted"],
            "proposal_restored": cell["proposal"]["restored"],
            "revision_applied": cell["revision"]["revision_applied"],
            "ops_generated_proposal": cell["proposal"]["operations_generated"],
            "ops_executed_proposal": cell["proposal"]["operations_executed"],
            "ops_succeeded_proposal": cell["proposal"]["operations_succeeded"],
            "ops_generated_revision": cell["revision"]["operations_generated"],
            "ops_executed_revision": cell["revision"]["operations_executed"],
            "ops_succeeded_revision": cell["revision"]["operations_succeeded"],
        }

    failed = int(acceptance.get("failed") or 0)
    passed = int(acceptance.get("passed") or 0)
    total = int(acceptance.get("total") or 22)
    verdict = "READY_FOR_INDEPENDENT_ACCEPTANCE" if failed == 0 and passed == total else "HOLD"

    # PREFLIGHT markdown
    lines = [
        "# PREFLIGHT_ACCEPTANCE — EXPERIENCE-INTERFACE-03",
        "",
        f"**Verdict:** `{verdict}`",
        "",
        f"- Engineering readiness: **{passed}/{total}** mandatory checks",
        "- Scientific validation: **NOT_CLAIMED** (fixture transport only)",
        "- LIVE_AUTHORIZATION = **CLOSED**",
        "- PREVIOUS_OWNER_GO = **CONSUMED**",
        "- EXPERIMENT_STATUS = **NOT_RUN**",
        f"- Fixture calls: **{matrix_summary.get('completed_calls', 0)}/408**",
        "- External API calls: **0**",
        "",
        "## Mandatory checks 01–22",
        "",
        "| ID | Status | Detail |",
        "|----|--------|--------|",
    ]
    for r in acceptance.get("results") or []:
        detail = r.get("detail")
        if isinstance(detail, dict):
            detail_s = json.dumps(detail, ensure_ascii=False)[:120]
        else:
            detail_s = str(detail)[:120]
        lines.append(f"| {r.get('id')} | **{r.get('status')}** | `{detail_s}` |")
    lines += [
        "",
        "## Readiness denominators",
        "",
        f"- Offline engineering acceptance: **{passed}/{total}**",
        "- Scientific / LIVE validation: **0/1** (not run; fixture ≠ LIVE)",
        "",
        "REPORT AND STOP.",
        "",
    ]
    (pkg / "PREFLIGHT_ACCEPTANCE.md").write_text("\n".join(lines), encoding="utf-8")

    run_meta = {
        "package": "EXPERIENCE-INTERFACE-03",
        "title": "REAL EXECUTION INTEGRATION",
        "base": base,
        "application_baseline": "a8c41f83697fb281c051012260319b921cf2bde8",
        "head_at_package_build": git_head(),
        "changed_files": changed_files(base),
        "fixture_calls": f"{matrix_summary.get('completed_calls', 0)}/408",
        "external_api_calls": 0,
        "durable_persistence_counts": durable,
        "acceptance": {"passed": passed, "failed": failed, "total": total, "not_tested": acceptance.get("not_tested", 0)},
        "live_authorization": "CLOSED",
        "previous_owner_go": "CONSUMED",
        "experiment_status": "NOT_RUN",
        "verdict": verdict,
        "engineering_readiness": f"{passed}/{total}",
        "scientific_validation": "NOT_CLAIMED — fixture transport only",
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "journal": "sandbox/journal/J-025_EXPERIENCE_INTERFACE_03.md",
    }
    # RUN_META before SHA256SUMS
    (pkg / "RUN_META.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n")
    (offline / "RUN_META.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n")

    # SHA256 of deliverables (excluding SHA256SUMS itself)
    lines = []
    for name in ARTIFACTS:
        p = pkg / name
        if p.exists():
            lines.append(f"{sha256_file(p)}  {name}")
    # also hash key scripts and templates
    extras = [
        "scripts/durable_cycle.py",
        "scripts/matrix_runner.py",
        "scripts/auth_gates.py",
        "scripts/lp05_entry.py",
        "scripts/acceptance_suite.py",
        "auth_templates/LIVE_AUTHORIZATION_CLOSED.json",
        "blind/BLIND_EVAL_PACK_TEMPLATE.json",
    ]
    for rel in extras:
        p = pkg / rel
        if p.exists():
            lines.append(f"{sha256_file(p)}  {rel}")
    lines.sort(key=lambda s: s.split()[-1])
    (pkg / "SHA256SUMS").write_text("\n".join(lines) + "\n")

    # verify
    verify = {"ok": True, "checked": [], "missing": []}
    for name in ARTIFACTS + ["SHA256SUMS"]:
        if (pkg / name).exists():
            verify["checked"].append(name)
        else:
            verify["missing"].append(name)
            verify["ok"] = False
    (offline / "SHA256_VERIFY.json").write_text(json.dumps(verify, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "acceptance": f"{passed}/{total}", "verify_ok": verify["ok"]}, indent=2))
    return 0 if verdict == "READY_FOR_INDEPENDENT_ACCEPTANCE" and verify["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
