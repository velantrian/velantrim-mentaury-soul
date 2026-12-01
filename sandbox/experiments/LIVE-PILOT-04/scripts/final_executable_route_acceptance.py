#!/usr/bin/env python3
"""LIVE-PILOT-04 — FINAL EXECUTABLE ROUTE (OFFLINE).

Проверяет, что cmd_live после авторизации исполняет полный 204-маршрут
через тот же оркестратор, что и injected transport. External API = 0.
Production LIVE_AUTHORIZATION остаётся CLOSED. INDEPENDENT_ACCEPTANCE = HOLD.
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
OUT = PKG / "final_executable_route"
OUT.mkdir(parents=True, exist_ok=True)
SEALED = OUT / "sealed"
SEALED.mkdir(parents=True, exist_ok=True)

from experience_adapter_02 import find_forbidden  # noqa: E402
from pilot04_runtime import (  # noqa: E402
    ALLOWED_LIVE_AUTH_STATUS,
    AuthError,
    RunLayout,
    authorize_live,
    git_head,
    layout_has_evidence,
    redact_tree,
)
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

# Исторический fixture mapping (только для сохранённых fixture evidence; НЕ для LIVE).
HISTORICAL_FIXTURE_BLIND_MAP = {"N": "CFG-α", "A": "CFG-β", "C": "CFG-γ"}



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


def write_ephemeral_auth(*, run_id: str, head: str, path: Path, **overrides) -> Path:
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
        "thinking": {"type": "enabled"},
        "reasoning_effort": "max",
        "temperature": 0,
        "stream": False,
        "notes": "ephemeral OFFLINE authorized fixture auth; NOT production OPEN",
    }
    auth.update(overrides)
    path.write_text(json.dumps(auth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def t01_cmd_live_refuses_closed_and_simulation_only():
    ensure_prod_auth_closed()
    head = git_head()
    r1 = subprocess.run(
        [sys.executable, str(SCRIPTS / "pilot04_runner.py"), "live", "--run-id", "LP04-ROUTE-REFUSE"],
        capture_output=True,
        text=True,
    )
    sim = OUT / "BAD_SIM_AUTH.json"
    write_ephemeral_auth(
        run_id="LP04-ROUTE-REFUSE",
        head=head,
        path=sim,
        simulation_only=True,
        live_authorization="OPEN",
    )
    r2 = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "pilot04_runner.py"),
            "live",
            "--run-id",
            "LP04-ROUTE-REFUSE",
            "--auth",
            str(sim),
            "--transport-fixture",
        ],
        capture_output=True,
        text=True,
    )
    out1 = (r1.stdout or "") + (r1.stderr or "")
    out2 = (r2.stdout or "") + (r2.stderr or "")
    return {
        "pass": r1.returncode == 2
        and ("owner_go" in out1 or "live_authorization" in out1)
        and r2.returncode == 2
        and "simulation_only" in out2,
        "closed_rc": r1.returncode,
        "sim_rc": r2.returncode,
        "allowed_statuses": sorted(ALLOWED_LIVE_AUTH_STATUS),
    }


def t02_auth_strict_budget_tokens_head_run_id():
    head = git_head()
    cases = []
    # bad budget (REAL_LIVE class so class-gate is not the first failure)
    p = OUT / "BAD_BUDGET.json"
    write_ephemeral_auth(
        run_id="LP04-AUTH-STRICT",
        head=head,
        path=p,
        budget_usd_max=0,
        authorization_class="REAL_LIVE",
        fixture_transport_only=False,
    )
    try:
        authorize_live(json.loads(p.read_text()), run_id="LP04-AUTH-STRICT", actual_head=head, transport_fixture=False)
        cases.append({"case": "budget_zero", "ok": False})
    except AuthError as exc:
        cases.append({"case": "budget_zero", "ok": "finite positive" in str(exc) or "budget" in str(exc)})
    # token ceiling
    p2 = OUT / "BAD_TOKENS.json"
    write_ephemeral_auth(
        run_id="LP04-AUTH-STRICT",
        head=head,
        path=p2,
        max_total_tokens=9_999_999,
        authorization_class="REAL_LIVE",
        fixture_transport_only=False,
    )
    try:
        authorize_live(
            json.loads(p2.read_text()),
            run_id="LP04-AUTH-STRICT",
            actual_head=head,
            transport_fixture=False,
        )
        cases.append({"case": "token_ceiling", "ok": False})
    except AuthError as exc:
        cases.append({"case": "token_ceiling", "ok": "ceiling" in str(exc) or "max_total_tokens" in str(exc)})
    # head mismatch
    p3 = OUT / "BAD_HEAD.json"
    write_ephemeral_auth(
        run_id="LP04-AUTH-STRICT",
        head="0" * 40,
        path=p3,
        authorization_class="REAL_LIVE",
        fixture_transport_only=False,
    )
    try:
        authorize_live(
            json.loads(p3.read_text()),
            run_id="LP04-AUTH-STRICT",
            actual_head=head,
            transport_fixture=False,
        )
        cases.append({"case": "head", "ok": False})
    except AuthError as exc:
        cases.append({"case": "head", "ok": "expected_commit" in str(exc)})
    # unsafe run_id
    try:
        authorize_live(
            json.loads(
                write_ephemeral_auth(
                    run_id="bad id",
                    head=head,
                    path=OUT / "BAD_RUNID.json",
                    authorization_class="REAL_LIVE",
                    fixture_transport_only=False,
                ).read_text()
            ),
            run_id="bad id",
            actual_head=head,
            transport_fixture=False,
        )
        cases.append({"case": "run_id", "ok": False})
    except AuthError as exc:
        cases.append({"case": "run_id", "ok": "run_id" in str(exc)})
    # status not in allow-list
    p4 = OUT / "BAD_STATUS.json"
    write_ephemeral_auth(
        run_id="LP04-AUTH-STRICT",
        head=head,
        path=p4,
        live_authorization="PENDING",
        authorization_class="REAL_LIVE",
        fixture_transport_only=False,
    )
    try:
        authorize_live(
            json.loads(p4.read_text()),
            run_id="LP04-AUTH-STRICT",
            actual_head=head,
            transport_fixture=False,
        )
        cases.append({"case": "status", "ok": False})
    except AuthError as exc:
        cases.append({"case": "status", "ok": "allowed status" in str(exc)})
    return {"pass": all(c["ok"] for c in cases), "cases": cases}


def t03_no_reuse_or_delete_live_evidence():
    rid = "LP04-LIVE-EVIDENCE-GUARD"
    root = RESULTS / "runs" / "LIVE" / rid
    if root.exists():
        shutil.rmtree(root)
    layout = RunLayout.create("LIVE", rid, clean=False)
    j = layout.journal("CALLS.jsonl")
    j.write_text(json.dumps({"marker": "existing-live-evidence"}) + "\n", encoding="utf-8")
    head = git_head()
    auth = write_ephemeral_auth(
        run_id=rid,
        head=head,
        path=OUT / "GUARD_AUTH.json",
        live_authorization="OPEN",
        authorization_class="REAL_LIVE",
        fixture_transport_only=False,
    )
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "pilot04_runner.py"),
            "live",
            "--run-id",
            rid,
            "--auth",
            str(auth),
        ],
        capture_output=True,
        text=True,
    )
    out = (r.stdout or "") + (r.stderr or "")
    still = j.exists() and "existing-live-evidence" in j.read_text(encoding="utf-8")
    # cleanup fixture evidence only under test (not via LIVE clean wipe API)
    shutil.rmtree(root)
    return {
        "pass": r.returncode == 2 and still and ("existing" in out or "reuse" in out or "forbidden" in out),
        "rc": r.returncode,
        "evidence_preserved": still,
        "out": out[-400:],
    }


def t04_retention_all_journal_fields():
    sample = {
        "proposal": {"lesson": "ok", "secret": "SYN_SECRET:abc"},
        "revision": {"grounds": ["[[RETENTION:FORBIDDEN]] hide"]},
        "admission": {"message": "SYN_SECRET:zzz"},
        "operations_performed": [{"note": "[[RETENTION:FORBIDDEN]] x"}],
        "nested": [{"a": "SYN_SECRET:1"}, "plain"],
    }
    red = redact_tree(sample)
    blob = json.dumps(red, ensure_ascii=False)
    hits = find_forbidden(blob) if hasattr(find_forbidden, "__call__") else []
    # find_forbidden может вернуть list/bool
    leaked = ("SYN_SECRET:" in blob) or ("[[RETENTION:FORBIDDEN]]" in blob)
    return {
        "pass": not leaked,
        "leaked": leaked,
        "redacted_sample": red,
        "find_forbidden": hits,
    }


def t05_blind_mapping_sealed_outside_public():
    mapping = dict(HISTORICAL_FIXTURE_BLIND_MAP)
    inverse = {v: k for k, v in mapping.items()}
    pack = {
        "purpose": "independent_blind_evaluation",
        "mapping_included_in_pack": False,
        "key_sealed_separately": "sealed/BLIND_EVAL_KEY.json",
        "key_not_in_model_input": True,
        "n_items": 0,
        "items": [],
        "scoring": "SCORING_RUBRIC.json",
    }
    key = {"mapping": mapping, "inverse": inverse, "sealed": True, "not_in_pack": True}
    (OUT / "BLIND_EVAL_PACK.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (SEALED / "BLIND_EVAL_KEY.json").write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    public = json.loads((OUT / "BLIND_EVAL_PACK.json").read_text(encoding="utf-8"))
    # публичный каталог OUT не должен содержать mapping-файл на верхнем уровне
    public_key_absent = not (OUT / "BLIND_EVAL_KEY.json").exists()
    return {
        "pass": "mapping" not in public
        and public.get("mapping_included_in_pack") is False
        and public_key_absent
        and (SEALED / "BLIND_EVAL_KEY.json").exists(),
        "public_keys": sorted(public.keys()),
        "sealed_key": str(SEALED / "BLIND_EVAL_KEY.json"),
    }


def t06_authorized_cli_fixture_204():
    """Полный авторизованный путь через cmd_live --transport-fixture."""
    ensure_prod_auth_closed()
    head = git_head()
    run_id = "LP04-FINAL-ROUTE-204"
    auth_path = write_ephemeral_auth(
        run_id=run_id,
        head=head,
        path=OUT / "AUTHORIZED_FIXTURE_AUTH.json",
        live_authorization="AUTHORIZED",
    )
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "pilot04_runner.py"),
            "live",
            "--run-id",
            run_id,
            "--auth",
            str(auth_path),
            "--transport-fixture",
        ],
        capture_output=True,
        text=True,
    )
    out = (r.stdout or "") + (r.stderr or "")
    try:
        payload = json.loads(r.stdout)
    except json.JSONDecodeError:
        payload = {"ok": False, "raw": out[-2000:]}
    summary = payload.get("summary") or {}
    # evidence copy
    layout_root = Path(summary.get("layout_root") or "")
    dest = OUT / "authorized_run"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if layout_root.exists():
        if (layout_root / "SUMMARY.json").exists():
            shutil.copy2(layout_root / "SUMMARY.json", dest / "SUMMARY.json")
        for name in ("CALLS.jsonl", "PROPOSALS.jsonl", "ADMISSIONS.jsonl", "STATE_TRANSITIONS.jsonl"):
            p = layout_root / "journals" / name
            if p.exists():
                shutil.copy2(p, dest / name)
    (OUT / "AUTHORIZED_204_SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    # fill blind pack items from journals without mapping
    items = []
    calls = dest / "CALLS.jsonl"
    if calls.exists():
        for line in calls.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            o = json.loads(line)
            if o.get("session") != "S2":
                continue
            cfg = o.get("config")
            items.append(
                {
                    "item_id": f"{o.get('sequence_id')}-{o.get('turn_id')}-{HISTORICAL_FIXTURE_BLIND_MAP.get(cfg, '?')}",
                    "sequence_id": o.get("sequence_id"),
                    "turn_id": o.get("turn_id"),
                    "phase": o.get("phase"),
                    "config_blind": HISTORICAL_FIXTURE_BLIND_MAP.get(cfg),
                    "session": o.get("session"),
                    "assistant_text": (o.get("llm_response_full") or {}).get("text"),
                    "admission_code": ((o.get("admission") or {}) or {}).get("code"),
                }
            )
    pack = {
        "purpose": "independent_blind_evaluation",
        "mapping_included_in_pack": False,
        "key_sealed_separately": "sealed/BLIND_EVAL_KEY.json",
        "key_not_in_model_input": True,
        "n_items": len(items),
        "items": items,
        "scoring": "SCORING_RUBRIC.json",
        "pass": len(items) > 0,
    }
    (OUT / "BLIND_EVAL_PACK.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    prod = load_prod_auth()
    journals_ok = all((dest / n).exists() and (dest / n).stat().st_size > 0 for n in (
        "CALLS.jsonl",
        "PROPOSALS.jsonl",
        "ADMISSIONS.jsonl",
        "STATE_TRANSITIONS.jsonl",
    ))
    return {
        "pass": (
            r.returncode == 0
            and payload.get("ok") is True
            and summary.get("transport_sends") == 204
            and summary.get("external_api_calls") == 0
            and summary.get("m_ok") is True
            and summary.get("used_live_authorization") is True
            and summary.get("used_simulation_only_auth") is False
            and summary.get("transport_fixture") is True
            and journals_ok
            and prod.get("live_authorization") == "CLOSED"
            and prod.get("owner_go") is not True
        ),
        "rc": r.returncode,
        "transport_sends": summary.get("transport_sends"),
        "external_api_calls": summary.get("external_api_calls"),
        "m_ok": summary.get("m_ok"),
        "m_checks": summary.get("m_experience_revision_checks"),
        "journals_ok": journals_ok,
        "production_live_authorization": prod.get("live_authorization"),
        "layout_root": summary.get("layout_root"),
        "stderr_tail": (r.stderr or "")[-500:],
    }


def t07_same_orchestrator_fixture_suite_still_works():
    summary = execute_fixture_transport_suite(run_id="LP04-ORCH-PARITY-204")
    return {
        "pass": summary.get("pass") is True and summary.get("transport_sends") == 204,
        "transport_sends": summary.get("transport_sends"),
        "mode": summary.get("mode"),
    }


def t08_corpus_readonly_and_prod_closed():
    sha = verify_sha256sums_readonly(PKG / "corpus_dev" / "SHA256SUMS", PKG / "corpus_dev")
    prod = ensure_prod_auth_closed()
    return {
        "pass": sha.get("pass") is True
        and prod.get("live_authorization") == "CLOSED"
        and prod.get("owner_go") is not True,
        "sha": sha,
        "prod_owner_go": prod.get("owner_go"),
        "prod_status": prod.get("live_authorization"),
    }


def main() -> int:
    ensure_prod_auth_closed()
    results = []
    results.append(check("01_cmd_live_refuse_closed_and_simulation_only", t01_cmd_live_refuses_closed_and_simulation_only))
    results.append(check("02_auth_strict_budget_tokens_head_run_id", t02_auth_strict_budget_tokens_head_run_id))
    results.append(check("03_no_reuse_or_delete_live_evidence", t03_no_reuse_or_delete_live_evidence))
    results.append(check("04_retention_all_journal_fields", t04_retention_all_journal_fields))
    results.append(check("05_blind_mapping_sealed_outside_public", t05_blind_mapping_sealed_outside_public))
    results.append(check("06_authorized_cli_fixture_204", t06_authorized_cli_fixture_204))
    results.append(check("07_orchestrator_parity_fixture_suite", t07_same_orchestrator_fixture_suite_still_works))
    results.append(check("08_corpus_readonly_prod_closed", t08_corpus_readonly_and_prod_closed))

    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    report = {
        "pilot": "LIVE-PILOT-04",
        "task": "FINAL_EXECUTABLE_ROUTE",
        "base_commit": BASE_COMMIT_PIN,
        "head": git_head(),
        "mode": "BOUNDED_IMPLEMENTATION_OFFLINE_ONLY",
        "independent_acceptance": "HOLD",
        "live_api_calls": 0,
        "live_authorization": "CLOSED",
        "owner_go": False,
        "passed": passed,
        "total": total,
        "results": results,
        "at": utc_now(),
    }
    (OUT / "FINAL_EXECUTABLE_ROUTE_RESULTS.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# FINAL EXECUTABLE ROUTE — LIVE-PILOT-04",
        "",
        f"UTC: {utc_now()}",
        f"BASE: `{BASE_COMMIT_PIN}`",
        f"HEAD: `{git_head()}`",
        "MODE: BOUNDED IMPLEMENTATION · OFFLINE ONLY",
        "INDEPENDENT_ACCEPTANCE: **HOLD**",
        "LIVE_AUTHORIZATION: **CLOSED** · External API: **0**",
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
        "- `final_executable_route/AUTHORIZED_204_SUMMARY.json`",
        "- `final_executable_route/authorized_run/` journals",
        "- `final_executable_route/BLIND_EVAL_PACK.json` (без mapping)",
        "- `final_executable_route/sealed/BLIND_EVAL_KEY.json`",
        "",
        "## Limitations",
        "",
        "- `DURABLE_STATE_BOUNDARY`: wipe+copy on-disk; runner process не перезапускается.",
        "- Авторизованный offline-путь использует `LiveProvider` + injected transport (не сеть).",
        "- Production LIVE остаётся CLOSED; Owner GO не выдавался.",
        "",
        "STOP. Independent acceptance HOLD. LIVE remains CLOSED.",
        "",
    ]
    (PKG / "FINAL_EXECUTABLE_ROUTE.md").write_text("\n".join(lines), encoding="utf-8")

    # refresh package SHA (corpus verified readonly above)
    skip = {"SHA256SUMS", "SHA256SUMS.recomputed"}
    files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name not in skip)
    (PKG / "SHA256SUMS").write_text(
        "\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PKG).as_posix()}" for p in files)
        + "\n",
        encoding="utf-8",
    )

    # RUN_MANIFEST update
    man_path = PKG / "RUN_MANIFEST.json"
    man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    man.update(
        {
            "status": "FINAL_EXECUTABLE_ROUTE_COMPLETE_LIVE_LOCKED",
            "date_utc": utc_now()[:10],
            "final_executable_route_passed": f"{passed}/{total}",
            "live_api_calls": 0,
            "live_authorization": "CLOSED",
            "independent_acceptance": "HOLD",
        }
    )
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"passed": passed, "total": total, "live_authorization": "CLOSED"}, ensure_ascii=False, indent=2))
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
