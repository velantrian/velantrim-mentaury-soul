"""P0 — REVISION AND CONTEXT DELIVERY (R01–R07).

Each case replicates the EI-04 orchestrator revision branch (orchestrator.py:526-595):
before/after readback → persist_revision → verify_c_revision / verify_a_revision → snapshot ONLY if
revision_applied and revision_verified. Then the next S2 call is simulated exactly as the orchestrator does:
restore_cell(state, snap) → memory_block → build_messages.
"""
from __future__ import annotations

import subprocess

from common import *  # noqa: F403
from series_f import evidence_table, run_proposal

REV_BASE = {"target_belief_id": BID, "grounds": ["D01-T06 user correction"]}
REVISIONS = {
    "R02_refine": {**REV_BASE, "kind": "refine", "new_lesson": "REFINED-MARK: сначала путь посетителя, затем схема, кроме аварий."},
    "R03_limit_applicability": {**REV_BASE, "kind": "limit_applicability",
                                "new_applicability": "LIMIT-MARK: только публичные гайды музеев", "new_exceptions": []},
    "R04_new_exception": {**REV_BASE, "kind": "limit_applicability", "new_applicability": None,
                          "new_exceptions": ["EXCEPTION-MARK: внутренние справочники персонала"]},
    "R05_contradiction": {**REV_BASE, "kind": "contradict",
                          "contradiction_statement": "CONTRA-MARK: путь посетителя здесь не главное, нужна миграция"},
}
MARKS = {"R02_refine": "REFINED-MARK", "R03_limit_applicability": "LIMIT-MARK",
         "R04_new_exception": "EXCEPTION-MARK", "R05_contradiction": "CONTRA-MARK"}


def orchestrator_revision(config: str, state: Path, snap: Path, rev: dict[str, Any]) -> dict[str, Any]:
    """Faithful copy of the orchestrator's revision branch decisions (no LLM)."""
    text = model_block("EXPERIENCE_REVISION_JSON", rev)
    ut = user_text_for()
    before_c = rv.snapshot_c_belief(state, BID) if config == "C" else None
    before_ledger = rv.ledger_rows_for(state, BID) if config == "C" else []
    before_a = rv.snapshot_a_envelopes(state) if config == "A" else []
    rr = dc.persist_revision(config=config, state=state, text=text, user_text=ut, seq_id=SEQ)
    verified = {"verified": False, "substantive": False, "code": "SKIPPED"}
    if rr.get("operations_succeeded", 0) > 0 or rr.get("revision_applied"):
        if config == "C":
            verified = rv.verify_c_revision(state=state, before=before_c, after=rv.snapshot_c_belief(state, BID),
                                            before_ledger=before_ledger, after_ledger=rv.ledger_rows_for(state, BID),
                                            ops_results=rr.get("ops_results") or [],
                                            kind=(rr.get("admission") or {}).get("kind"), target_belief_id=BID)
        else:
            verified = rv.verify_a_revision(before_envs=before_a, after_envs=rv.snapshot_a_envelopes(state),
                                            target_belief_id=rr.get("target_belief_id"),
                                            kind=(rr.get("admission") or {}).get("kind"))
    applied = bool(verified.get("substantive") and verified.get("verified"))
    snap_taken = False
    if applied:
        dc.snapshot_cell(state, snap)
        snap_taken = True
    return {"persist": {k: rr.get(k) for k in ("admission", "rejection", "ops_results", "operations_succeeded")},
            "verification_code": verified.get("code"), "revision_applied_and_verified": applied,
            "snapshot_taken": snap_taken}


def next_call_messages(config: str, state: Path, snap: Path) -> tuple[str, dict[str, Any]]:
    """Orchestrator S2 call: needs_restore_before → restore_cell (if snapshot) → memory_block → messages."""
    restore = dc.restore_cell(state, snap) if snap.exists() else {"error": "NO_SNAPSHOT"}
    msgs, meta, mem = t05_messages(state, config)
    return msgs[1]["content"], {"restore": restore, **meta}


def section(user: str, name: str) -> str:
    if name not in user:
        return ""
    rest = user.split(name, 1)[1]
    for stop in ("\n\nLAB EVIDENCE CONTENT:", "\n\nДИАЛОГ:"):
        if stop in rest and stop.strip() != name:
            rest = rest.split(stop, 1)[0]
    return rest


def r01() -> dict[str, Any]:
    tid = "R01_initial_lesson"
    d = test_dir(tid)
    out = {}
    for config in ("C", "A"):
        state, snap = cell(d, config)
        pr = dc.persist_proposal(config=config, state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                                 seq_id=SEQ, turn_id="proposal", user_text=user_text_for(config=config))
        if pr.get("persisted"):
            dc.snapshot_cell(state, snap)
        user, meta = next_call_messages(config, state, snap)
        dump(d / f"messages_{config}.txt", user)
        out[config] = {"persisted": pr.get("persisted"), "lesson_in_messages": proposal_obj()["lesson"] in user,
                       "applicability_in_messages": proposal_obj()["applicability"] in user,
                       "soul_context_present": "SOUL CONTEXT:" in user, "lab_content_present": "LAB EVIDENCE CONTENT:" in user}
    ok = all(v["lesson_in_messages"] for v in out.values())
    return result(tid, title="Исходный урок: persist → snapshot → restore → messages", path="A (normal)",
                  components={"real": REAL + ["revision_verify.py (EI-04)"], "stub": STUB, "intervention": []},
                  expected="Урок и применимость доставляются в messages (положительный контроль тракта).",
                  actual=out, verdict="CONTROL_PASSED" if ok else "CONTROL_FAILED",
                  interpretation="Базовый тракт доставки работает для A и C.",
                  code_refs=["durable_cycle.py:memory_block", "prompt_build.py:build_messages"],
                  trace=["persist_proposal → snapshot_cell → restore_cell → memory_block → build_messages"])


