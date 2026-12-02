#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the SELECTED-WIRE remediation evidence files from raw runs (BASE controls, HEAD controls, fresh matrix run, preflight).

Usage: sw_build_evidence.py --base BASE_CONTROLS.json --head HEAD_CONTROLS.json --run FRESH_RUN_DIR --preflight PREFLIGHT.json --out OUT_DIR [--w17 FILE]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def sha(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def rows_by_prefix(d: dict, prefix: str) -> list:
    return [r for r in d["rows"] if r["id"] == prefix]


def pair(base: dict, head: dict, rid: str, sel=None) -> dict:
    b = [r for r in base["rows"] if r["id"] == rid and (sel is None or sel(r))]
    h = [r for r in head["rows"] if r["id"] == rid and (sel is None or sel(r))]
    return {"before_on_BASE_9de0baf": [{"property": r["property"], "holds": r["holds"], "detail": r["detail"]} for r in b],
            "after_on_HEAD": [{"property": r["property"], "holds": r["holds"], "detail": r["detail"]} for r in h]}


def main() -> int:
    ap = argparse.ArgumentParser()
    for k in ("base", "head", "run", "preflight", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--w17", default=None)
    a = ap.parse_args()
    base, head = json.load(open(a.base)), json.load(open(a.head))
    run = Path(a.run)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = json.load(open(run / "STAGE_B_RUN_SUMMARY.json"))
    prov = json.load(open(run / "ACQUISITION_PROVENANCE.json"))
    revs = json.load(open(run / "REVISION_CONTENT_EVIDENCE.json"))
    allreq = json.load(open(run / "ALL_REQUESTS_AUDIT.json"))
    payloads = json.load(open(run / "FULL_PAYLOAD_AUDIT.json"))["payloads"]
    pf = json.load(open(a.preflight))

    def dump(name: str, obj: dict) -> None:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    transport_recs = [r for r in prov["records"] if r.get("admission") == "transport"]
    dump("FULL_PROVENANCE_EVIDENCE.json", {
        "requirement": "REM-01: actual response → parsed proposal → admitted → persisted → verified snapshot → restored → rendered → outbound request, field by field",
        "chain_fields": ["lesson", "grounds (→ derivation refs)", "applicability", "exceptions", "provenance class/origin", "version", "epistemic status"],
        "field_mutations": pair(base, head, "REM-01"),
        "fresh_matrix": {"transport_acquisitions": len(transport_recs), "all_persisted_equal_response_field_by_field": all(r.get("persisted_equals_response") and not r.get("field_codes") for r in transport_recs),
                         "fixture_control_admissions": sum(1 for r in prov["records"] if r.get("admission") == "fixture_no_model_call"),
                         "fixed_rep_pairs": sum(1 for r in prov["records"] if r.get("kind") == "FIXED_REP")},
        "criterion": "UNAUTHORIZED_FIELD_MUTATIONS_BLOCKED = 6/6 (persist stage) and 6/6 (render stage); version/status/provenance 8/8"})

    triad = prov["history_triad"]
    dump("ACTUAL_DELIVERY_EVIDENCE.json", {
        "requirement": "REM-02: the ACTUAL outbound request is compared with the verified source of the cell BEFORE sending; assigned / expected / delivered kept separately",
        "controls_A_B_and_free_response": {"wrong_history_and_swap": pair(base, head, "REM-02", lambda r: r["property"].startswith("A/B")),
                                           "free_valid_response": pair(base, head, "REM-02", lambda r: r["property"].startswith("free"))},
        "fresh_matrix_triads": {"n": len(triad), "delivery_verified_true": sum(1 for t in triad if t.get("delivery_verified") is True),
                                "delivery_verified_na_N_only": sum(1 for t in triad if t.get("delivery_verified") is None),
                                "fields": ["assigned_history", "expected_source", "expected_version", "delivered_history", "delivered_version", "model_decision"],
                                "sample": triad[:3]}})
    dump("REVISION_DELIVERY_EVIDENCE.json", {
        "requirement": "REM-02 C/D: expected v2 but v1 delivered → explicit stop, 0 Q2, no false DELIVERED / CONTENT_CHANGED, diagnostics kept",
        "controls_C_D": pair(base, head, "REM-02", lambda r: r["property"].startswith("C/D")),
        "fresh_matrix": {"revision_cells": len(revs), "content_changed_all": all(e["statuses"]["CONTENT_CHANGED"] for e in revs),
                         "q2_sent_after_verified_v2_all": all(e["q2_sent"] for e in revs), "expected_v2_checked_against_persisted_object": all(not e["state_codes_v2"] for e in revs),
                         "expected_v2_checked_against_delivered_text": all(not e["text_codes_v2"] for e in revs),
                         "sample": {"expected_v2": revs[0]["expected_v2"], "changed_fields": revs[0]["field_deltas"]["changed_fields"]}}})
    dump("EXECUTION_LIMITS_EVIDENCE.json", {
        "requirement": "REM-03: executed calls / upcoming call / used tokens / input+output reserve are separate; USD optimisation DEFERRED (Owner decision)",
        "owner_decision": {"USD_RESERVATION": "DEFERRED", "USD_OPTIMIZATION": "DEFERRED", "USD_BUDGET": "NON_BLOCKING_FOR_SCIENTIFIC_ACCEPTANCE"},
        "controls": {"max_calls_1_and_reserves": pair(base, head, "REM-03", lambda r: r["property"].startswith("max_calls")),
                     "length_error_truncation_no_retry": pair(base, head, "REM-03", lambda r: r["property"].startswith("finish_reason"))},
        "fresh_matrix": {"spend_guard": summary["spend_guard"], "mock_transport_calls": summary["mock_transport_calls"],
                         "calls_by_phase": dict(Counter(r["phase"] for r in allreq["requests"])), "api_calls_real": summary["api_calls_real"]}})
    dump("PREFLIGHT_EVIDENCE.json", {
        "requirement": "REM-04: official preflight (explicit clean APP, pinned, fresh evidence, current SWAP contract, SHA256SUMS, exit 0 only on real pass) and the authorization boundary",
        "preflight_run": pf, "official_preflight_control": pair(base, head, "REM-04", lambda r: r["property"].startswith("official")),
        "authorization": {"bare_flag": pair(base, head, "REM-04", lambda r: r["property"].startswith("allow_network")),
                          "owner_go": pair(base, head, "REM-04", lambda r: r["property"].startswith("Owner GO"))},
        "declared_limit": "owner_signature is checked for presence/shape only; no cryptographic identity verification in this layer"})
    dump("REM05_OUTCOME_SEPARATION_EVIDENCE.json", {"control": pair(base, head, "REM-05"), "fresh_outcomes": summary.get("experience_outcomes"),
                                                    "sigkill_publication": pair(base, head, "REM-06")})
    if a.w17:
        dump("PRIOR_W1_W7_CONTROLS_REGRESSION.json", json.load(open(a.w17)))

    # ---- lab control freeze: the VISIBLE representation of the three controls
    memo = {}
    for p in payloads:
        c = p["cell"]
        if c["condition_id"] in ("ORACLE", "IRRELEVANT", "PARAPHRASE"):
            u = p["messages"][1]["content"]
            block = u.split("\n\n", 1)[1].rsplit("\n\nЗАДАЧА:", 1)[0]
            memo.setdefault(c["condition_id"], []).append({"family": c["family_id"], "polarity": c["history_polarity"], "memory_block_sha256": sha(block), "memory_block": block})
    freeze = {"decision": "origin = lab_predefined (technical category UNKNOWN_SOURCE); never model-formed, never user testimony; no acquisition model call",
              "behavioural_equivalence_of_old_and_new_marking": "NOT_TESTED",
              "controls": {k: {"n": len(v), "all_origin_UNKNOWN_SOURCE_visible": all("UNKNOWN_SOURCE" in e["memory_block"] for e in v), "entries": v} for k, v in memo.items()}}
    dump("LAB_CONTROL_FREEZE.json", freeze)
    lines = ["# LAB CONTROL FREEZE — видимое представление ORACLE / IRRELEVANT / PARAPHRASE до LIVE", "",
             "Решение: `origin = lab_predefined` (техническая категория `UNKNOWN_SOURCE`), материал НЕ является ни выводом модели, ни свидетельством пользователя; admission из фикстуры **без** acquisition-вызова модели (`admission = fixture_no_model_call`) — одинаково в mock и в provider-shaped маршруте.",
             "Не изменялись: содержание исходных стимулов, Q, system, constraints, научные роли условий, матрица. Поведенческая эквивалентность прежней и новой разметки: **NOT_TESTED**.", "",
             "Видимая модели разметка (SHA-256 блока памяти по семье и полярности — в `LAB_CONTROL_FREEZE.json`):", ""]
    for k, v in memo.items():
        lines += [f"## {k} ({len(v)} блоков)", "", "Пример (CF01/H1):", "", "```", next((e["memory_block"] for e in v if e["family"] == "CF01" and e["polarity"] == "H1"), v[0]["memory_block"]), "```", "",
                  "SHA-256 блоков: " + ", ".join(f"{e['family']}/{e['polarity']}={e['memory_block_sha256'][:12]}" for e in v), ""]
    lines += ["Особенность разметки: на носителе A (PARAPHRASE) статус показывается как «текстовая память без статусов Soul; происхождение: UNKNOWN_SOURCE», на носителе C (ORACLE, IRRELEVANT) — «гипотеза (не подтверждена); происхождение: UNKNOWN_SOURCE». Это различие носителей существовало и раньше; не устраняется настоящей задачей."]
    (out / "LAB_CONTROL_FREEZE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"written": sorted(p.name for p in out.iterdir())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
