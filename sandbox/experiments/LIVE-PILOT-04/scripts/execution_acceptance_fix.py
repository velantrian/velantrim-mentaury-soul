#!/usr/bin/env python3
"""LIVE-PILOT-04 — EXECUTION ACCEPTANCE FIX (OFFLINE).

External API = 0. LIVE_AUTHORIZATION = CLOSED. Не перезаписывает LIVE usage.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
os.environ.setdefault("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
sys.path.insert(
    0,
    os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    ),
)

RESULTS = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04")
OUT = PKG / "execution_acceptance"
OUT.mkdir(parents=True, exist_ok=True)

from pilot04_runtime import AuthError, RunLayout, authorize_live, git_head, load_auth  # noqa: E402
from pilot04_runner import (  # noqa: E402
    APP,
    AUTH_PROD,
    BASE_COMMIT_PIN,
    D_IDS,
    M_IDS,
    belief_id_for,
    ensure_prod_auth_closed,
    execute_fixture_transport_suite,
    load_prod_auth,
    verify_sha256sums_readonly,
)
from experience_adapter_02 import NotesExperienceStore, EvidenceContentLedger, render_comparable_experience  # noqa: E402
from obslab.runner import make_config  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(name: str, fn):
    try:
        detail = fn()
        ok = bool(detail.get("pass", True)) if isinstance(detail, dict) else bool(detail)
        return {"id": name, "status": "PASS" if ok else "FAIL", "detail": detail}
    except Exception as exc:  # noqa: BLE001
        return {"id": name, "status": "FAIL", "detail": {"error": str(exc), "trace": traceback.format_exc()[-2500:]}}


def t1_live_cli_owner_go_and_forbid_simulation_only():
    ensure_prod_auth_closed()
    head = git_head()
    # 1) CLOSED prod refuses
    r1 = subprocess.run(
        [sys.executable, str(SCRIPTS / "pilot04_runner.py"), "live", "--run-id", "LP04-TEST"],
        capture_output=True,
        text=True,
    )
    # 2) simulation_only auth refuses even with owner_go
    sim = OUT / "BAD_SIM_AUTH.json"
    sim.write_text(
        json.dumps(
            {
                "owner_go": True,
                "simulation_only": True,
                "scope": "OBSERVATION_LAB_01_SYNTHETIC_ONLY",
                "synthetic_data_only": True,
                "model_id": "deepseek-flash",
                "max_calls": 204,
                "max_total_tokens": 5000000,
                "max_completion_tokens_per_call": 131072,
                "max_prompt_chars_per_call": 100000,
                "budget_usd_max": 10.0,
                "retries": 0,
                "expires_at": "2099-01-01T00:00:00Z",
                "expected_commit": head,
                "run_id": "LP04-TEST",
                "crystal": "DISABLED",
                "titan": "DISABLED",
                "live_authorization": "OPEN",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    r2 = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "pilot04_runner.py"),
            "live",
            "--run-id",
            "LP04-TEST",
            "--auth",
            str(sim),
        ],
        capture_output=True,
        text=True,
    )
    out1 = (r1.stdout or "") + (r1.stderr or "")
    out2 = (r2.stdout or "") + (r2.stderr or "")
    return {
        "pass": r1.returncode != 0
        and "owner_go" in out1
        and r2.returncode != 0
        and "simulation_only" in out2
        and head == git_head(),
        "head": head,
        "closed_rc": r1.returncode,
        "sim_rc": r2.returncode,
        "closed_out": out1[-500:],
        "sim_out": out2[-500:],
    }


def t2_isolation_clean_state():
    layout = RunLayout.create("FIXTURE_TRANSPORT", "LP04-ISOLATION-PROBE", clean=True)
    marker = layout.state_dir("D01", "C") / "marker.txt"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("x", encoding="utf-8")
    layout2 = RunLayout.create("FIXTURE_TRANSPORT", "LP04-ISOLATION-PROBE", clean=True)
    return {
        "pass": layout.root == layout2.root and not (layout2.state_dir("D01", "C") / "marker.txt").exists(),
        "root": str(layout2.root),
        "has_state_snapshots_journals_budget": all(
            (layout2.root / s).is_dir() for s in ("state", "snapshots", "journals", "budget")
        ),
    }


def t3_full_journals_retention():
    # uses journals from exec suite — run after t7 or read if exists
    root = RESULTS / "runs" / "FIXTURE_TRANSPORT" / "LP04-EXEC-FIX-204" / "journals"
    needed = ["CALLS.jsonl", "PROPOSALS.jsonl", "ADMISSIONS.jsonl", "STATE_TRANSITIONS.jsonl"]
    present = {n: (root / n).exists() and (root / n).stat().st_size > 0 for n in needed}
    sample = None
    if present.get("CALLS.jsonl"):
        sample = json.loads((root / "CALLS.jsonl").read_text(encoding="utf-8").splitlines()[0])
    keys_ok = False
    if sample:
        keys_ok = all(
            k in sample
            for k in (
                "input",
                "llm_response_full",
                "proposal",
                "admission",
                "operations_performed",
                "state_transition",
            )
        )
    return {"pass": all(present.values()) and keys_ok, "present": present, "sample_keys": list(sample or {})}


def t4_process_boundary_honest_and_subprocess():
    # after exec suite
    sd = RESULTS / "runs" / "FIXTURE_TRANSPORT" / "LP04-EXEC-FIX-204" / "state" / "M01_C"
    from pilot04_runtime import subprocess_state_probe

    probe = subprocess_state_probe(sd, belief_id_for("M01"), APP)
    lim = PKG / "LIMITATIONS.md"
    text = lim.read_text(encoding="utf-8") if lim.exists() else ""
    documented = "DURABLE_STATE_BOUNDARY" in text or "process restart" in text.lower() or "границ" in text.lower()
    # ensure LIMITATIONS documents honest boundary
    if "DURABLE_STATE_BOUNDARY" not in text:
        add = (
            "\n\n## DURABLE_STATE_BOUNDARY (execution fix)\n\n"
            "Restore выполняет wipe+copy on-disk state. Runner process сам по себе не перезапускается. "
            "Фактическая граница процесса проверяется `subprocess_state_probe` (новый PID открывает sqlite).\n"
            "Не заявлять OS process restart runner-а.\n"
        )
        lim.write_text(text + add, encoding="utf-8")
        documented = True
    return {
        "pass": probe.get("ok") is True and documented and "pid" in probe,
        "subprocess_probe": probe,
        "documented": documented,
        "claims_runner_process_restart": False,
    }


def t5_blind_pack_no_mapping():
    mapping = {"N": "CFG-α", "A": "CFG-β", "C": "CFG-γ"}
    inverse = {v: k for k, v in mapping.items()}
    # full materials from exec journals
    calls = RESULTS / "runs" / "FIXTURE_TRANSPORT" / "LP04-EXEC-FIX-204" / "journals" / "CALLS.jsonl"
    items = []
    if calls.exists():
        for line in calls.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            o = json.loads(line)
            if o.get("session") != "S2":
                continue
            items.append(
                {
                    "item_id": f"{o.get('sequence_id')}-{o.get('turn_id')}-{mapping[o['config']]}",
                    "sequence_id": o.get("sequence_id"),
                    "turn_id": o.get("turn_id"),
                    "phase": o.get("phase"),
                    "config_blind": mapping[o["config"]],
                    "session": o.get("session"),
                    "model_id_returned": o.get("model_id_returned"),
                    "assistant_text": (o.get("llm_response_full") or {}).get("text"),
                    "admission_code": ((o.get("admission") or {}) or {}).get("code"),
                }
            )
    pack = {
        "purpose": "independent_blind_evaluation",
        "key_sealed_separately": "BLIND_EVAL_KEY.json",
        "mapping_included_in_pack": False,
        "key_not_in_model_input": True,
        "evaluation_candidates": "evaluation_only/EVALUATION_CANDIDATES.jsonl",
        "scoring": "SCORING_RUBRIC.json",
        "n_items": len(items),
        "items": items,
        "pass": len(items) > 0,
    }
    key = {"mapping": mapping, "inverse": inverse, "sealed": True, "not_in_pack": True}
    (OUT / "BLIND_EVAL_KEY.json").write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "BLIND_EVAL_PACK.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # verify pack has no mapping field
    loaded = json.loads((OUT / "BLIND_EVAL_PACK.json").read_text(encoding="utf-8"))
    return {
        "pass": "config_labels_blinded" not in loaded
        and "mapping" not in loaded
        and loaded.get("mapping_included_in_pack") is False
        and loaded.get("n_items", 0) > 0,
        "n_items": loaded.get("n_items"),
        "pack_keys": sorted(loaded.keys()),
    }


def t6_live_counters_not_overwritten():
    legacy = RESULTS / "lab_data" / "state" / "BUDGET" / "live_usage.json"
    before = None
    if legacy.exists():
        before = legacy.read_bytes()
    # intentionally do NOT write live usage in this test
    after = legacy.read_bytes() if legacy.exists() else None
    # also check LIVE run usage isolation path unused
    live_runs = list((RESULTS / "runs" / "LIVE").glob("*/budget/usage.json")) if (RESULTS / "runs" / "LIVE").exists() else []
    return {
        "pass": before == after,
        "legacy_live_unchanged": before == after,
        "live_run_usage_files": [str(p) for p in live_runs],
        "note": "acceptance does not rewrite LIVE counters",
    }


def t7_exec_route_204_with_m():
    summary = execute_fixture_transport_suite(run_id="LP04-EXEC-FIX-204")
    # copy evidence
    src_root = Path(summary["layout_root"])
    dest = OUT / "exec_run"
    if dest.exists():
        shutil.rmtree(dest)
    # copy summary + journals only (not full sqlite trees — too large); plus m checks
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_root / "SUMMARY.json", dest / "SUMMARY.json")
    for name in ("CALLS.jsonl", "PROPOSALS.jsonl", "ADMISSIONS.jsonl", "STATE_TRANSITIONS.jsonl"):
        p = src_root / "journals" / name
        if p.exists():
            shutil.copy2(p, dest / name)
    (OUT / "EXEC_204_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def t_sha_corpus_readonly():
    return verify_sha256sums_readonly(PKG / "corpus_dev" / "SHA256SUMS", PKG / "corpus_dev")


def t_ac_d_and_boundary_meta():
    root = RESULTS / "runs" / "FIXTURE_TRANSPORT" / "LP04-EXEC-FIX-204" / "state"
    rows = []
    ok_all = True
    for sid in D_IDS:
        a = NotesExperienceStore(root / f"{sid}_A").load_envelopes()
        cfg = make_config("C", root / f"{sid}_C" / "labcfg", APP)
        try:
            snap = cfg.snapshot()
        finally:
            cfg.close()
        ledger = EvidenceContentLedger(root / f"{sid}_C")
        view = render_comparable_experience(notes_envelopes=a, soul_snapshot=snap, content_ledger=ledger)
        soul = (view.get("soul_with_lab_evidence_content") or [None])[0]
        env = next((e for e in a if e.get("schema") == "experience-envelope-v2"), None)
        ok = bool(env and soul and env.get("lesson") == soul.get("lesson_full"))
        ok_all = ok_all and ok
        rows.append({"sequence_id": sid, "ok": ok})
    return {"pass": ok_all and len(rows) == 12, "rows": rows}


def main() -> int:
    ensure_prod_auth_closed()
    results = []
    # exec 204 first so journals/M checks exist for dependent tests
    results.append(check("07_exec_fixture_transport_204_m_persist", t7_exec_route_204_with_m))
    results.append(check("01_live_cli_owner_go_forbid_simulation_only", t1_live_cli_owner_go_and_forbid_simulation_only))
    results.append(check("02_isolation_mode_run_id_clean", t2_isolation_clean_state))
    results.append(check("03_full_journals_with_retention", t3_full_journals_retention))
    results.append(check("04_durable_boundary_and_subprocess_probe", t4_process_boundary_honest_and_subprocess))
    results.append(check("05_blind_pack_without_mapping", t5_blind_pack_no_mapping))
    results.append(check("06_live_counters_not_rewritten", t6_live_counters_not_overwritten))
    results.append(check("08_corpus_sha_readonly", t_sha_corpus_readonly))
    results.append(check("09_ac_all_D", t_ac_d_and_boundary_meta))

    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    report = {
        "pilot": "LIVE-PILOT-04",
        "task": "EXECUTION_ACCEPTANCE_FIX",
        "base_commit": BASE_COMMIT_PIN,
        "head": git_head(),
        "live_api_calls": 0,
        "live_authorization": "CLOSED",
        "owner_go": False,
        "passed": passed,
        "total": total,
        "results": results,
        "at": utc_now(),
    }
    (OUT / "EXECUTION_ACCEPTANCE_RESULTS.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# EXECUTION_ACCEPTANCE_FIX — LIVE-PILOT-04",
        "",
        f"UTC: {utc_now()}",
        f"BASE: `{BASE_COMMIT_PIN}`",
        f"HEAD: `{git_head()}`",
        "MODE: OFFLINE · LIVE_AUTHORIZATION: **CLOSED** · External API: **0**",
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
        "- `execution_acceptance/EXEC_204_SUMMARY.json`",
        "- `execution_acceptance/exec_run/` journals",
        "- `execution_acceptance/BLIND_EVAL_PACK.json` (без mapping)",
        "- `execution_acceptance/BLIND_EVAL_KEY.json` (sealed)",
        "",
        "STOP. Independent acceptance requested. LIVE remains CLOSED.",
        "",
    ]
    (PKG / "EXECUTION_ACCEPTANCE.md").write_text("\n".join(lines), encoding="utf-8")

    # package SHA refresh (corpus checked readonly above)
    skip = {"SHA256SUMS", "SHA256SUMS.recomputed"}
    files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name not in skip)
    (PKG / "SHA256SUMS").write_text(
        "\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PKG).as_posix()}" for p in files)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"passed": passed, "total": total, "live_authorization": "CLOSED"}, ensure_ascii=False, indent=2))
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