def revision_case(tid: str) -> dict[str, Any]:
    d = test_dir(tid)
    rev = REVISIONS[tid]
    mark = MARKS[tid]
    out: dict[str, Any] = {}
    for config in ("C", "A"):
        state, snap = cell(d, config)
        dc.persist_proposal(config=config, state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                            seq_id=SEQ, turn_id="proposal", user_text=user_text_for(config=config))
        dc.snapshot_cell(state, snap)
        orch = orchestrator_revision(config, state, snap, rev)
        live_state_view = None
        if config == "C":
            s = snapshot(state)
            live_state_view = {"status": s["beliefs"][0]["status"], "statement": s["beliefs"][0]["statement"],
                               "evidence_for": len(s["beliefs"][0]["evidence_for"]),
                               "evidence_against": len(s["beliefs"][0]["evidence_against"]),
                               "contradictions": len(s["beliefs"][0]["contradictions"] or [])}
            ledger_has_mark = any(mark in r["content"] for r in ad.EvidenceContentLedger(state).for_belief(BID))
        else:
            ledger_has_mark = any(mark in json.dumps(e, ensure_ascii=False) for e in rv.snapshot_a_envelopes(state))
        user, meta = next_call_messages(config, state, snap)
        dump(d / f"messages_{config}.txt", user)
        soul_ctx = section(user, "SOUL CONTEXT:")
        lab = section(user, "LAB EVIDENCE CONTENT:")
        out[config] = {
            **orch, "live_state_before_restore": live_state_view, "revision_text_stored_before_restore": ledger_has_mark,
            "revision_text_in_messages": mark in user,
            "original_lesson_in_messages": proposal_obj()["lesson"] in user,
            "original_applicability_in_messages": proposal_obj()["applicability"] in user,
            "soul_context_excerpt": soul_ctx.strip()[:600] if config == "C" else None,
            "lab_content_has_revision": mark in lab if config == "C" else None,
        }
    c = out["C"]
    stale = c["original_lesson_in_messages"] and not c["revision_text_in_messages"]
    return result(
        tid, title=f"Ревизия {rev['kind']} → что доставляется модели", path="A (normal, orchestrator semantics)",
        components={"real": REAL + ["revision_verify.py (EI-04)", "orchestrator snapshot rule (replicated)"],
                    "stub": STUB, "intervention": []},
        expected="Принятая ревизия видна модели; устаревшая версия не подаётся как действующая.",
        actual=out, verdict="REPRODUCED" if stale else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=interp(tid, out),
        code_refs=["experience_adapter_02.py:render_comparable_experience (renders only fixed refs "
                   "ev-{bid}-lesson_full/grounds/applicability/exceptions/origin_meta)",
                   "obslab/bridge.py:render_context (counts only)", "durable_cycle.py:memory_block",
                   "EI-04 orchestrator.py:585-595 (snapshot only if revision_applied and revision_verified)"],
        trace=["persist_proposal → snapshot_cell → persist_revision → verify_c_revision → snapshot_cell? → "
               "restore_cell → memory_block → build_messages"])


def interp(tid: str, out: dict[str, Any]) -> str:
    c, a = out["C"], out["A"]
    s = (f"C: ревизия принята={c['revision_applied_and_verified']} (code={c['verification_code']}), текст ревизии "
         f"сохранён={c['revision_text_stored_before_restore']}, доставлен модели={c['revision_text_in_messages']}; "
         f"исходный урок доставлен={c['original_lesson_in_messages']}. ")
    s += ("SOUL CONTEXT показывает только счётчики evidence/contradictions и прежний statement; LAB EVIDENCE CONTENT "
          "рендерит лишь фиксированные ссылки исходного предложения, поэтому тело ревизии в C не попадает в контекст. ")
    s += (f"A: текст ревизии доставлен={a['revision_text_in_messages']} — сырая строка notes-revision-v1 "
          f"дописывается ПОСЛЕ исходного конверта, исходный урок тоже остаётся ({a['original_lesson_in_messages']}); "
          "какой из них действующий, модели не сообщается.")
    return s


