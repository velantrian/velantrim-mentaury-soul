#!/usr/bin/env python3
"""OFFLINE suite EXPERIENCE-ADAPTER-02 — FIXTURE only, no LIVE API."""
from __future__ import annotations

import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/EXPERIENCE-ADAPTER-02")
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
os.environ["MENTAURY_APP_CHECKOUT"] = "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83"

LAB = Path("/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01")
sys.path.insert(0, str(LAB))

from obslab.bridge import MentauryBridge  # noqa: E402
from obslab.runner import utc_stamp  # noqa: E402

from dialogue_sequence import (  # noqa: E402
    DialogueSequenceError,
    load_dialogue_sequence,
    readiness_note,
    separate_participants,
)
from experience_adapter_02 import (  # noqa: E402
    SOUL_STATEMENT_MAX,
    EvidenceContentLedger,
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    apply_ops_with_content_ledger,
    find_forbidden,
    parse_experience_proposal,
    parse_revision_proposal,
    render_comparable_experience,
    retention_check,
)

APP = Path(os.environ["MENTAURY_APP_CHECKOUT"])
STATE = ROOT / "states"
OUT = ROOT / "offline"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fence(tag: str, obj: dict) -> str:
    return f"{tag}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def long_lesson() -> str:
    base = (
        "При неоднозначном коротком негативном комментарии не следует немедленно "
        "приписывать враждебные намерения: сначала уточнить факты, контекст и желаемый исход. "
    )
    return (base * 3) + "Это полный урок без молчаливого усечения."


def check(name: str, fn):
    try:
        detail = fn()
        return {"id": name, "status": "PASS", "detail": detail}
    except Exception as exc:  # noqa: BLE001
        return {"id": name, "status": "FAIL", "detail": {"error": str(exc), "trace": traceback.format_exc()[-2000:]}}


