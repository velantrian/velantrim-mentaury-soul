"""BASELINE VERIFICATION — exact SHAs, package integrity, which adapter copy is actually imported."""
from __future__ import annotations

import hashlib
import subprocess

from common import *  # noqa: F403


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(repo: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout.strip()


def check_sums(pkg: Path) -> dict[str, Any]:
    f = pkg / "SHA256SUMS"
    if not f.exists():
        return {"present": False}
    bad, n = [], 0
    for line in f.read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split(None, 1)
        name = name.lstrip("*").strip()
        p = pkg / name
        n += 1
        if not p.exists() or sha(p) != digest:
            bad.append({"file": name, "exists": p.exists()})
    return {"present": True, "entries": n, "mismatches": bad}


def run() -> list[dict[str, Any]]:
    tid = "B00_baseline"
    d = test_dir(tid)
    import obslab.bridge as ob
    mods = {"durable_cycle": dc.__file__, "experience_adapter_02": ad.__file__, "prompt_build": pb.__file__,
            "revision_verify": rv.__file__, "obslab.bridge": ob.__file__}
    cfg = make_config("C", d / "probe_state" / "labcfg", APP)  # opening the bridge loads the core from APP/src
    cfg.close()
    mods["mentaury (core)"] = sys.modules["mentaury"].__file__
    copies = sorted(str(p.relative_to(REPO)) for p in REPO.rglob("experience_adapter_02.py"))
    actual = {
        "research_head": git(REPO, "rev-parse", "HEAD"),
        "research_dirty_files": git(REPO, "status", "--porcelain").splitlines(),
        "app_head": git(APP, "rev-parse", "HEAD"),
        "app_dirty_files": git(APP, "status", "--porcelain").splitlines(),
        "obslab_zip_sha256": sha(REPO / "sandbox/observation-lab/OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip"),
        "obslab_versions_json": json.loads((REPO / "sandbox/observation-lab/versions.json").read_text()),
        "obslab_extracted_sums": check_sums(Path(os.environ["OBSLAB_ROOT"])),
        "adapter_copies": {c: sha(REPO / c) for c in copies},
        "imported_modules": {k: str(Path(v).resolve()) for k, v in mods.items()},
        "imported_adapter_sha256": sha(Path(ad.__file__)),
        "ei04_package_sums": check_sums(EXP / "EXPERIENCE-INTERFACE-04"),
        "ei03_package_sums": check_sums(EXP / "EXPERIENCE-INTERFACE-03"),
        "lp04_scripts_listed_in_lp04_sums": "see LIVE-PILOT-04/SHA256SUMS" if (EXP / "LIVE-PILOT-04" / "SHA256SUMS").exists() else "absent",
        "ei04_expected_app_baseline": pb.__dict__.get("EXPECTED_APP_BASELINE") or
        __import__("paths").EXPECTED_APP_BASELINE,
        "gate_ops_issued_by_normal_track": sorted(
            str(p.relative_to(REPO)) for base in ("EXPERIENCE-INTERFACE-02", "EXPERIENCE-INTERFACE-03",
                                                   "EXPERIENCE-INTERFACE-04", "LIVE-PILOT-04")
            for p in (EXP / base / "scripts").glob("*.py") if '"op": "gate"' in p.read_text("utf-8")),
    }
    ok = (actual["research_head"] == os.environ.get("ETR_RESEARCH_SHA", "6a90cef7e729940815888e6cd7eac7c6cf3d22c0")
          and actual["app_head"] == "a8c41f83697fb281c051012260319b921cf2bde8"
          and not actual["app_dirty_files"] and not actual["obslab_extracted_sums"]["mismatches"]
          and len(set(actual["adapter_copies"].values())) == 1)
    return [result(tid, title="Baseline verification", path="static + import introspection",
                   components={"real": REAL, "stub": [], "intervention": []},
                   expected="Exact SHAs; clean app checkout; obslab and adapter integrity; real modules imported.",
                   actual=actual, verdict="CONTROL_PASSED" if ok else "CONTROL_FAILED",
                   interpretation="See BASELINE_VERIFICATION.md.", code_refs=[], trace=[])]
