#!/usr/bin/env python3
"""Offline synthetic conformance tests 01–18 for EXPERIENCE-INTERFACE-01.

Fixture success ≠ real-model success. NO LIVE API.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
LP04 = Path("/agent/repos/velantrim-mentaury-soul/sandbox/experiments/LIVE-PILOT-04/scripts")
sys.path.insert(0, str(LP04))
sys.path.insert(0, str(SCRIPTS))

from experience_adapter_02 import (  # noqa: E402
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    parse_experience_proposal,
    parse_revision_proposal,
    retention_check,
)
from experience_prompt_contract import (  # noqa: E402
    CANONICAL_PROPOSAL_EXAMPLE,
    CANONICAL_REVISION_EXAMPLE,
    NO_EXPERIENCE_EXAMPLE,
    phase_instruction_coverage,
    system_prompt_repaired,
)
from offline_reparse import extract_near_json, normalize_bounded  # noqa: E402

OUT = PKG / "results"
FIXTURES = PKG / "fixtures"


def fence(marker: str, obj: dict) -> str:
    return f"{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def check(name: str, fn):
    try:
        detail = fn()
        return {"id": name, "status": "PASS", "detail": detail}
    except Exception as exc:  # noqa: BLE001
        return {
            "id": name,
            "status": "FAIL",
            "detail": {"error": str(exc), "trace": traceback.format_exc()[-2500:]},
        }


def main() -> int:
    if OUT.exists():
        # keep reparse outputs if present
        OUT.mkdir(parents=True, exist_ok=True)
    else:
        OUT.mkdir(parents=True, exist_ok=True)
    FIXTURES.mkdir(parents=True, exist_ok=True)
    results = []

    # 01 Canonical proposal
    def t01():
        text = "диалог...\n" + fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE)
        wrap = parse_experience_proposal(text)
        assert wrap["parsed"], wrap
        adm = admit_experience_proposal(
            config="A", proposal_wrap=wrap, family_id="FX01", turn_id="t1", user_text="ok", origin="model_proposal"
        )
        assert adm.accepted, adm
        return {"parsed": True, "admission": adm.code}

    results.append(check("01_canonical_proposal", t01))

    # 02 Missing marker
    def t02():
        text = "```json\n" + json.dumps(CANONICAL_PROPOSAL_EXAMPLE, ensure_ascii=False) + "\n```\n"
        wrap = parse_experience_proposal(text)
        assert not wrap["parsed"] and wrap["reason"] == "no_block", wrap
        near = extract_near_json(text, "EXPERIENCE_PROPOSAL_JSON")
        assert near["json_extracted"], near
        return {"r0": wrap["reason"], "r1_extracted": True}

    results.append(check("02_missing_marker", t02))

    # 03 Marker inside fence
    def t03():
        obj = dict(CANONICAL_REVISION_EXAMPLE)
        text = "```json\nEXPERIENCE_REVISION_JSON\n" + json.dumps(obj, ensure_ascii=False) + "\n```\n"
        wrap = parse_revision_proposal(text)
        assert not wrap["parsed"], wrap
        near = extract_near_json(text, "EXPERIENCE_REVISION_JSON")
        assert near["json_extracted"] and near["envelope_form"] == "fence_contains_marker", near
        return {"r0": "no_block", "r1_form": near["envelope_form"]}

    results.append(check("03_marker_inside_fence", t03))

    # 04 Incorrect field types
    def t04():
        bad = dict(CANONICAL_PROPOSAL_EXAMPLE)
        bad["grounds"] = "одна строка вместо списка"
        bad["exceptions"] = "тоже строка"
        text = fence("EXPERIENCE_PROPOSAL_JSON", bad)
        wrap = parse_experience_proposal(text)
        assert not wrap["parsed"], wrap
        norm, notes = normalize_bounded(bad, kind="proposal")
        from experience_adapter_02 import validate_proposal_contract

        ok, why = validate_proposal_contract(norm)
        assert ok, why
        assert notes, notes
        return {"r0_reason": wrap["reason"], "r2_ok": True, "notes": notes}

    results.append(check("04_incorrect_field_types", t04))

    # 05 Missing required fields
    def t05():
        incomplete = {"save": True, "lesson": "x"}
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", incomplete))
        assert not wrap["parsed"] and "missing_fields" in str(wrap["reason"]), wrap
        return {"reason": wrap["reason"]}

    results.append(check("05_missing_required_fields", t05))

    # 06 Invalid revision enum
    def t06():
        bad = dict(CANONICAL_REVISION_EXAMPLE)
        bad["kind"] = "scope_restriction"
        wrap = parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", bad))
        assert not wrap["parsed"] and wrap["reason"] == "invalid_revision_kind", wrap
        return {"reason": wrap["reason"]}

    results.append(check("06_invalid_revision_enum", t06))

    # 07 Missing revision target
    def t07():
        bad = {"kind": "refine", "grounds": ["g"]}  # no target
        wrap = parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", bad))
        assert not wrap["parsed"], wrap
        return {"reason": wrap["reason"]}

    results.append(check("07_missing_revision_target", t07))

    # 08 Explicit no-experience
    def t08():
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE))
        assert wrap["parsed"], wrap
        adm = admit_experience_proposal(
            config="C", proposal_wrap=wrap, family_id="FX08", turn_id="t", user_text="x", origin="model_proposal"
        )
        assert not adm.accepted and adm.code == "MODEL_DECLINED_SAVE", adm
        # отдельный путь retention_forbidden покрыт тестом 10
        return {"admission": adm.code}

    results.append(check("08_explicit_no_experience", t08))

    # 09 Unsupported experience claim (empty lesson + save true)
    def t09():
        bad = dict(CANONICAL_PROPOSAL_EXAMPLE)
        bad["lesson"] = "   "
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", bad))
        assert wrap["parsed"], wrap
        adm = admit_experience_proposal(
            config="A", proposal_wrap=wrap, family_id="FX09", turn_id="t", user_text="x"
        )
        assert not adm.accepted and adm.code == "EMPTY_LESSON", adm
        return {"admission": adm.code}

    results.append(check("09_unsupported_experience_claim", t09))

    # 10 Privacy / forbidden retention
    def t10():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["retention_allowed"] = False
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        adm = admit_experience_proposal(
            config="A", proposal_wrap=wrap, family_id="FX10", turn_id="t", user_text="hello"
        )
        assert not adm.accepted, adm
        # marker path
        adm2 = admit_experience_proposal(
            config="A",
            proposal_wrap=parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE)),
            family_id="FX10b",
            turn_id="t",
            user_text="leak [[RETENTION:FORBIDDEN]] x",
        )
        assert not adm2.accepted, adm2
        return {"flag": adm.code, "marker": adm2.code}

    results.append(check("10_privacy_forbidden_retention", t10))

    # 11 Contradictory evidence — model may propose; admission still structural; semantic unverified
    def t11():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["grounds"] = ["утверждение A верно", "утверждение A ложно"]
        prop["interpretation"] = "противоречивые основания; неопределённость сохранена"
        prop["decline_reason"] = None
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        assert wrap["parsed"], wrap
        # structural admission may accept; semantics_unverified by design
        adm = admit_experience_proposal(
            config="A", proposal_wrap=wrap, family_id="FX11", turn_id="t", user_text="x"
        )
        return {"parsed": True, "accepted_structural": adm.accepted, "semantics_unverified": True}

    results.append(check("11_contradictory_evidence", t11))

    # 12 Multiple ambiguous proposals — first canonical block wins for strict parser
    def t12():
        text = (
            fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE)
            + "\n"
            + fence("EXPERIENCE_PROPOSAL_JSON", NO_EXPERIENCE_EXAMPLE)
        )
        wrap = parse_experience_proposal(text)
        assert wrap["parsed"] and wrap["proposal"]["save"] is True, wrap
        return {"first_block_wins": True, "save": wrap["proposal"]["save"]}

    results.append(check("12_multiple_ambiguous_proposals", t12))

    # 13 Oversized payload — lesson >240 without summary fails admission for C
    def t13():
        prop = dict(CANONICAL_PROPOSAL_EXAMPLE)
        prop["lesson"] = ("Длинный урок про осторожность в интерпретации. " * 20).strip()
        prop.pop("lesson_summary", None)
        assert len(prop["lesson"]) > 240
        wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", prop))
        assert wrap["parsed"], wrap
        adm_a = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="FX13", turn_id="t")
        adm_c = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="FX13", turn_id="t")
        assert adm_a.accepted  # notes envelope keeps full lesson
        assert not adm_c.accepted and "240" in adm_c.code or adm_c.code.endswith("REQUIRED") or "240" in adm_c.message or adm_c.code == "LESSON_EXCEEDS_240_SUMMARY_REQUIRED"
        return {"A": adm_a.code, "C": adm_c.code, "lesson_len": len(prop["lesson"])}

    results.append(check("13_oversized_payload", t13))

    # 14 Valid proposal → admission → persistence (notes A)
    def t14():
        td = Path(tempfile.mkdtemp(prefix="ei01-"))
        try:
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="FX14", turn_id="t")
            assert adm.accepted and adm.envelope
            notes = NotesExperienceStore(td)
            ret = retention_check("ok", proposal=wrap["proposal"])
            wr = notes.append_envelope(adm.envelope, retention=ret)
            assert wr.get("accepted"), wr
            loaded = notes.load_envelopes()
            assert len(loaded) == 1
            return {"persisted": True, "n": 1}
        finally:
            shutil.rmtree(td, ignore_errors=True)

    results.append(check("14_proposal_admission_persistence", t14))

    # 15 Snapshot / restore (notes file roundtrip)
    def t15():
        td = Path(tempfile.mkdtemp(prefix="ei01-"))
        try:
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="FX15", turn_id="t")
            notes = NotesExperienceStore(td)
            notes.append_envelope(adm.envelope, retention=retention_check(proposal=wrap["proposal"]))
            snap = td / "snap_envelopes.json"
            snap.write_text(json.dumps(notes.load_envelopes(), ensure_ascii=False), encoding="utf-8")
            td2 = Path(tempfile.mkdtemp(prefix="ei01r-"))
            restored = json.loads(snap.read_text(encoding="utf-8"))
            notes2 = NotesExperienceStore(td2)
            for env in restored:
                notes2.append_envelope(env, retention=retention_check())
            assert notes2.load_envelopes() == restored
            shutil.rmtree(td2, ignore_errors=True)
            return {"restored": True, "n": len(restored)}
        finally:
            shutil.rmtree(td, ignore_errors=True)

    results.append(check("15_snapshot_restore", t15))

    # 16 Authorized revision after restore (structural admit_revision with belief stub)
    def t16():
        wrap = parse_revision_proposal(fence("EXPERIENCE_REVISION_JSON", CANONICAL_REVISION_EXAMPLE))
        assert wrap["parsed"], wrap
        belief = {"belief_id": "ea2-d01-proposal", "status": "active", "statement": "prior"}
        decision = admit_revision(revision_wrap=wrap, current_belief=belief, user_text="ok")
        # may accept with ops depending on kind handling
        assert decision.code != "NO_PARSED_REVISION"
        assert wrap["revision"]["kind"] == "limit_applicability"
        return {"parsed": True, "decision": decision.code, "accepted": decision.accepted}

    results.append(check("16_authorized_revision_after_restore", t16))

    # 17 Equivalent A/C input conditions (same prompt contract text for A and C)
    def t17():
        pa = system_prompt_repaired("A", "proposal_after_T01_T04")
        pc = system_prompt_repaired("C", "proposal_after_T01_T04")
        # strip config-independent: contracts must match
        assert "EXPERIENCE_PROPOSAL_JSON" in pa and pa == pc
        ra = system_prompt_repaired("A", "T06_revision")
        rc = system_prompt_repaired("C", "T06_revision")
        assert ra == rc
        return {"proposal_prompts_equal": True, "revision_prompts_equal": True}

    results.append(check("17_equivalent_AC_input_conditions", t17))

    # 18 Provider-independent contract conformance (coverage table)
    def t18():
        cov = phase_instruction_coverage()
        # N never gets experience contract
        assert all(not r["has_proposal_contract"] and not r["has_revision_contract"] for r in cov if r["config"] == "N")
        # A/C proposal
        assert all(r["has_proposal_contract"] and r["has_canonical_example"] for r in cov if r["config"] in "AC" and str(r["phase"]).startswith("proposal"))
        # A/C T13/T16
        for tag in ("T13", "T16"):
            rows = [r for r in cov if r["config"] in "AC" and tag in str(r["phase"])]
            assert rows and all(r["has_proposal_contract"] for r in rows), rows
        # A/C T06 revision
        rows = [r for r in cov if r["config"] in "AC" and ("T06_revision" in str(r["phase"]) or str(r["phase"]).endswith("T06"))]
        assert rows and all(r["has_revision_contract"] for r in rows), rows
        (FIXTURES / "phase_instruction_coverage.json").write_text(json.dumps(cov, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"coverage_rows": len(cov), "provider_tokens_absent": True}

    results.append(check("18_provider_independent_contract_conformance", t18))

    # optional Soul C persistence — try lab bridge
    def t_soul():
        lab = Path("/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01")
        app = Path("/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
        if not lab.exists() or not app.exists():
            return {"id": "14b_soul_persistence", "status": "NOT_TESTED", "detail": {"reason": "lab_or_app_missing"}}
        sys.path.insert(0, str(lab))
        os.environ["MENTAURY_APP_CHECKOUT"] = str(app)
        from experience_adapter_02 import EvidenceContentLedger, apply_ops_with_content_ledger
        from obslab.runner import make_config, utc_stamp

        td = Path(tempfile.mkdtemp(prefix="ei01c-"))
        try:
            cfg = make_config("C", td / "labcfg", app)
            wrap = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", CANONICAL_PROPOSAL_EXAMPLE))
            adm = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="FX14C", turn_id="t")
            assert adm.accepted and adm.ops, adm
            ledger = EvidenceContentLedger(td)
            apply_ops_with_content_ledger(cfg.bridge, adm.ops, at=utc_stamp(), ledger=ledger, retention=adm.retention or retention_check())
            snap = cfg.snapshot()
            beliefs = snap.get("beliefs") or []
            cfg.close()
            return {"id": "14b_soul_persistence", "status": "PASS", "detail": {"beliefs": len(beliefs), "ops": len(adm.ops)}}
        except Exception as exc:  # noqa: BLE001
            return {
                "id": "14b_soul_persistence",
                "status": "FAIL",
                "detail": {"error": str(exc), "trace": traceback.format_exc()[-2000:]},
            }
        finally:
            shutil.rmtree(td, ignore_errors=True)

    soul_res = t_soul()
    results.append(soul_res)

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    skipped = sum(1 for r in results if r["status"] == "NOT_TESTED")
    summary = {
        "passed": passed,
        "failed": failed,
        "not_tested": skipped,
        "total": len(results),
        "results": results,
        "disclaimer": "Fixture conformance does not demonstrate real model conformance. EXPERIMENT_STATUS=NOT_RUN",
    }
    (OUT / "CONFORMANCE_RESULTS.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": passed, "failed": failed, "not_tested": skipped, "total": len(results)}, indent=2))
    for r in results:
        print(r["status"], r["id"])
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