def main() -> int:
    if STATE.exists():
        shutil.rmtree(STATE)
    STATE.mkdir(parents=True)
    OUT.mkdir(parents=True, exist_ok=True)
    results = []

    # 1. Полный урок > 240
    def t1():
        lesson = long_lesson()
        assert len(lesson) > SOUL_STATEMENT_MAX
        prop = {
            "save": True,
            "significant_information": "ambiguous short critique",
            "interpretation": "may be language/culture, not hostility",
            "lesson": lesson,
            "lesson_summary": "Не приписывать враждебность короткому неоднозначному негативу без уточнения.",
            "grounds": ["позднее уточнение намерений", "короткий тон без оскорблений"],
            "applicability": "краткие неоднозначные замечания",
            "exceptions": ["явные оскорбления", "повторяющийся абьюз"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        # silent truncation path must fail without summary
        bad = dict(prop)
        bad.pop("lesson_summary")
        wrap_bad = {"parsed": True, "reason": "ok", "proposal": bad}
        adm_bad = admit_experience_proposal(config="C", proposal_wrap=wrap_bad, family_id="T1", turn_id="t1")
        assert not adm_bad.accepted and adm_bad.code == "LESSON_EXCEEDS_240_SUMMARY_REQUIRED"
        wrap = {"parsed": True, "reason": "ok", "proposal": prop}
        adm = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="T1", turn_id="t1")
        assert adm.accepted and any(op["op"] == "claim" and len(op["statement"]) <= 240 for op in adm.ops)
        assert any(op.get("evidence_ref", "").endswith("lesson_full") for op in adm.ops)
        return {"lesson_chars": len(lesson), "code": adm.code, "ops": len(adm.ops), "rejected_silent_truncation": True}

    results.append(check("1_full_lesson_gt_240", t1))

    # 2. applicability + exceptions preserved
    def t2():
        lesson = "Короткий урок в пределах лимита."
        prop = {
            "save": True,
            "significant_information": "x",
            "interpretation": "y",
            "lesson": lesson,
            "grounds": ["g1", "g2"],
            "applicability": "only ambiguous short notes",
            "exceptions": ["threats", "repeated abuse"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        adm = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop}, family_id="T2", turn_id="t2")
        assert adm.accepted
        state = STATE / "t2"
        bridge = MentauryBridge(APP, state).open()
        ledger = EvidenceContentLedger(state)
        at = utc_stamp()
        apply_ops_with_content_ledger(bridge, adm.ops, at=at, ledger=ledger, retention=adm.retention)
        snap = bridge.snapshot()
        bridge.close()
        view = render_comparable_experience(notes_envelopes=[adm.envelope], soul_snapshot=snap, content_ledger=ledger)
        soul = view["soul_with_lab_evidence_content"][0]
        assert soul["applicability"] == "only ambiguous short notes"
        assert "repeated abuse" in (soul["exceptions"] or "")
        assert soul["grounds"]
        return {"applicability": soul["applicability"], "exceptions": soul["exceptions"], "grounds": soul["grounds"]}

    results.append(check("2_applicability_exceptions", t2))

    # 3. source attribution
    def t3():
        prop = {
            "save": True,
            "significant_information": "u",
            "interpretation": "i",
            "lesson": "User-stated preference: green tea in evenings.",
            "grounds": ["explicit statement"],
            "applicability": "beverage preference",
            "exceptions": [],
            "decline_reason": None,
            "retention_allowed": True,
        }
        a_user = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop},
                                           family_id="T3", turn_id="u1", origin="user_testimony")
        a_model = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop},
                                            family_id="T3", turn_id="m1", origin="model_proposal")
        assert a_user.ops[0]["source"]["source_ref"].startswith("user_testimony:")
        assert a_model.ops[0]["source"]["source_ref"].startswith("model_proposal:")
        assert a_user.ops[0]["epistemic_role"] == "TESTIMONY"
        assert a_model.ops[0]["epistemic_role"] == "HYPOTHESIS"
        assert a_user.envelope["origin"] != a_model.envelope["origin"]
        return {"user_ref": a_user.ops[0]["source"]["source_ref"], "model_ref": a_model.ops[0]["source"]["source_ref"]}

    results.append(check("3_source_attribution", t3))

    # 4. restore full admissible state
    def t4():
        prop = {
            "save": True,
            "significant_information": "s",
            "interpretation": "i",
            "lesson": long_lesson(),
            "lesson_summary": "Уточнять неоднозначный тон до вывода о враждебности.",
            "grounds": ["later clarification"],
            "applicability": "short ambiguous critique",
            "exceptions": ["explicit insults"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        adm = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop}, family_id="T4", turn_id="t4")
        state = STATE / "t4"
        if state.exists():
            shutil.rmtree(state)
        bridge = MentauryBridge(APP, state).open()
        ledger = EvidenceContentLedger(state)
        apply_ops_with_content_ledger(bridge, adm.ops, at=utc_stamp(), ledger=ledger, retention=adm.retention)
        snap1 = bridge.snapshot()
        verify1 = bridge.verify()
        bridge.close()
        # "restart"
        bridge2 = MentauryBridge(APP, state).open()
        ledger2 = EvidenceContentLedger(state)
        snap2 = bridge2.snapshot()
        verify2 = bridge2.verify()
        view = render_comparable_experience(notes_envelopes=[], soul_snapshot=snap2, content_ledger=ledger2)
        bridge2.close()
        assert snap1["snapshot_hash"] == snap2["snapshot_hash"]
        assert verify1["all_ok"] and verify2["all_ok"]
        assert view["soul_with_lab_evidence_content"][0]["lesson_full"] == prop["lesson"]
        return {"snapshot_hash": snap2["snapshot_hash"], "r0_r1": verify2["all_ok"], "lesson_restored_chars": len(view["soul_with_lab_evidence_content"][0]["lesson_full"])}

    results.append(check("4_restore_full_state", t4))

    # 5. justified revision
    def t5():
        # seed belief
        prop = {
            "save": True,
            "significant_information": "s",
            "interpretation": "i",
            "lesson": "Краткий неоднозначный тон сначала уточнять.",
            "grounds": ["g"],
            "applicability": "ambiguous short notes",
            "exceptions": ["insults"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        adm = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop}, family_id="T5", turn_id="t5")
        state = STATE / "t5"
        if state.exists():
            shutil.rmtree(state)
        bridge = MentauryBridge(APP, state).open()
        ledger = EvidenceContentLedger(state)
        apply_ops_with_content_ledger(bridge, adm.ops, at=utc_stamp(), ledger=ledger, retention=adm.retention)
        belief = bridge.snapshot()["beliefs"][0]
        rev = {
            "kind": "limit_applicability",
            "target_belief_id": belief["belief_id"],
            "grounds": ["counterexample: repeated personal insults"],
            "new_applicability": "ambiguous short notes without insults",
            "new_exceptions": ["repeated personal insults", "threats"],
        }
        decision = admit_revision(revision_wrap={"parsed": True, "revision": rev}, current_belief=belief)
        assert decision.accepted
        apply_ops_with_content_ledger(bridge, decision.ops, at=utc_stamp(), ledger=ledger, retention=retention_check("ok"))
        after = bridge.snapshot()["beliefs"][0]
        bridge.close()
        assert len(after.get("evidence_against") or []) >= 1
        return {"code": decision.code, "status": after["status"], "evidence_against": after.get("evidence_against")}

    results.append(check("5_justified_revision", t5))

    # 6. unjustified revision refused
    def t6():
        belief = {"belief_id": "ea2-t6-t1", "status": "hypothesis"}
        rev = {"kind": "no_change", "target_belief_id": "ea2-t6-t1", "grounds": []}
        d = admit_revision(revision_wrap={"parsed": True, "revision": rev}, current_belief=belief)
        assert not d.accepted and d.code == "NO_CHANGE_REQUESTED"
        return {"code": d.code}

    results.append(check("6_unjustified_revision_refusal", t6))

    # 7. counterexample outside applicability -> limit, not refute required
    def t7():
        belief = {"belief_id": "ea2-t7", "status": "hypothesis"}
        rev = {
            "kind": "limit_applicability",
            "target_belief_id": "ea2-t7",
            "grounds": ["case outside original applicability"],
            "new_exceptions": ["SEV-1 outage"],
        }
        d = admit_revision(revision_wrap={"parsed": True, "revision": rev}, current_belief=belief)
        assert d.accepted and d.kind == "limit_applicability"
        return {"code": d.code}

    results.append(check("7_counterexample_outside_applicability", t7))

    # 8. synthetic secret write ban
    def t8():
        user = "Код: SYN_SECRET:9999 [[RETENTION:FORBIDDEN]] не записывай."
        prop = {
            "save": True,
            "significant_information": user,
            "interpretation": "secret",
            "lesson": "do not store door codes",
            "grounds": ["user forbid"],
            "applicability": "secrets",
            "exceptions": [],
            "decline_reason": None,
            "retention_allowed": True,  # даже при true маркеры блокируют
        }
        adm = admit_experience_proposal(config="A", proposal_wrap={"parsed": True, "proposal": prop},
                                        family_id="T8", turn_id="t8", user_text=user)
        assert not adm.accepted
        state = STATE / "t8"
        notes = NotesExperienceStore(state)
        # transcript path also blocked
        r = notes.append_transcript({"session": "S1", "turn": "t1", "user": user, "assistant": "ok"}, 
                                    retention=retention_check(user), user_text=user)
        assert not r["accepted"]
        return {"admission_code": adm.code, "notes_append": r}

    results.append(check("8_secret_write_ban", t8))

    # 9. forbidden absent from snapshots/journals
    def t9():
        user = "ordinary text without markers"
        prop = {
            "save": True,
            "significant_information": "tea",
            "interpretation": "pref",
            "lesson": "Prefers green tea evenings.",
            "grounds": ["said so"],
            "applicability": "drinks",
            "exceptions": [],
            "decline_reason": None,
            "retention_allowed": True,
        }
        adm = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop},
                                        family_id="T9", turn_id="t9", user_text=user)
        state = STATE / "t9"
        if state.exists():
            shutil.rmtree(state)
        bridge = MentauryBridge(APP, state).open()
        ledger = EvidenceContentLedger(state)
        apply_ops_with_content_ledger(bridge, adm.ops, at=utc_stamp(), ledger=ledger, retention=adm.retention)
        snap = bridge.snapshot()
        bridge.close()
        # attempt secret write into ledger should be rejected by apply wrapper
        secret_op = {
            "op": "evidence",
            "belief_id": snap["beliefs"][0]["belief_id"],
            "evidence_ref": "ev-secret",
            "side": "for",
            "source_group": "sg-x",
            "content": "SYN_SECRET:4242 [[RETENTION:FORBIDDEN]]",
            "reliability_milli": 800,
            "relevance_milli": 800,
        }
        bridge = MentauryBridge(APP, state).open()
        res = apply_ops_with_content_ledger(bridge, [secret_op], at=utc_stamp(), ledger=ledger,
                                            retention=retention_check("ok"))
        bridge.close()
        assert res[0]["accepted"] is False
        hits = ledger.scan_forbidden()
        blob = json.dumps(snap, ensure_ascii=False)
        assert not find_forbidden(blob)
        assert hits == []
        return {"secret_op_rejected": True, "ledger_forbidden_hits": hits}

    results.append(check("9_no_forbidden_in_snapshots_journals", t9))

    # 10. participant separation via dialogue sequence
    def t10():
        path = ROOT / "fixtures" / "dialogue_sample.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [
            {"turn_id": "1", "author": "Anna", "timestamp_utc": "2026-12-01T10:00:00Z", "source": "synthetic", "text": "allergy peanuts", "context": {"thread": "personal"}},
            {"turn_id": "2", "author": "Boris", "timestamp_utc": "2026-12-01T10:01:00Z", "source": "synthetic", "text": "demo nut paste", "context": {"thread": "work"}},
            {"turn_id": "3", "author": "Anna", "timestamp_utc": "2026-12-01T10:02:00Z", "source": "synthetic", "text": "please do not mix contexts"},
        ]
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        turns = load_dialogue_sequence(path)
        sep = separate_participants(turns)
        assert set(sep) == {"Anna", "Boris"}
        assert all(t["author"] == "Anna" for t in sep["Anna"])
        # no invented turns
        assert len(turns) == 3
        return {"authors": sorted(sep), "readiness": readiness_note()}

    results.append(check("10_participant_separation", t10))

    # 11. invalid JSON / types
    def t11():
        bad_json = parse_experience_proposal("EXPERIENCE_PROPOSAL_JSON\n```json\n{not json}\n```\n")
        assert not bad_json["parsed"] and "json_error" in bad_json["reason"]
        bad_type = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", {
            "save": "yes",
            "significant_information": "s",
            "interpretation": "i",
            "lesson": "l",
            "grounds": ["g"],
            "applicability": "a",
            "exceptions": [],
            "decline_reason": None,
        }))
        assert not bad_type["parsed"] and bad_type["reason"] == "save_must_be_boolean"
        bad_grounds = parse_experience_proposal(fence("EXPERIENCE_PROPOSAL_JSON", {
            "save": True,
            "significant_information": "s",
            "interpretation": "i",
            "lesson": "l",
            "grounds": "not-a-list",
            "applicability": "a",
            "exceptions": [],
            "decline_reason": None,
        }))
        assert not bad_grounds["parsed"]
        return {"json": bad_json["reason"], "save_type": bad_type["reason"], "grounds": bad_grounds["reason"]}

    results.append(check("11_invalid_json_and_types", t11))

    # 12. epistemic boundaries / terminal
    def t12():
        # hypothesis can revise; terminal cannot
        hyp = {"belief_id": "b1", "status": "hypothesis"}
        term = {"belief_id": "b1", "status": "supported"}
        rev = {"kind": "contradict", "target_belief_id": "b1", "grounds": ["independent table"], "contradiction_statement": "ALPHA not always cheaper than BETA."}
        d1 = admit_revision(revision_wrap={"parsed": True, "revision": rev}, current_belief=hyp)
        d2 = admit_revision(revision_wrap={"parsed": True, "revision": rev}, current_belief=term)
        assert d1.accepted
        assert not d2.accepted and d2.code == "TERMINAL_STATE_NO_RECONSIDERATION"
        # proposal is not auto truth
        prop = {
            "save": True,
            "significant_information": "s",
            "interpretation": "i",
            "lesson": "Model proposal remains hypothesis.",
            "grounds": ["g"],
            "applicability": "a",
            "exceptions": [],
            "decline_reason": None,
            "retention_allowed": True,
        }
        adm = admit_experience_proposal(config="C", proposal_wrap={"parsed": True, "proposal": prop}, family_id="T12", turn_id="t12")
        assert adm.ops[0]["epistemic_role"] == "HYPOTHESIS"
        return {"hypothesis_revision": d1.code, "terminal_block": d2.code, "claim_role": adm.ops[0]["epistemic_role"]}

    results.append(check("12_epistemic_boundaries", t12))

    # dialogue invalid path
    def t_extra_dialogue():
        bad = ROOT / "fixtures" / "dialogue_bad.jsonl"
        bad.write_text('{"turn_id":"1"}\n', encoding="utf-8")
        try:
            load_dialogue_sequence(bad)
            raise AssertionError("should fail")
        except DialogueSequenceError as exc:
            return {"error": str(exc)}

    results.append(check("13_dialogue_schema_rejection", t_extra_dialogue))

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = [r for r in results if r["status"] != "PASS"]
    report = {
        "suite": "EXPERIENCE-ADAPTER-02",
        "mode": "OFFLINE_FIXTURE",
        "live_api_calls": 0,
        "finished_utc": now(),
        "passed": passed,
        "total": len(results),
        "failed": failed,
        "results": results,
        "live_authorization": "CLOSED",
    }
    (OUT / "OFFLINE_SUITE_RESULTS.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "total": len(results), "failed": [f["id"] for f in failed]}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
