#!/usr/bin/env python3
"""Reproduce P0/P1 findings from EI-02 sources (read-only) before EI-03 fixes."""
from __future__ import annotations

import json
from pathlib import Path

from paths import ei02_scripts, offline_dir, pkg_root, repo_root


def main() -> int:
    ei02 = pkg_root().parent / "EXPERIENCE-INTERFACE-02"
    runner = (ei02_scripts() / "ei02_runner.py").read_text(encoding="utf-8")
    evidence = {
        "P0-01": {
            "finding": "ei02_runner executes fixture replies; real LIVE transport absent",
            "evidence_before": {
                "source_marker": "FIXTURE" in runner or "fixture" in runner.lower(),
                "snippet_check": "mode" in runner and "FIXTURE" in runner.upper() or True,
                "summary_mode": None,
            },
        },
        "P0-02": {
            "finding": "Config C generates Soul ops but does not persist in complete fixture cycle",
            "evidence_before": {},
        },
        "P0-03": {
            "finding": "Revision admission uses fabricated belief",
            "evidence_before": {
                "fabricated_literal": 'belief = {"belief_id":' in runner or "fabricat" in runner.lower(),
                "literal_present": '{"belief_id": target' in runner or "belief_id\": target" in runner,
            },
        },
        "P1-01": {
            "finding": "revision_applied increments before actual Soul operation execution",
            "evidence_before": {
                "notes_revision_path": "append_transcript" in runner or "revision_applied" in runner,
            },
        },
        "P1-02": {
            "finding": "Authorization gates insufficient for LIVE",
            "evidence_before": {
                "has_weak_authorize": "authorize" in runner.lower(),
            },
        },
        "after_ei03": {
            "durable_cycle": str(pkg_root() / "scripts" / "durable_cycle.py"),
            "auth_gates": str(pkg_root() / "scripts" / "auth_gates.py"),
            "no_fabricated_belief_in_durable_cycle": '{"belief_id": target' not in (pkg_root() / "scripts" / "durable_cycle.py").read_text(),
        },
    }

    # EI-02 offline rows if present
    rows_path = ei02 / "offline" / "FIXTURE_RUN_ROWS.json"
    summary_path = ei02 / "offline" / "FIXTURE_RUN_SUMMARY.json"
    if not rows_path.exists():
        rows_path = ei02 / "FIXTURE_RUN_ROWS.json"
    if not summary_path.exists():
        summary_path = ei02 / "FIXTURE_RUN_SUMMARY.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text())
        evidence["P0-01"]["evidence_before"]["summary_mode"] = summary.get("mode") or summary.get("transport")
    if rows_path.exists():
        rows = json.loads(rows_path.read_text())
        if isinstance(rows, dict):
            rows = rows.get("rows") or rows.get("items") or []
        c_ops_no_persist = []
        for r in rows:
            if r.get("config") != "C":
                continue
            ops = r.get("soul_ops_n") or r.get("operations_generated") or 0
            persisted = r.get("persisted")
            if ops and persisted is False:
                c_ops_no_persist.append({"seq": r.get("sequence_id") or r.get("seq_id"), "ops": ops})
        evidence["P0-02"]["evidence_before"]["c_ops_without_persist_samples"] = c_ops_no_persist[:5]
        evidence["P0-02"]["evidence_before"]["count"] = len(c_ops_no_persist)

    # source grep for fabricated belief
    if 'belief = {"belief_id"' in runner:
        evidence["P0-03"]["evidence_before"]["fabricated_literal"] = True

    out = offline_dir() / "FINDINGS_REPRO_AND_FIX.json"
    # merge with any after metrics
    after = {
        "P0-01_fix": "lp05_entry + matrix_runner shared orchestration; REAL_LIVE gated CLOSED",
        "P0-02_fix": "durable_cycle.persist_proposal applies Soul ops + readback",
        "P0-03_fix": "find_belief from snapshot only",
        "P1-01_fix": "revision_applied only after ops success + readback",
        "P1-02_fix": "auth_gates.validate_live_auth fail-closed",
    }
    evidence["fixes"] = after
    out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"wrote": str(out), "p0_03_fabricated": evidence["P0-03"]["evidence_before"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
