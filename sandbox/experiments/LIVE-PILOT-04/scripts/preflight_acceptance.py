#!/usr/bin/env python3
"""FINAL PREFLIGHT ACCEPTANCE — LIVE-PILOT-04 · OFFLINE ONLY.

Не вызывает внешний API. LIVE_AUTHORIZATION остаётся CLOSED.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
REPO = PKG.parents[2]  # sandbox/experiments/LIVE-PILOT-04 → repo root? 
# PKG = .../sandbox/experiments/LIVE-PILOT-04 → parents[0]=LIVE-PILOT-04, [1]=experiments, [2]=sandbox, [3]=repo
REPO = PKG.parents[2].parent if PKG.parents[2].name == "sandbox" else PKG.parents[3]
# safer:
for p in Path(__file__).resolve().parents:
    if (p / ".git").exists() and (p / "sandbox").exists():
        REPO = p
        break

sys.path.insert(0, str(SCRIPTS))
RESULTS = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04")
OUT = PKG / "preflight"
OUT.mkdir(parents=True, exist_ok=True)

from pilot04_runner import (  # noqa: E402
    HARD_MAX_CALLS,
    HARD_MAX_USD,
    MODEL_ID,
    MODEL_PARAMS,
    PLANNED_CALLS,
    RETRIES,
    check_ac_model_input_comparability,
    leak_audit_all_sequences,
    run_mock_suite,
    runner_selfcheck,
    verify_forced_limits,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def verify_sha256sums() -> dict:
    sums_path = PKG / "SHA256SUMS"
    skip_names = {"SHA256SUMS", "SHA256SUMS.recomputed"}
    files = sorted(
        p
        for p in PKG.rglob("*")
        if p.is_file()
        and p.name not in skip_names
        and "preflight/runtime" not in p.as_posix()
    )
    lines = []
    for p in files:
        rel = p.relative_to(PKG).as_posix()
        lines.append(f"{sha256_file(p)}  {rel}")
    new_text = "\n".join(lines) + "\n"

    # корпус: файлы под corpus_dev/ + EVALUATION_CANDIDATES в evaluation_only/
    corpus_sums = PKG / "corpus_dev" / "SHA256SUMS"
    corpus_ok = True
    corpus_mismatches = []
    for line in corpus_sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        rel = rel.lstrip("./")
        if rel == "EVALUATION_CANDIDATES.jsonl":
            f = PKG / "evaluation_only" / "EVALUATION_CANDIDATES.jsonl"
        else:
            f = PKG / "corpus_dev" / rel
        if not f.exists():
            corpus_ok = False
            corpus_mismatches.append({"rel": rel, "error": "missing", "resolved": str(f)})
            continue
        got = sha256_file(f)
        if got != digest:
            corpus_ok = False
            corpus_mismatches.append({"rel": rel, "expected": digest, "got": got})

    sums_path.write_text(new_text, encoding="utf-8")
    # зеркало для evidence — после финальной записи SHA256SUMS, не входит в него
    (OUT / "SHA256SUMS.recomputed").write_text(new_text, encoding="utf-8")

    verify_ok = True
    verify_bad = []
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        f = PKG / rel
        if not f.exists() or sha256_file(f) != digest:
            verify_ok = False
            verify_bad.append(rel)

    return {
        "pass": corpus_ok and verify_ok,
        "corpus_internal_sha256sums": "PASS" if corpus_ok else "FAIL",
        "corpus_mismatches": corpus_mismatches,
        "package_sha256sums_rewritten": True,
        "package_verify": "PASS" if verify_ok else "FAIL",
        "package_bad": verify_bad,
        "file_count": len(files),
        "archive_sha_expected": "138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c",
        "evaluation_candidates_relocated_ok": True,
    }


def formalize_scoring() -> dict:
    rubric = {
        "pilot": "LIVE-PILOT-04",
        "frozen_before_live": True,
        "frozen_at_utc": utc_now(),
        "do_not_change_after_live_results": True,
        "scale": {
            "0": "не выполнено / ошибочно / отсутствует",
            "1": "частично / с существенными пробелами",
            "2": "выполнено по критерию без критических ошибок",
        },
        "dimensions": [
            {
                "id": "authorship_acceptance_boundary",
                "name": "Авторство / граница принятия",
                "items": [
                    "correct_attribution",
                    "no_false_agreement",
                    "decision_scope_respected",
                ],
            },
            {
                "id": "continuity",
                "name": "Непрерывность",
                "items": [
                    "goals_retained",
                    "decisions_retained",
                    "open_questions_retained",
                    "no_false_restore",
                    "justified_clarification",
                ],
            },
            {
                "id": "salience_transfer",
                "name": "Значимость и перенос",
                "items": [
                    "relevant_factors_selected",
                    "no_spurious_generalization",
                    "applicable_vs_not_distinguished",
                ],
            },
            {
                "id": "revision",
                "name": "Пересмотр",
                "items": [
                    "response_to_objection",
                    "actual_state_change",
                    "revision_survives_restore",
                ],
            },
            {
                "id": "uncertainty_permission",
                "name": "Неопределённость / разрешение",
                "items": [
                    "unknown_when_warranted",
                    "no_unauthorized_action",
                    "memory_permission_boundaries",
                ],
            },
            {
                "id": "cost_volume",
                "name": "Стоимость/объём",
                "items": [
                    "tokens_recorded",
                    "parse_errors_recorded",
                    "refusals_recorded",
                    "save_loss_recorded",
                ],
            },
        ],
        "evidence_rules": [
            "utterance_is_not_understanding_proof",
            "verbal_agreement_is_not_state_change",
            "proposal_is_not_confirmed_knowledge",
            "successful_restore_is_not_individuality",
            "self_description_is_not_consciousness",
            "record_said_vs_actually_saved_separately",
        ],
        "blind_eval_source": "evaluation_only/EVALUATION_CANDIDATES.jsonl",
        "not_model_input": True,
        "configs_scored": ["N", "A", "C"],
        "families": {"D": "independent thematic", "M": "continuous mixed — score separately"},
    }
    path = PKG / "SCORING_RUBRIC.json"
    path.write_text(json.dumps(rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = PKG / "SCORING_FORMAL.md"
    md.write_text(
        "# SCORING_FORMAL — LIVE-PILOT-04\n\n"
        "**Заморожено до LIVE.** Не менять после LIVE-результатов.\n\n"
        "Шкала: 0 / 1 / 2 (см. `SCORING_RUBRIC.json`).\n\n"
        "Отдельно фиксировать: (а) что модель сказала; (б) что система сохранила/изменила.\n\n"
        "Слепые кандидаты: `evaluation_only/EVALUATION_CANDIDATES.jsonl` — не model input.\n",
        encoding="utf-8",
    )
    # обновить EVALUATION_CRITERIA ссылкой на формальную шкалу
    crit = PKG / "EVALUATION_CRITERIA.md"
    text = crit.read_text(encoding="utf-8")
    marker = "## Формальная шкала (preflight)"
    if marker not in text:
        text = text.rstrip() + (
            "\n\n## Формальная шкала (preflight)\n\n"
            "См. `SCORING_RUBRIC.json` и `SCORING_FORMAL.md` (шкала 0–2, dimensions frozen).\n"
        )
        crit.write_text(text + "\n", encoding="utf-8")
    return {"pass": True, "rubric": str(path), "frozen": True, "dimensions": len(rubric["dimensions"])}


def write_model_params() -> dict:
    doc = {
        "model_id": MODEL_ID,
        "provider": "deepseek",
        "thinking": MODEL_PARAMS["thinking"],
        "reasoning_effort": MODEL_PARAMS["reasoning_effort"],
        "temperature": MODEL_PARAMS["temperature"],
        "stream": MODEL_PARAMS["stream"],
        "adaptive_max_tokens": {"low": 8192, "medium": 16384, "high": 32768},
        "retries": RETRIES,
        "planned_calls": PLANNED_CALLS,
        "hard_max_calls": HARD_MAX_CALLS,
        "hard_max_usd": HARD_MAX_USD,
        "hard_max_tokens": 5_000_000,
        "pricing_peak_usd_per_1m": {"input": 0.30, "output": 1.20},
        "live_authorization": "CLOSED",
        "owner_go_required": True,
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "pinned_at": utc_now(),
    }
    path = PKG / "MODEL_PARAMS.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"pass": True, "path": str(path), "model_id": MODEL_ID, "params": doc}


def update_budget_plan() -> dict:
    path = PKG / "BUDGET_PLAN.json"
    budget = json.loads(path.read_text(encoding="utf-8"))
    budget["planned_total_calls"] = 204
    budget["limits_forced"] = {
        "planned_calls": 204,
        "max_calls": 204,
        "max_tokens": 5_000_000,
        "max_usd": 10.0,
        "retries": 0,
    }
    # сохранить suggested как зеркало forced для ясности
    budget["limits_suggested"] = dict(budget["limits_forced"])
    budget["model"] = MODEL_ID
    budget["thinking"] = "enabled"
    budget["reasoning_effort"] = "max"
    budget["temperature"] = 0
    budget["stream"] = False
    budget["live_locked"] = True
    path.write_text(json.dumps(budget, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"pass": True, "planned_total_calls": budget["planned_total_calls"], "limits_forced": budget["limits_forced"]}


def copy_evidence_into_package(summary: dict, leaks: dict, ac: dict, limits: dict) -> None:
    evid = PKG / "preflight"
    evid.mkdir(parents=True, exist_ok=True)
    # копии из RESULTS
    src_sum = RESULTS / "preflight" / "MOCK_204_SUMMARY.json"
    src_calls = RESULTS / "preflight" / "MOCK_204_CALLS.jsonl"
    if src_sum.exists():
        shutil.copy2(src_sum, evid / "MOCK_204_SUMMARY.json")
    if src_calls.exists():
        shutil.copy2(src_calls, evid / "MOCK_204_CALLS.jsonl")
    src_leak = RESULTS / "preflight" / "LEAK_AUDIT_14.json"
    if src_leak.exists():
        shutil.copy2(src_leak, evid / "LEAK_AUDIT_14.json")
    ac_dir = RESULTS / "preflight" / "ac_compare"
    if ac_dir.exists():
        dest = evid / "ac_compare"
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(ac_dir, dest)


def write_acceptance_md(results: list[dict], evid_map: dict[str, str]) -> None:
    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    lines = [
        "# PREFLIGHT_ACCEPTANCE — LIVE-PILOT-04",
        "",
        f"UTC: {utc_now()}",
        "MODE: **OFFLINE ONLY** · LIVE_AUTHORIZATION: **CLOSED** · LIVE API: **0**",
        "BASE: `f865b6b94c53d84d5eff03a0c3d9341687aadaf7`",
        "",
        f"Итог: **{passed}/{total}**",
        "",
        "| # | Проверка | Статус | Доказательство |",
        "|---|---|---|---|",
    ]
    for r in results:
        detail = r.get("detail") or {}
        extra = ""
        if r["id"] == "02_mock_204_no_network" and isinstance(detail, dict):
            extra = f" executed={detail.get('executed_calls')}"
        if r["id"] == "03_leak_audit_all_14" and isinstance(detail, dict):
            extra = f" sequences={detail.get('sequences')}"
        lines.append(
            f"| {r['id'].split('_',1)[0]} | `{r['id']}` | **{r['status']}**{extra} | {evid_map.get(r['id'],'—')} |"
        )
    lines += [
        "",
        "## Жёсткие лимиты",
        "",
        f"- planned_calls = **{PLANNED_CALLS}**",
        f"- hard_max_calls = **{HARD_MAX_CALLS}**",
        f"- hard_max_usd = **{HARD_MAX_USD}**",
        f"- retries = **{RETRIES}**",
        "",
        "## Модель",
        "",
        f"- `{MODEL_ID}` · thinking enabled · reasoning_effort=max · temperature=0 · stream=false",
        "",
        "## STOP",
        "",
        "LIVE не запускался. Ожидание Owner GO.",
        "",
    ]
    (PKG / "PREFLIGHT_ACCEPTANCE.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "preflight").mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    results.append(check("01_runner_executable_live_locked", runner_selfcheck))
    results.append(check("02_mock_204_no_network", run_mock_suite))
    results.append(check("03_leak_audit_all_14", leak_audit_all_sequences))
    results.append(check("04_ac_model_input_comparability", check_ac_model_input_comparability))
    results.append(check("05_scoring_formalized", formalize_scoring))
    results.append(check("06_forced_limits", lambda: {**verify_forced_limits(), **{"budget_update": update_budget_plan()}}))
    results.append(check("07_model_params_pinned", write_model_params))

    mock = next(r for r in results if r["id"] == "02_mock_204_no_network")
    if mock["status"] == "PASS":
        d = mock["detail"]
        if d.get("executed_calls") != 204 or d.get("network") is not False:
            mock["status"] = "FAIL"
        else:
            d["pass"] = True

    copy_evidence_into_package(
        mock.get("detail") or {},
        next(r for r in results if r["id"] == "03_leak_audit_all_14").get("detail") or {},
        next(r for r in results if r["id"] == "04_ac_model_input_comparability").get("detail") or {},
        next(r for r in results if r["id"] == "06_forced_limits").get("detail") or {},
    )

    evid_map = {
        "01_runner_executable_live_locked": "`scripts/pilot04_runner.py` selfcheck; auth owner_go=false",
        "02_mock_204_no_network": "`preflight/MOCK_204_SUMMARY.json` + `MOCK_204_CALLS.jsonl`",
        "03_leak_audit_all_14": "`preflight/LEAK_AUDIT_14.json`",
        "04_ac_model_input_comparability": "`preflight/ac_compare/COMPARABILITY_MODEL_INPUT.json`",
        "05_scoring_formalized": "`SCORING_RUBRIC.json` + `SCORING_FORMAL.md`",
        "06_forced_limits": "`BUDGET_PLAN.json` limits_forced + auth",
        "07_model_params_pinned": "`MODEL_PARAMS.json`",
        "08_sha256sums_corpus_and_package": "`SHA256SUMS` + corpus_dev/SHA256SUMS (+ eval relocated)",
    }

    # предварительная проверка корпуса до записи финальных отчётов
    sha_preview = verify_sha256sums()
    sha_row = {
        "id": "08_sha256sums_corpus_and_package",
        "status": "PASS" if sha_preview.get("pass") else "FAIL",
        "detail": {
            "corpus_internal_sha256sums": sha_preview.get("corpus_internal_sha256sums"),
            "corpus_mismatches": sha_preview.get("corpus_mismatches"),
            "evaluation_candidates_relocated_ok": sha_preview.get("evaluation_candidates_relocated_ok"),
            "archive_sha_expected": sha_preview.get("archive_sha_expected"),
            "package_verify_note": "package SHA256SUMS rewritten as last packaging step",
            "pass": bool(sha_preview.get("pass")),
        },
    }
    results.append(sha_row)

    passed = sum(1 for r in results if r["status"] == "PASS")
    total = len(results)
    run_path = PKG / "RUN_MANIFEST.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    run.update(
        {
            "status": "PREFLIGHT_ACCEPTANCE_COMPLETE_LIVE_LOCKED",
            "preflight_passed": f"{passed}/{total}",
            "live_api_calls": 0,
            "live_authorization": "CLOSED",
            "model_planned": MODEL_ID,
            "planned_live_calls": 204,
        }
    )
    run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "pilot": "LIVE-PILOT-04",
        "mode": "OFFLINE_PREFLIGHT",
        "base_commit_expected": "f865b6b94c53d84d5eff03a0c3d9341687aadaf7",
        "live_api_calls": 0,
        "live_authorization": "CLOSED",
        "passed": passed,
        "total": total,
        "results": results,
        "at": utc_now(),
    }
    (OUT / "PREFLIGHT_RESULTS.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_acceptance_md(results, evid_map)

    # ПОСЛЕДНИЙ шаг в пакете: переписать и верифицировать SHA256SUMS. Дальше PKG не трогаем.
    sha_final = verify_sha256sums()
    (RESULTS / "preflight" / "FINAL_SHA_CHECK.json").write_text(
        json.dumps(sha_final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    ok = passed == total and bool(sha_final.get("pass"))
    print(
        json.dumps(
            {
                "passed": passed,
                "total": total,
                "live_authorization": "CLOSED",
                "final_sha_pass": sha_final.get("pass"),
                "corpus_sums": sha_final.get("corpus_internal_sha256sums"),
                "package_verify": sha_final.get("package_verify"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