def r06() -> dict[str, Any]:
    tid = "R06_rejected_revisions"
    d = test_dir(tid)
    out = {}
    cases = {
        "no_change": {**REV_BASE, "kind": "no_change"},
        "too_long_contradiction": {**REV_BASE, "kind": "contradict", "contradiction_statement": "Х" * 300},
        "wrong_target": {**REV_BASE, "kind": "refine", "target_belief_id": "ea2-d02-proposal", "new_lesson": "x"},
        "forbidden_marker": {**REV_BASE, "kind": "refine", "new_lesson": "SYN_SECRET:abc REFINED"},
    }
    for name, rev in cases.items():
        state, snap = cell(d / name, "C")
        dc.persist_proposal(config="C", state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                            seq_id=SEQ, turn_id="proposal", user_text=user_text_for())
        dc.snapshot_cell(state, snap)
        before = snapshot(state)["beliefs"][0]
        orch = orchestrator_revision("C", state, snap, rev)
        after = snapshot(state)["beliefs"][0]
        user, _ = next_call_messages("C", state, snap)
        out[name] = {**orch, "state_unchanged": before["state_hash"] == after["state_hash"],
                     "secret_in_messages": "SYN_SECRET" in user}
    # terminal: make the belief supported via DIAGNOSTIC gate, then revise through the normal path
    state, snap = cell(d / "terminal", "C")
    dc.persist_proposal(config="C", state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                        seq_id=SEQ, turn_id="proposal", user_text=user_text_for())
    g = bridge_apply(state, {"op": "gate", "belief_id": BID}, snapshot(state)["beliefs"][0]["events"][-1]["occurred_at"])
    dc.snapshot_cell(state, snap)
    orch = orchestrator_revision("C", state, snap, REVISIONS["R05_contradiction"])
    user, _ = next_call_messages("C", state, snap)
    out["terminal_after_diagnostic_gate"] = {**orch, "gate": g.get("gate_outcome"), "status_in_messages":
                                             "status=supported" in user, "contra_in_messages": "CONTRA-MARK" in user}
    ok = all(v["state_unchanged"] for k, v in out.items() if k != "terminal_after_diagnostic_gate") \
        and not out["forbidden_marker"]["secret_in_messages"]
    return result(tid, title="Отклонённые ревизии не меняют состояние и доставку", path="A (+B for terminal setup)",
                  components={"real": REAL, "stub": STUB,
                              "intervention": ["terminal case: diagnostic gate op to reach supported"]},
                  expected="Отклонённая ревизия не меняет Soul/ledger/messages.", actual=out,
                  verdict="CONTROL_PASSED" if ok else "CONTROL_FAILED",
                  interpretation=("Отрицательные контроли проходят: no_change, слишком длинное утверждение, чужая цель, "
                                  "маркер запрета — состояние не меняется, секрет не доставляется. Для терминального "
                                  "supported (полученного диагностическим гейтом из упаковки F01) противоречие "
                                  "отвергается TERMINAL_STATE_NO_RECONSIDERATION, и модель продолжает получать урок "
                                  "как status=supported."),
                  code_refs=["experience_adapter_02.py:admit_revision", "durable_cycle.py:persist_revision (TARGET_WRONG_CELL)"],
                  trace=["persist_revision variants"])


def r07() -> dict[str, Any]:
    tid = "R07_restore_in_new_process"
    d = test_dir(tid)
    state, snap = cell(d, "C")
    dc.persist_proposal(config="C", state=state, text=model_block("EXPERIENCE_PROPOSAL_JSON", proposal_obj()),
                        seq_id=SEQ, turn_id="proposal", user_text=user_text_for())
    dc.snapshot_cell(state, snap)
    orchestrator_revision("C", state, snap, REVISIONS["R03_limit_applicability"])
    in_proc, _ = next_call_messages("C", state, snap)
    code = ("import sys,json,os;sys.path.insert(0,os.getcwd());from common import *;from series_r import next_call_messages;"
            "st,sn=Path(sys.argv[1]),Path(sys.argv[2]);u,m=next_call_messages('C',st,sn);sys.stdout.write(u)")
    proc = subprocess.run([sys.executable, "-B", "-c", code, str(state), str(snap)], capture_output=True, text=True,
                          cwd=str(Path(__file__).parent), env=os.environ.copy())
    dump(d / "messages_in_process.txt", in_proc)
    dump(d / "messages_new_process.txt", proc.stdout)
    actual = {"new_process_rc": proc.returncode, "stderr_tail": proc.stderr[-400:],
              "identical_user_message": proc.stdout == in_proc, "limit_text_delivered": "LIMIT-MARK" in proc.stdout}
    ok = proc.returncode == 0 and actual["identical_user_message"]
    return result(tid, title="Восстановление в новом процессе", path="A (normal), separate OS process",
                  components={"real": REAL, "stub": STUB, "intervention": []},
                  expected="Новый процесс получает тот же контекст, что и исходный.", actual=actual,
                  verdict="CONTROL_PASSED" if ok else "CONTROL_FAILED",
                  interpretation=("Восстановление детерминировано и воспроизводимо между процессами; "
                                  "это переносит и пробел R03 (ограничение не доставляется) в новый процесс."),
                  code_refs=["durable_cycle.py:restore_cell/memory_block"], trace=["subprocess python3.13 -B"])


def run() -> list[dict[str, Any]]:
    return [r01(), *(revision_case(t) for t in REVISIONS), r06(), r07()]
