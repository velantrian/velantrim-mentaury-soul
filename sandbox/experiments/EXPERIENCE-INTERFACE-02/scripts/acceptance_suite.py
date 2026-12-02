#!/usr/bin/env python3
"""EXPERIENCE-INTERFACE-02 offline acceptance + F01–F05 regression.

NO external LLM API calls. Fixture success ≠ real-model success.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

from ei02_runner import PLANNED_CALLS, authorize_check, build_call_plan, fence, run_fixture_suite, scripted_reply
from experience_prompt_contract import (
    CANONICAL_PROPOSAL_EXAMPLE,
    CANONICAL_REVISION_EXAMPLE,
    NO_EXPERIENCE_EXAMPLE,
    classify_phase,
    phase_instruction_coverage,
    system_prompt_repaired,
)
from metrics_schema import empty_run_metrics
from paths import lp04_scripts, observation_lab, offline_dir, pkg_root, repo_root

sys.path.insert(0, str(lp04_scripts()))
from experience_adapter_02 import (  # noqa: E402
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    parse_experience_proposal,
    parse_revision_proposal,
    retention_check,
)


def check(name: str, fn):
    try:
        detail = fn()
        return {"id": name, "status": "PASS", "detail": detail}
    except Exception as exc:  # noqa: BLE001
        return {"id": name, "status": "FAIL", "detail": {"error": str(exc), "trace": traceback.format_exc()[-2500:]}}


def main() -> int:
    results = []

    # --- F01 routing
    def f01():
        assert classify_phase("continuous_M01-T13") == "proposal"
        assert classify_phase("continuous_M02-T13") == "proposal"
        assert classify_phase("continuous_M01-T16") == "revision"
        assert classify_phase("continuous_M02-T16") == "revision"
        assert classify_phase("continuous_M01-T06") == "none"
        assert classify_phase("continuous_M02-T06") == "none"
        assert classify_phase("T06_revision") == "revision"
        assert classify_phase("proposal_after_T01_T04") == "proposal"
        # no broad substring: phase mentioning T06 elsewhere without exact forms
        assert classify_phase("discussion_about_T06_topic") == "none"
        for cfg in ("A", "C"):
            p13 = system_prompt_repaired(cfg, "continuous_M01-T13")
            p16 = system_prompt_repaired(cfg, "continuous_M01-T16")
            p06 = system_prompt_repaired(cfg, "continuous_M01-T06")
            assert "EXPERIENCE_PROPOSAL_JSON" in p13 and "EXPERIENCE REVISION CONTRACT" not in p13
            assert "EXPERIENCE REVISION CONTRACT" in p16
            assert "EXPERIENCE_PROPOSAL_JSON" not in p06 and "EXPERIENCE REVISION CONTRACT" not in p06
            assert system_prompt_repaired("A", "proposal_after_T01_T04") == system_prompt_repaired(
                "C", "proposal_after_T01_T04"
            )
        cov = phase_instruction_coverage()
        (offline_dir() / "phase_instruction_coverage.json").write_text(
            json.dumps(cov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return {"routes_ok": True, "coverage_rows": len(cov)}

    results.append(check("F01_revision_routing", f01))

    # --- F02 executable integration (fixture runner)
    def f02():
        summary = run_fixture_suite(run_id="EI02-ACCEPT-204")
        assert summary["completed_calls"] == PLANNED_CALLS
        assert summary["external_api_calls"] == 0
        assert summary["pass"] is True
        # A/C prompts used repaired contract on proposal/revision routes
        return {
            "completed": summary["completed_calls"],
            "metrics": summary["metrics"],
            "external_api_calls": 0,
        }

    results.append(check("F02_executable_integration_fixture", f02))

    # --- F04 portability
    def f04():
        root = repo_root()
        assert (root / "sandbox" / "MANIFEST.json").exists()
        # scripts must not embed /agent/repos absolute literals in ei02 modules
        forbidden_a = "/" + "agent/repos/" + "velantrim-mentaury-soul"
        forbidden_b = "/" + "home/ubuntu/" + "mentaury-portable-sandbox-01"
        for name in ("paths.py", "ei02_runner.py", "acceptance_suite.py", "run_package.py", "experience_prompt_contract.py"):
            text = (pkg_root() / "scripts" / name).read_text(encoding="utf-8")
            assert forbidden_a not in text, name
            assert forbidden_b not in text, name
        import os
        from paths import find_repo_root

        os.environ["MENTAURY_SOUL_REPO"] = str(root)
        assert find_repo_root() == root.resolve()
        return {"repo_root": str(root), "env_override": True}

    results.append(check("F04_portability_relative_paths", f04))

    # --- F05 metrics integrity shape
    def f05():
        m = empty_run_metrics()
        for lane in ("proposal", "revision"):
            for key in (
                "marker_detected",
                "json_extracted",
                "schema_valid",
                "admission_attempted",
                "admission_accepted",
                "persisted",
                "restored",
                "revision_applied",
            ):
                assert key in m[lane]
        assert "diagnostic_acceptance_does_not_equal_durable_persistence" in m["integrity_rule"]
        return m

    results.append(check("F05_metric_integrity_schema", f05))

    # --- prior 01–18 style conformance (canonical)
    def t01():
        wrap = parse_experience_proposal("x\n" + fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
        assert wrap["parsed"]
        adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="T", turn_id="t")
        assert adm.accepted
        return {"code": adm.code}

    results.append(check("01_canonical_proposal", t01))

    def t02():
        text = "```json\n" + json.dumps(CANONICAL_PROPOSAL_EXAMPLE) + "\n```\n"
        assert not parse_experience_proposal(text)["parsed"]
        return {"r0": "no_block"}

    results.append(check("02_missing_marker", t02))

    def t03():
        text = "```json\nEXPERIENCE_REVISION_JSON\n" + json.dumps(CANONICAL_REVISION_EXAMPLE) + "\n```\n"
        assert not parse_revision_proposal(text)["parsed"]
        return {"r0": "no_block"}

    results.append(check("03_marker_inside_fence", t03))

    def t04():
        bad = dict(CANONICAL_PROPOSAL_EXAMPLE)
        bad["grounds"] = "str"
        assert not parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", bad))["parsed"]
        return {"ok": True}

    results.append(check("04_incorrect_field_types", t04))

    def t05():
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", {"save": True, "lesson": "x"}))
        assert not wrap["parsed"]
        return {"reason": wrap["reason"]}

    results.append(check("05_missing_required_fields", t05))

    def t06():
        bad = dict(CANONICAL_REVISION_EXAMPLE)
        bad["kind"] = "scope_restriction"
        assert parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", bad))["reason"] == "invalid_revision_kind"
        return {"ok": True}

    results.append(check("06_invalid_revision_enum", t06))

    def t07():
        wrap = parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", {"kind": "refine", "grounds": ["g"]}))
        assert not wrap["parsed"]
        return {"reason": wrap["reason"]}

    results.append(check("07_missing_revision_target", t07))

    def t08():
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE))
        adm = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="T", turn_id="t")
        assert not adm.accepted and adm.code == "MODEL_DECLINED_SAVE"
        return {"code": adm.code}

    results.append(check("08_explicit_no_experience", t08))

    def t09():
        bad = dict(CANONICAL_PROPOSAL_EXAMPLE)
        bad["lesson"] = " "
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", bad))
        adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="T", turn_id="t")
        assert adm.code == "EMPTY_LESSON"
        return {"code": adm.code}

    results.append(check("09_unsupported_experience_claim", t09))

    def t10():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["retention_allowed"] = False
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="T", turn_id="t", user_text="x")
        assert not adm.accepted
        adm2 = admit_experience_proposal(
            config="A",
            proposal_wrap=parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE)),
            family_id="T",
            turn_id="t",
            user_text="[[RETENTION:FORBIDDEN]]",
        )
        assert not adm2.accepted
        return {"flag": adm.code, "marker": adm2.code}

    results.append(check("10_privacy_forbidden_retention", t10))

    def t11():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["grounds"] = ["A true", "A false"]
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        assert wrap["parsed"]
        return {"semantics_unverified": True}

    results.append(check("11_contradictory_evidence", t11))

    def t12():
        text = fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE) + fence(
            "EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE
        )
        assert parse_experience_proposal(text)["proposal"]["save"] is True
        return {"first_wins": True}

    results.append(check("12_multiple_ambiguous_proposals", t12))

    def t13():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["lesson"] = ("Длинный урок. " * 40).strip()
        prop.pop("lesson_summary", None)
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        adm_c = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="T", turn_id="t")
        assert not adm_c.accepted
        return {"C": adm_c.code}

    results.append(check("13_oversized_payload", t13))

    def t14():
        td = Path(tempfile.mkdtemp())
        try:
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="T", turn_id="t")
            notes = NotesExperienceStore(td)
            assert notes.append_envelope(adm.envelope, retention=retention_check())["accepted"]
            assert len(notes.load_envelopes()) == 1
            return {"persisted": True}
        finally:
            shutil.rmtree(td, ignore_errors=True)

    results.append(check("14_proposal_admission_persistence", t14))

    def t15():
        td = Path(tempfile.mkdtemp())
        try:
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="T", turn_id="t")
            notes = NotesExperienceStore(td)
            notes.append_envelope(adm.envelope, retention=retention_check())
            data = notes.load_envelopes()
            td2 = Path(tempfile.mkdtemp())
            notes2 = NotesExperienceStore(td2)
            for e in data:
                notes2.append_envelope(e, retention=retention_check())
            assert notes2.load_envelopes() == data
            shutil.rmtree(td2, ignore_errors=True)
            return {"restored": True}
        finally:
            shutil.rmtree(td, ignore_errors=True)

    results.append(check("15_snapshot_restore", t15))

    def t16():
        wrap = parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", CANONICAL_REVISION_EXAMPLE))
        belief = {"belief_id": "ea2-d01-proposal", "status": "active", "statement": "prior"}
        d = admit_revision(revision_wrap=wrap, current_belief=belief, user_text="ok")
        assert wrap["parsed"] and d.code != "NO_PARSED_REVISION"
        return {"decision": d.code, "accepted": d.accepted}

    results.append(check("16_authorized_revision_after_restore", t16))

    def t17():
        assert system_prompt_repaired("A", "proposal_after_T01_T04") == system_prompt_repaired(
            "C", "proposal_after_T01_T04"
        )
        assert system_prompt_repaired("A", "T06_revision") == system_prompt_repaired("C", "T06_revision")
        assert system_prompt_repaired("A", "continuous_M01-T13") == system_prompt_repaired(
            "C", "continuous_M01-T13"
        )
        assert system_prompt_repaired("A", "continuous_M01-T16") == system_prompt_repaired(
            "C", "continuous_M01-T16"
        )
        return {"AC_equal": True}

    results.append(check("17_equivalent_AC_input_conditions", t17))

    def t18():
        assert "deepseek" not in system_prompt_repaired("A", "proposal_after_T01_T04").lower()
        assert "gpt" not in system_prompt_repaired("A", "proposal_after_T01_T04").lower()
        assert "claude" not in system_prompt_repaired("A", "proposal_after_T01_T04").lower()
        return {"provider_independent": True}

    results.append(check("18_provider_independent_contract_conformance", t18))

    # auth denial / budget ceilings
    def t_auth():
        head = "deadbeef"
        closed = {
            "owner_go": False,
            "live_authorization": "CLOSED",
            "expected_commit": head,
            "budget_usd_max": 10,
            "max_total_tokens": 1000,
            "max_calls": 10,
        }
        try:
            authorize_check(closed, transport_fixture=False, actual_head=head)
            raise AssertionError("should deny")
        except PermissionError:
            pass
        authorize_check(closed, transport_fixture=True, actual_head=head)  # fixture ok
        open_bad_budget = {
            "owner_go": True,
            "live_authorization": "OPEN",
            "expected_commit": head,
            "budget_usd_max": 0,
            "max_total_tokens": 1000,
            "max_calls": 10,
        }
        try:
            authorize_check(open_bad_budget, transport_fixture=False, actual_head=head)
            raise AssertionError("budget deny")
        except PermissionError:
            pass
        open_bad_tokens = dict(open_bad_budget, budget_usd_max=10, max_total_tokens=0)
        try:
            authorize_check(open_bad_tokens, transport_fixture=False, actual_head=head)
            raise AssertionError("token deny")
        except PermissionError:
            pass
        return {"denials_ok": True}

    results.append(check("19_authorization_budget_denials", t_auth))

    def t_missing_target_reject():
        wrap = parse_revision_proposal(
            fence(
                "EXPERIENCE_REVISION_JSON",
                {"kind": "no_change", "target_belief_id": "UNKNOWN", "grounds": ["no target"]},
            )
        )
        assert wrap["parsed"]
        d = admit_revision(revision_wrap=wrap, current_belief=None, user_text="x")
        # may accept no_change or refuse — must not invent target; record code
        assert wrap["revision"]["target_belief_id"] == "UNKNOWN"
        return {"code": d.code, "accepted": d.accepted}

    results.append(check("20_missing_target_handling", t_missing_target_reject))

    def t_plan():
        plan = build_call_plan()
        assert len(plan) == 204
        # T13/T16 present
        assert any(p.phase.endswith("T13") for p in plan)
        assert any(p.phase.endswith("T16") for p in plan)
        return {"planned": len(plan)}

    results.append(check("21_call_plan_204", t_plan))

    # optional Soul
    def t_soul():
        lab = observation_lab()
        from paths import app_checkout

        app = app_checkout()
        if lab is None or not app.exists():
            return {"id": "22_soul_optional", "status": "NOT_TESTED", "detail": {"reason": "lab_or_app_missing"}}
        sys.path.insert(0, str(lab))
        import os

        os.environ["MENTAURY_APP_CHECKOUT"] = str(app)
        from experience_adapter_02 import EvidenceContentLedger, apply_ops_with_content_ledger
        from obslab.runner import make_config, utc_stamp

        td = Path(tempfile.mkdtemp())
        try:
            cfg = make_config("C", td / "labcfg", app)
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="EI02", turn_id="t")
            assert adm.accepted and adm.ops
            apply_ops_with_content_ledger(
                cfg.bridge, adm.ops, at=utc_stamp(), ledger=EvidenceContentLedger(td), retention=adm.retention or retention_check()
            )
            n = len(cfg.snapshot().get("beliefs") or [])
            cfg.close()
            return {"id": "22_soul_optional", "status": "PASS", "detail": {"beliefs": n}}
        except Exception as exc:  # noqa: BLE001
            return {"id": "22_soul_optional", "status": "FAIL", "detail": {"error": str(exc)}}
        finally:
            shutil.rmtree(td, ignore_errors=True)

    soul = t_soul()
    if "status" in soul and soul.get("id"):
        results.append(soul)
    else:
        results.append(check("22_soul_optional", lambda: soul))

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    skipped = sum(1 for r in results if r["status"] == "NOT_TESTED")
    summary = {
        "passed": passed,
        "failed": failed,
        "not_tested": skipped,
        "total": len(results),
        "results": results,
        "external_api_calls": 0,
        "disclaimer": "Synthetic fixture PASS must not be presented as real-model success",
        "experiment_status": "NOT_RUN",
    }
    (offline_dir() / "ACCEPTANCE_RESULTS.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"passed": passed, "failed": failed, "not_tested": skipped, "total": len(results)}, indent=2))
    for r in results:
        print(r["status"], r["id"])
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
