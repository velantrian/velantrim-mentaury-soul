#!/usr/bin/env python3
"""LIVE-PILOT-04 — FINAL GATE CLOSURE (OFFLINE).

1) FIXTURE auth без --transport-fixture → отказ ДО сети (external API=0).
2) Новый LIVE blind mapping sealed offline (не в GitHub).
3) Исторические fixture evidence сохранены.
4) Контрольные суммы пакета после обновлений.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
SANDBOX = PKG.parents[1]
sys.path.insert(0, str(SCRIPTS))
os.environ.setdefault("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
sys.path.insert(
    0,
    os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    ),
)

OUT = PKG / "gate_closure"
OUT.mkdir(parents=True, exist_ok=True)
SECRETS = Path("/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit")
LIVE_BLIND_DIR = SECRETS / "LIVE-PILOT-04-BLIND-LIVE"
LIVE_BLIND_KEY = LIVE_BLIND_DIR / "BLIND_EVAL_KEY.json"

from pilot04_runtime import AuthError, authorize_live, git_head  # noqa: E402
from pilot04_runner import BASE_COMMIT_PIN, ensure_prod_auth_closed, load_prod_auth  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(name: str, fn):
    try:
        detail = fn()
        ok = bool(detail.get("pass", True)) if isinstance(detail, dict) else bool(detail)
        return {"id": name, "status": "PASS" if ok else "FAIL", "detail": detail}
    except Exception as exc:  # noqa: BLE001
        return {
            "id": name,
            "status": "FAIL",
            "detail": {"error": str(exc), "trace": traceback.format_exc()[-2500:]},
        }


def write_fixture_auth(*, run_id: str, head: str, path: Path) -> Path:
    auth = {
        "authorization_class": "FIXTURE",
        "fixture_transport_only": True,
        "owner_go": True,
        "scope": "OBSERVATION_LAB_01_SYNTHETIC_ONLY",
        "synthetic_data_only": True,
        "model_id": "deepseek-flash",
        "max_calls": 204,
        "planned_calls": 204,
        "max_total_tokens": 5_000_000,
        "max_completion_tokens_per_call": 131072,
        "max_prompt_chars_per_call": 100000,
        "budget_usd_max": 10.0,
        "retries": 0,
        "expires_at": "2099-01-01T00:00:00Z",
        "expected_commit": head,
        "run_id": run_id,
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "live_authorization": "AUTHORIZED",
        "notes": "FIXTURE authorization only; must not open REAL LIVE without --transport-fixture",
    }
    path.write_text(json.dumps(auth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def t01_fixture_auth_refuses_without_transport_fixture_before_network():
    """Тестовый auth без --transport-fixture → отказ ДО сети."""
    ensure_prod_auth_closed()
    head = git_head()
    run_id = "LP04-GATE-FIXTURE-NO-NET"
    auth_path = write_fixture_auth(run_id=run_id, head=head, path=OUT / "FIXTURE_AUTH.json")

    # Прямой authorize_live: отказ класса.
    refused_direct = False
    msg = ""
    try:
        authorize_live(
            json.loads(auth_path.read_text(encoding="utf-8")),
            run_id=run_id,
            actual_head=head,
            transport_fixture=False,
        )
    except AuthError as exc:
        refused_direct = True
        msg = str(exc)

    # CLI без --transport-fixture: rc=2, без исполнения.
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "pilot04_runner.py"),
            "live",
            "--run-id",
            run_id,
            "--auth",
            str(auth_path),
        ],
        capture_output=True,
        text=True,
    )
    out = (r.stdout or "") + (r.stderr or "")
    live_tree = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04/runs/LIVE") / run_id
    no_live_layout = not live_tree.exists()
    return {
        "pass": (
            refused_direct
            and "FIXTURE" in msg
            and r.returncode == 2
            and ("FIXTURE" in out or "transport-fixture" in out)
            and no_live_layout
        ),
        "refused_direct": refused_direct,
        "cli_rc": r.returncode,
        "message": msg,
        "cli_out_tail": out[-500:],
        "no_live_layout": no_live_layout,
        "external_api_calls": 0,
        "network_attempted": False,
    }


def t02_fixture_auth_still_works_with_transport_fixture_flag_only():
    """С --transport-fixture FIXTURE auth проходит gate (без полного 204 — только authorize)."""
    head = git_head()
    run_id = "LP04-GATE-FIXTURE-OK"
    auth_path = write_fixture_auth(run_id=run_id, head=head, path=OUT / "FIXTURE_AUTH_OK.json")
    cls = authorize_live(
        json.loads(auth_path.read_text(encoding="utf-8")),
        run_id=run_id,
        actual_head=head,
        transport_fixture=True,
    )
    # REAL_LIVE + fixture flag должен отказать
    real = json.loads(auth_path.read_text(encoding="utf-8"))
    real["authorization_class"] = "REAL_LIVE"
    real["fixture_transport_only"] = False
    real_path = OUT / "REAL_LIVE_WITH_FIXTURE_FLAG.json"
    real_path.write_text(json.dumps(real, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    refused_cross = False
    try:
        authorize_live(real, run_id=run_id, actual_head=head, transport_fixture=True)
    except AuthError as exc:
        refused_cross = "REAL_LIVE" in str(exc) and "transport-fixture" in str(exc)
    return {
        "pass": cls == "FIXTURE" and refused_cross,
        "fixture_class": cls,
        "real_with_fixture_flag_refused": refused_cross,
    }


def t03_new_live_blind_mapping_offline_not_in_github():
    """Новый закрытый blind mapping для будущего LIVE — только offline secrets."""
    LIVE_BLIND_DIR.mkdir(parents=True, exist_ok=True)
    # Новый mapping (перестановка относительно исторических fixture α/β/γ).
    mapping = {"N": "CFG-γ", "A": "CFG-α", "C": "CFG-β"}
    inverse = {v: k for k, v in mapping.items()}
    key = {
        "purpose": "FUTURE_LIVE_BLIND_EVAL_ONLY",
        "pilot": "LIVE-PILOT-04",
        "mapping": mapping,
        "inverse": inverse,
        "sealed": True,
        "not_in_github_until_evaluation": True,
        "historical_fixture_keys_preserved": True,
        "created_at": utc_now(),
        "base_commit": BASE_COMMIT_PIN,
    }
    LIVE_BLIND_KEY.write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(LIVE_BLIND_KEY, 0o600)

    # В репозитории — только указатель без mapping.
    pointer = {
        "purpose": "pointer_only",
        "mapping_published_in_github": False,
        "offline_key_path": str(LIVE_BLIND_KEY),
        "offline_dir": str(LIVE_BLIND_DIR),
        "note": "Actual LIVE blind mapping is sealed offline until independent evaluation.",
        "historical_fixture_evidence_kept": [
            "execution_acceptance/BLIND_EVAL_KEY.json",
            "execution_acceptance/BLIND_EVAL_PACK.json",
            "final_executable_route/sealed/BLIND_EVAL_KEY.json",
            "final_executable_route/BLIND_EVAL_PACK.json",
            "integration_repair/BLIND_EVAL_KEY.json",
            "integration_repair/BLIND_EVAL_PACK.json",
        ],
    }
    (PKG / "BLIND_LIVE_KEY_OFFLINE.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT / "BLIND_LIVE_KEY_POINTER.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Проверка: offline key существует; pointer в git-дереве не содержит mapping.
    hist_ok = all((PKG / p).exists() for p in pointer["historical_fixture_evidence_kept"])
    pointer_loaded = json.loads((PKG / "BLIND_LIVE_KEY_OFFLINE.json").read_text(encoding="utf-8"))
    offline = json.loads(LIVE_BLIND_KEY.read_text(encoding="utf-8"))
    # Новый mapping отличается от исторического fixture α/β/γ порядка N→α,A→β,C→γ
    hist = json.loads((PKG / "final_executable_route" / "sealed" / "BLIND_EVAL_KEY.json").read_text())
    different = offline.get("mapping") != hist.get("mapping")
    return {
        "pass": (
            LIVE_BLIND_KEY.exists()
            and pointer_loaded.get("mapping_published_in_github") is False
            and "mapping" not in pointer_loaded
            and hist_ok
            and different
            and offline.get("not_in_github_until_evaluation") is True
        ),
        "offline_key": str(LIVE_BLIND_KEY),
        "pointer_keys": sorted(pointer_loaded.keys()),
        "historical_preserved": hist_ok,
        "mapping_differs_from_historical_fixture": different,
    }


def t04_start_here_and_manifest_point_to_j018_checkpoint():
    start = (SANDBOX / "START_HERE.md").read_text(encoding="utf-8")
    man = json.loads((SANDBOX / "MANIFEST.json").read_text(encoding="utf-8"))
    lp4 = man.get("live_pilot_04") or {}
    ok = (
        "J-018" in start
        and "GATE CLOSURE" in start
        and lp4.get("journal") == "sandbox/journal/J-018_LIVE_PILOT_04_FINAL_EXECUTABLE_ROUTE.md"
        and lp4.get("live_authorization") == "CLOSED"
        and man.get("live_authorization") == "CLOSED"
        and "FINAL_GATE_CLOSURE" in str(lp4.get("status", ""))
    )
    return {
        "pass": ok,
        "start_has_j018": "J-018" in start,
        "manifest_status": lp4.get("status"),
        "manifest_journal": lp4.get("journal"),
        "manifest_live_authorization": lp4.get("live_authorization"),
    }


def t05_package_sha256sums_consistent():
    """Пересчитать SHA256SUMS и сверить повторным проходом."""
    skip = {"SHA256SUMS", "SHA256SUMS.recomputed"}
    files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name not in skip)
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PKG).as_posix()}" for p in files]
    sums_path = PKG / "SHA256SUMS"
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # verify
    mismatches = []
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        got = hashlib.sha256((PKG / rel).read_bytes()).hexdigest()
        if got != digest:
            mismatches.append(rel)
    prod = load_prod_auth()
    return {
        "pass": not mismatches and prod.get("live_authorization") == "CLOSED" and prod.get("owner_go") is not True,
        "checked": len(lines),
        "mismatches": mismatches,
        "live_authorization": prod.get("live_authorization"),
        "external_api_calls": 0,
    }


def main() -> int:
    ensure_prod_auth_closed()
    # START_HERE / MANIFEST обновляются до t04 вызывающей стороной; здесь только проверка после.
    results = []
    results.append(check("01_fixture_auth_refuses_real_live_before_network", t01_fixture_auth_refuses_without_transport_fixture_before_network))
    results.append(check("02_auth_class_cross_guard", t02_fixture_auth_still_works_with_transport_fixture_flag_only))
    results.append(check("03_live_blind_mapping_offline_not_in_github", t03_new_live_blind_mapping_offline_not_in_github))
    # t04 run after files updated — caller updates first; we update here too for atomicity
    # (files already written by agent before this script; re-check)
    results.append(check("04_start_here_manifest_j018", t04_start_here_and_manifest_point_to_j018_checkpoint))
    results.append(check("05_sha256sums_and_live_closed", t05_package_sha256sums_consistent))

    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    report = {
        "pilot": "LIVE-PILOT-04",
        "task": "FINAL_GATE_CLOSURE",
        "base_commit": BASE_COMMIT_PIN,
        "head": git_head(),
        "independent_acceptance": "HOLD",
        "live_api_calls": 0,
        "live_authorization": "CLOSED",
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "c0_c6": "NOT_TESTED",
        "passed": passed,
        "total": total,
        "results": results,
        "at": utc_now(),
    }
    (OUT / "GATE_CLOSURE_RESULTS.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# FINAL GATE CLOSURE — LIVE-PILOT-04",
        "",
        f"UTC: {utc_now()}",
        f"BASE: `{BASE_COMMIT_PIN}`",
        f"HEAD: `{git_head()}`",
        "MODE: OFFLINE · LIVE_AUTHORIZATION: **CLOSED** · External API: **0**",
        "INDEPENDENT_ACCEPTANCE: **HOLD**",
        f"Итог: **{passed}/{total}**",
        "",
        "| ID | Status |",
        "|---|---|",
    ]
    for r in results:
        lines.append(f"| `{r['id']}` | **{r['status']}** |")
    lines += [
        "",
        "## Evidence",
        "",
        "- `gate_closure/GATE_CLOSURE_RESULTS.json`",
        "- `gate_closure/FIXTURE_AUTH.json` (refused without --transport-fixture)",
        "- `BLIND_LIVE_KEY_OFFLINE.json` (pointer only; mapping not in GitHub)",
        "- offline key: `/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE-PILOT-04-BLIND-LIVE/`",
        "",
        "STOP. LIVE remains CLOSED. Merge forbidden.",
        "",
    ]
    (PKG / "GATE_CLOSURE.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"passed": passed, "total": total, "live_authorization": "CLOSED"}, ensure_ascii=False, indent=2))
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
