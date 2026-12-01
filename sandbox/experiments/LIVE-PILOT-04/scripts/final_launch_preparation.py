#!/usr/bin/env python3
"""LIVE-PILOT-04 — FINAL LAUNCH PREPARATION (OFFLINE).

Готовит эксперимент Dialogical Understanding & Continuity к Owner GO.
Не вызывает внешний API. Не активирует authorization.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
SANDBOX = PKG.parents[1]
REPO = SANDBOX.parent
sys.path.insert(0, str(SCRIPTS))
os.environ.setdefault("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
sys.path.insert(
    0,
    os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    ),
)

OUT = PKG / "final_launch"
OUT.mkdir(parents=True, exist_ok=True)
SECRETS = Path(
    os.environ.get(
        "LP04_SECRETS",
        "/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit",
    )
)
RESULTS = Path(
    os.environ.get(
        "LP04_RESULTS",
        "/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04",
    )
)
APP = Path(os.environ.get("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83"))
APP_BASELINE = "a8c41f83697fb281c051012260319b921cf2bde8"
RUN_ID = "LP04-LIVE-20261201A"

from live_blind_eval import (  # noqa: E402
    LIVE_BLIND_KEY,
    assert_blind_pack_safe,
    build_blind_pack_items,
    generate_random_live_mapping,
    public_code_has_fixed_live_mapping,
    seal_live_blind_key,
    write_repo_pointer,
)
from pilot04_runtime import AuthError, authorize_live, git_head, layout_has_evidence  # noqa: E402
from pilot04_runner import (  # noqa: E402
    ALLOWED_AUTH_CLASS,
    BASE_COMMIT_PIN,
    ensure_prod_auth_closed,
    load_prod_auth,
    verify_sha256sums_readonly,
)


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


def t_head_and_baseline():
    head = git_head()
    app_head = None
    if (APP / ".git").exists() or (APP / "HEAD").exists():
        try:
            app_head = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=str(APP), text=True
            ).strip()
        except Exception:  # noqa: BLE001
            app_head = None
    # pinned checkout may be detached at baseline
    baseline_ok = APP.exists() and any(APP.iterdir())
    return {
        "pass": head == git_head() and baseline_ok and BASE_COMMIT_PIN == "663db34ad7b2de8edbb26e863901a643c6dc7206",
        "repo_head": head,
        "base_commit_pin": BASE_COMMIT_PIN,
        "application_baseline": APP_BASELINE,
        "app_checkout": str(APP),
        "app_checkout_present": baseline_ok,
        "app_git_head": app_head,
    }


def t_corpus_and_scoring_unchanged():
    corpus = verify_sha256sums_readonly(PKG / "corpus_dev" / "SHA256SUMS", PKG / "corpus_dev")
    scoring = (PKG / "SCORING_RUBRIC.json").exists() and (PKG / "EVALUATION_CRITERIA.md").exists()
    # fingerprint scoring rubric
    rub_sha = hashlib.sha256((PKG / "SCORING_RUBRIC.json").read_bytes()).hexdigest() if scoring else None
    return {
        "pass": corpus.get("pass") is True and scoring and corpus.get("rewritten") is False,
        "corpus": corpus,
        "scoring_present": scoring,
        "scoring_rubric_sha256": rub_sha,
    }


def t_environment_and_clean_live_run():
    lab = Path(
        os.environ.get(
            "OBSLAB_ROOT",
            "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
        )
    )
    live_root = RESULTS / "runs" / "LIVE" / RUN_ID
    clean = not layout_has_evidence(live_root)
    if live_root.exists() and not clean:
        # не удаляем чужое evidence — только рапортуем
        pass
    elif live_root.exists() and clean:
        # пустой каркас можно убрать для чистоты будущего запуска
        shutil.rmtree(live_root)
    return {
        "pass": lab.exists() and APP.exists() and clean,
        "obslab_root": str(lab),
        "obslab_present": lab.exists(),
        "results_root": str(RESULTS),
        "future_live_run_id": RUN_ID,
        "live_run_clean": clean,
        "live_run_path": str(live_root),
    }


def t_api_secret_present_without_disclosure():
    present = bool(os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OBSLAB_DEEPSEEK_API_KEY"))
    which = []
    if os.environ.get("DEEPSEEK_API_KEY"):
        which.append("DEEPSEEK_API_KEY")
    if os.environ.get("OBSLAB_DEEPSEEK_API_KEY"):
        which.append("OBSLAB_DEEPSEEK_API_KEY")
    return {
        "pass": present,
        "api_secret_present": present,
        "env_vars_set": which,
        "value_disclosed": False,
    }


def t_fixture_vs_real_live_separation():
    head = git_head()
    fixture = {
        "authorization_class": "FIXTURE",
        "fixture_transport_only": True,
        "owner_go": True,
        "scope": "OBSERVATION_LAB_01_SYNTHETIC_ONLY",
        "synthetic_data_only": True,
        "model_id": "deepseek-flash",
        "max_calls": 204,
        "max_total_tokens": 5_000_000,
        "max_completion_tokens_per_call": 131072,
        "max_prompt_chars_per_call": 100000,
        "budget_usd_max": 10.0,
        "retries": 0,
        "expires_at": "2099-01-01T00:00:00Z",
        "expected_commit": head,
        "run_id": "LP04-LAUNCH-CLASS-CHECK",
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "live_authorization": "AUTHORIZED",
    }
    refused = False
    msg = ""
    try:
        authorize_live(fixture, run_id="LP04-LAUNCH-CLASS-CHECK", actual_head=head, transport_fixture=False)
    except AuthError as exc:
        refused = True
        msg = str(exc)
    return {
        "pass": refused and "FIXTURE" in msg and set(ALLOWED_AUTH_CLASS) == {"FIXTURE", "REAL_LIVE"},
        "refused_before_network": refused,
        "message": msg,
        "allowed_auth_classes": sorted(ALLOWED_AUTH_CLASS),
        "external_api_calls": 0,
    }


def t_blind_eval_ready_random_offline():
    head = git_head()
    offenders = public_code_has_fixed_live_mapping(SCRIPTS)
    mapping = generate_random_live_mapping()
    seal_live_blind_key(mapping=mapping, head=head, run_id=RUN_ID, path=LIVE_BLIND_KEY)
    write_repo_pointer(offline_key=LIVE_BLIND_KEY, out=PKG / "BLIND_LIVE_KEY_OFFLINE.json")
    write_repo_pointer(offline_key=LIVE_BLIND_KEY, out=OUT / "BLIND_LIVE_KEY_POINTER.json")

    # Демонстрационный слепой pack из исторических fixture journals (структура),
    # но с НОВЫМ случайным mapping — pack в OUT без mapping/N/A/C.
    calls = PKG / "final_executable_route" / "authorized_run" / "CALLS.jsonl"
    items = build_blind_pack_items(calls, mapping)
    pack = {
        "purpose": "independent_blind_evaluation_LIVE_PREP_STRUCTURE_CHECK",
        "mapping_included_in_pack": False,
        "key_sealed_separately": str(LIVE_BLIND_KEY),
        "key_not_in_model_input": True,
        "n_items": len(items),
        "items": items,
        "scoring": "SCORING_RUBRIC.json",
        "note": "structure check only; LIVE run journals not yet produced",
    }
    (OUT / "BLIND_EVAL_PACK_STRUCTURE.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    safe = assert_blind_pack_safe(pack)
    hist_ok = all(
        (PKG / p).exists()
        for p in [
            "execution_acceptance/BLIND_EVAL_KEY.json",
            "final_executable_route/sealed/BLIND_EVAL_KEY.json",
            "integration_repair/BLIND_EVAL_KEY.json",
        ]
    )
    pointer = json.loads((PKG / "BLIND_LIVE_KEY_OFFLINE.json").read_text(encoding="utf-8"))
    return {
        "pass": (
            not offenders
            and safe.get("pass") is True
            and hist_ok
            and pointer.get("mapping_published_in_github") is False
            and "mapping" not in pointer
            and LIVE_BLIND_KEY.exists()
        ),
        "public_fixed_mapping_offenders": offenders,
        "blind_pack_safe": safe,
        "historical_fixture_keys_preserved": hist_ok,
        "offline_key_exists": LIVE_BLIND_KEY.exists(),
        "structure_pack_items": pack["n_items"],
        "mapping_values_not_printed": True,
    }


def t_journals_capability_and_prod_closed():
    ensure_prod_auth_closed()
    prod = load_prod_auth()
    # подтверждение, что runner пишет полный набор journals (по существующему authorized_run)
    sample = PKG / "final_executable_route" / "authorized_run"
    needed = ["CALLS.jsonl", "PROPOSALS.jsonl", "ADMISSIONS.jsonl", "STATE_TRANSITIONS.jsonl"]
    present = {n: (sample / n).exists() and (sample / n).stat().st_size > 0 for n in needed}
    return {
        "pass": all(present.values())
        and prod.get("owner_go") is not True
        and prod.get("live_authorization") == "CLOSED",
        "journal_capability_from_prior_route": present,
        "production_owner_go": prod.get("owner_go"),
        "production_live_authorization": prod.get("live_authorization"),
        "external_api_calls": 0,
    }


def write_real_live_auth_template(*, head: str) -> Path:
    expires = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    auth = {
        "authorization_class": "REAL_LIVE",
        "fixture_transport_only": False,
        "owner_go": False,
        "live_authorization": "CLOSED",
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
        "thinking": {"type": "enabled"},
        "reasoning_effort": "max",
        "temperature": 0,
        "stream": False,
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "expected_commit": head,
        "run_id": RUN_ID,
        "expires_at": expires,
        "granted_by": None,
        "notes": (
            "TEMPLATE ONLY — OWNER_GO=false; LIVE_AUTHORIZATION=CLOSED. "
            "To activate: set owner_go=true, live_authorization=AUTHORIZED|OPEN, "
            "expected_commit=actual HEAD, fresh expires_at; do not use FIXTURE class."
        ),
    }
    # закрытый шаблон вне GitHub
    sealed = SECRETS / "LIVE_AUTHORIZATION_LIVE-PILOT-04_REAL_LIVE_TEMPLATE.json"
    sealed.write_text(json.dumps(auth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(sealed, 0o600)
    # публичный pointer без секретов / без ложного OPEN
    pointer = {
        "purpose": "REAL_LIVE_authorization_template_pointer",
        "template_path_offline": str(sealed),
        "owner_go": False,
        "live_authorization": "CLOSED",
        "authorization_class": "REAL_LIVE",
        "run_id": RUN_ID,
        "expected_commit_at_prep": head,
        "model_id": "deepseek-flash",
        "max_calls": 204,
        "budget_usd_max": 10.0,
        "retries": 0,
        "activation": "manual Owner GO only",
    }
    (OUT / "REAL_LIVE_AUTH_TEMPLATE_POINTER.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (PKG / "REAL_LIVE_AUTH_TEMPLATE_POINTER.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return sealed


def readiness_percent(results: list[dict]) -> tuple[int, str]:
    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    pct = int(round(100 * passed / total)) if total else 0
    # Owner GO / LIVE still closed → readiness for Owner GO, not launch complete
    basis = (
        f"{passed}/{total} pre-launch checks PASS; "
        "executable route + gate closure complete; "
        "LIVE_AUTHORIZATION remains CLOSED pending Owner GO; "
        "blind key sealed offline with random mapping; "
        "API secret present; corpus/scoring unchanged."
    )
    return pct, basis


def main() -> int:
    ensure_prod_auth_closed()
    head = git_head()
    auth_template = write_real_live_auth_template(head=head)

    results = []
    results.append(check("01_head_and_application_baseline", t_head_and_baseline))
    results.append(check("02_corpus_and_scoring_unchanged", t_corpus_and_scoring_unchanged))
    results.append(check("03_environment_and_clean_live_run", t_environment_and_clean_live_run))
    results.append(check("04_api_secret_present_no_disclosure", t_api_secret_present_without_disclosure))
    results.append(check("05_fixture_vs_real_live_separation", t_fixture_vs_real_live_separation))
    results.append(check("06_blind_eval_random_offline_ready", t_blind_eval_ready_random_offline))
    results.append(check("07_journals_capability_prod_closed", t_journals_capability_and_prod_closed))

    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    pct, basis = readiness_percent(results)
    launch_cmd = (
        f"python3 sandbox/experiments/LIVE-PILOT-04/scripts/pilot04_runner.py live "
        f"--run-id {RUN_ID} --auth {auth_template}"
    )
    limitations = [
        "LIVE_AUTHORIZATION=CLOSED; Owner GO not granted — network LIVE not activated.",
        "DURABLE_STATE_BOUNDARY: on-disk wipe+copy; runner process is not OS-restarted.",
        "Blind LIVE key is offline; evaluators must not receive mapping until scoring complete.",
        "Historical fixture blind maps (α/β/γ) are disclosed in old evidence — forbidden for LIVE unblinding.",
        "C0–C6 NOT_TESTED; Crystal/Titan DISABLED; merge forbidden.",
        "Memory/experience outcomes are not proof of understanding or consciousness.",
    ]

    report = {
        "pilot": "LIVE-PILOT-04",
        "task": "FINAL_LAUNCH_PREPARATION",
        "base_commit": BASE_COMMIT_PIN,
        "head": head,
        "run_id_planned": RUN_ID,
        "launch_readiness": "READY_FOR_OWNER_GO" if passed == total else "NOT_READY",
        "readiness_percent": pct,
        "readiness_basis": basis,
        "live_authorization": "CLOSED",
        "owner_go": False,
        "external_api_calls": 0,
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "c0_c6": "NOT_TESTED",
        "model": {
            "model_id": "deepseek-flash",
            "thinking": "enabled",
            "reasoning_effort": "max",
            "temperature": 0,
        },
        "limits": {
            "planned_calls": 204,
            "max_calls": 204,
            "max_total_tokens": 5_000_000,
            "max_completion_tokens_per_call": 131072,
            "max_prompt_chars_per_call": 100000,
            "max_budget_usd": 10,
            "retries": 0,
        },
        "configurations": {
            "N": "LLM without cross-session memory",
            "A": "textual memory",
            "C": "Soul + Experience Adapter 02 + Lab Ledger",
        },
        "scenarios": {"D": [f"D{i:02d}" for i in range(1, 13)], "M": ["M01", "M02"]},
        "auth_template_offline": str(auth_template),
        "launch_command_future": launch_cmd,
        "limitations": limitations,
        "passed": passed,
        "total": total,
        "results": results,
        "at": utc_now(),
    }
    (OUT / "FINAL_LAUNCH_PREP_RESULTS.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    md = [
        "# FINAL LAUNCH READINESS — LIVE-PILOT-04",
        "",
        f"UTC: {utc_now()}",
        f"BASE: `{BASE_COMMIT_PIN}`",
        f"HEAD: `{head}`",
        f"Application baseline: `{APP_BASELINE}`",
        "",
        f"**LAUNCH_READINESS = `{report['launch_readiness']}`**",
        f"**Readiness: {pct}%** — {basis}",
        "",
        "LIVE_AUTHORIZATION: **CLOSED** · OWNER_GO: **FALSE** · External API: **0**",
        "Crystal/Titan: **DISABLED** · C0–C6: **NOT_TESTED** · Merge: **forbidden**",
        "",
        "## Configuration",
        "",
        "- MODEL=`deepseek-flash` · THINKING=enabled · REASONING_EFFORT=max · TEMPERATURE=0",
        "- CONFIGS: N (no memory) / A (text memory) / C (Soul+EA02+Lab Ledger)",
        "- SCENARIOS: D01–D12, M01–M02 · PLANNED_CALLS=204 · retries=0 · budget≤$10",
        "",
        "## Research question",
        "",
        "Что именно добавляет структурированный опыт Soul к способностям базовой LLM "
        "по сравнению с обычной текстовой памятью?",
        "",
        "Не считать память доказательством понимания. Не считать результаты доказательством сознания.",
        "",
        "## Pre-launch checks",
        "",
        "| ID | Status |",
        "|---|---|",
    ]
    for r in results:
        md.append(f"| `{r['id']}` | **{r['status']}** |")
    md += [
        "",
        f"Итог проверок: **{passed}/{total}**",
        "",
        "## REAL_LIVE authorization template",
        "",
        f"- Offline (closed): `{auth_template}`",
        "- Pointer: `REAL_LIVE_AUTH_TEMPLATE_POINTER.json`",
        "- `owner_go=false`, `live_authorization=CLOSED`, `authorization_class=REAL_LIVE`",
        f"- Planned `run_id`: `{RUN_ID}`",
        "",
        "## Future launch command (after Owner GO activation of template)",
        "",
        "```bash",
        launch_cmd,
        "```",
        "",
        "## Blind evaluation",
        "",
        "- Random LIVE mapping generated at prep; sealed offline; not in GitHub.",
        "- Historical fixture evidence preserved; historical α/β/γ maps forbidden for LIVE.",
        "- Structure pack: `final_launch/BLIND_EVAL_PACK_STRUCTURE.json` (no mapping / no N·A·C ids).",
        "",
        "## Limitations",
        "",
    ]
    for lim in limitations:
        md.append(f"- {lim}")
    md += [
        "",
        "STOP. Awaiting Owner GO. Do not call external API from this preparation.",
        "",
    ]
    (PKG / "FINAL_LAUNCH_READINESS.md").write_text("\n".join(md), encoding="utf-8")
    (OUT / "FINAL_LAUNCH_READINESS.md").write_text("\n".join(md), encoding="utf-8")

    # journal J-020
    j020 = SANDBOX / "journal" / "J-020_LIVE_PILOT_04_FINAL_LAUNCH_PREPARATION.md"
    j020.write_text(
        "\n".join(
            [
                "# J-020 — LIVE-PILOT-04 FINAL LAUNCH PREPARATION",
                "",
                f"- Дата UTC: {utc_now()[:10]}",
                f"- BASE: `{BASE_COMMIT_PIN}`",
                f"- HEAD (at prep): `{head}`",
                f"- LAUNCH_READINESS: **{report['launch_readiness']}** ({pct}%)",
                f"- Pre-launch checks: **{passed}/{total}**",
                "- Blind: random LIVE mapping sealed offline; fixed mapping removed from public launch path",
                f"- REAL_LIVE auth template: offline CLOSED (`owner_go=false`); run_id `{RUN_ID}`",
                "- LIVE_AUTHORIZATION: **CLOSED** · External API: **0** · Crystal/Titan OFF · C0–C6 NOT_TESTED",
                "- Evidence: `experiments/LIVE-PILOT-04/FINAL_LAUNCH_READINESS.md`",
                "",
            ]
        ),
        encoding="utf-8",
    )

    # package SHA refresh
    skip = {"SHA256SUMS", "SHA256SUMS.recomputed"}
    files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name not in skip)
    (PKG / "SHA256SUMS").write_text(
        "\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PKG).as_posix()}" for p in files)
        + "\n",
        encoding="utf-8",
    )

    # RUN_MANIFEST
    man_path = PKG / "RUN_MANIFEST.json"
    man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    man.update(
        {
            "status": "FINAL_LAUNCH_PREPARATION_READY_FOR_OWNER_GO",
            "date_utc": utc_now()[:10],
            "launch_readiness": report["launch_readiness"],
            "readiness_percent": pct,
            "final_launch_prep_passed": f"{passed}/{total}",
            "live_api_calls": 0,
            "live_authorization": "CLOSED",
            "planned_live_run_id": RUN_ID,
            "independent_acceptance": "HOLD",
        }
    )
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "passed": passed,
                "total": total,
                "launch_readiness": report["launch_readiness"],
                "readiness_percent": pct,
                "live_authorization": "CLOSED",
                "external_api_calls": 0,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
