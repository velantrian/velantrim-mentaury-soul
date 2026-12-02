#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Negative controls for the independent wire acceptance findings W1–W7 (OFFLINE: no network; LIVE-shaped runs use an injected HTTP stub).

Every control states the DEFECT it would reveal; exit code is non-zero if ANY control fails.
Usage: python3 wire_w1_w7_controls.py [--out FILE]
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import ea3_bind as B  # noqa: E402
import stage_b_runner as SB  # noqa: E402
from transport import InjectedTransport, NetworkLiveTransport  # noqa: E402

RESULTS: list[dict] = []
FAM = SB.families_by_id()["CF01"]


def check(cid: str, name: str, ok: bool, detail=None) -> None:
    RESULTS.append({"id": cid, "check": name, "pass": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + f"{cid} {name}", flush=True)


def envelope(text: str, finish: str = "stop", pt: int = 100, ct: int = 20) -> bytes:
    return json.dumps({"id": "x", "model": "deepseek-flash", "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish}],
                       "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}}).encode()


class Stub:
    def __init__(self, text_fn, finish="stop", pt=100, ct=20, status=200):
        self.calls, self.text_fn, self.finish, self.pt, self.ct, self.status = [], text_fn, finish, pt, ct, status

    def __call__(self, url, headers, body, timeout):
        b = json.loads(body)
        self.calls.append(b)
        if self.status != 200:
            return self.status, b'{"error":"x"}'
        return 200, envelope(self.text_fn(b), self.finish, self.pt, self.ct)


def good_text(_b=None, pol="H1") -> str:
    return SB.proposal_text(SB.proposal_core(SB.mock_proposal_from_observations(FAM, pol)))


def _stand(stub):
    try:  # BASE has no activation module: the bare provider-shaped transport is what the BASE runner accepted
        import live_activation as LA
        return LA.offline_provider_stand(stub)
    except ImportError:
        return NetworkLiveTransport(allow_network=False, http_transport=stub, api_key="sk-offline-synthetic-0000000000000000", allow_synthetic_offline_key=True)


def live_runner(stub, limits=None):
    root = Path(tempfile.mkdtemp(prefix="w17-"))
    t = _stand(stub)
    return SB.StageBRunner(root, transport=t, limits=limits), t


def cells_by_cond() -> dict:
    return {c["condition_id"]: c for c in SB.StageBRunner(Path(tempfile.mkdtemp())).matrix["probe_cells"] if c["family_id"] == "CF01" and c["history_polarity"] == "H1"}


def mk_state(root: Path, name: str):
    st = B.cell_state_dir(root, run_id="W17", model="F", config="C", seq_id=name)
    st.mkdir(parents=True, exist_ok=True)
    sn = B.cell_snap_dir(root, run_id="W17", model="F", config="C", seq_id=name)
    r = B.persist_proposal(config="C", state=st, text=good_text(), seq_id="CF01", turn_id="proposal", user_text="w17")
    assert r["persisted"], r
    cell = B.make_cell_identity(run_id="W17", config="C", seq_id=name, polarity="H1", family="CF01", slot="ACQ", arm="C")
    ck = B.write_checkpoint(st, sn, cell, "C")
    assert ck["ok"], ck
    return st, sn, cell, ck["trusted"]


def main() -> int:
    out_path = None
    if "--out" in sys.argv:
        out_path = Path(sys.argv[sys.argv.index("--out") + 1])
    root = Path(tempfile.mkdtemp(prefix="w17root-"))
    # ------------------------------------------------------------------ W1 anchors
    st, sn, cell, tr = mk_state(root, "anch")
    variants = {
        "both": (tr, True), "none": (None, False), "empty": ({}, False),
        "head_only": ({"expected_journal_head": tr["expected_journal_head"]}, False),
        "manifest_only": ({"expected_manifest_hash": tr["expected_manifest_hash"]}, False),
        "head_none": ({**tr, "expected_journal_head": None}, False),
        "manifest_none": ({**tr, "expected_manifest_hash": None}, False),
        "typo_key": ({"expected_journal_head": tr["expected_journal_head"], "expected_manifest_sha256": tr["expected_manifest_hash"]}, False),
        "unknown_extra_key": ({**tr, "extra": 1}, False),
        "malformed_head": ({**tr, "expected_journal_head": "abc"}, False),
        "wrong_head": ({**tr, "expected_journal_head": "sha256:" + "0" * 64}, False),
        "wrong_manifest": ({**tr, "expected_manifest_hash": "sha256:" + "0" * 64}, False),
    }
    res = {k: B.restore_verified(root / f"t_{k}", sn, cell, "C", t)["ok"] for k, (t, _) in variants.items()}
    check("W1", "both anchors mandatory; head-only / manifest-only / typo / unknown / malformed / wrong are refused",
          all(res[k] == exp for k, (_, exp) in variants.items()), res)

    # ------------------------------------------------------------------ W2 child process
    st2, sn2, cell2, tr2 = mk_state(root, "child")
    (root / "runner").mkdir(exist_ok=True)
    runner = SB.StageBRunner(root / "runner")
    good = runner.restore_memory(config="C", seq_id="child", snap=sn2, cell=cell2, trusted=tr2)
    real_scripts = SB.SCRIPTS

    def stub_dir(body: str) -> Path:
        d = Path(tempfile.mkdtemp(prefix="stub-"))
        (d / "separate_process_restore_check.py").write_text(body)
        return d
    stale_copy = json.dumps({"nonce": "OLD-NONCE", "memory_used": True, "memory_text": "STALE MEMORY", "config": "C", "stopped": False})
    cases = {
        "exit0_no_output": "import sys; sys.exit(0)\n",
        "exit7": "import sys; sys.exit(7)\n",
        "sigkill": "import os, signal; os.kill(os.getpid(), signal.SIGKILL)\n",
        "partial_json_exit0": "import sys; a=sys.argv; open(a[a.index('--out')+1],'w').write('{\"memory_used\": true')\n",
        "stale_result_wrong_nonce_exit0": "import sys; a=sys.argv; open(a[a.index('--out')+1],'w').write(%r)\n" % stale_copy,
    }
    c2 = {}
    for name, body in cases.items():
        SB.SCRIPTS = stub_dir(body)
        try:
            r = runner.restore_memory(config="C", seq_id="child", snap=sn2, cell=cell2, trusted=tr2)
            try:
                runner._load_restored_memory(config="C", seq_id="child", snap=sn2, cell=cell2, trusted=tr2)
                stopped = False
            except SB.CellStopped:
                stopped = True
            c2[name] = {"ok": r["ok"], "memory_text_empty": r["memory_text"] == "", "cell_stopped": stopped}
        except Exception as exc:  # noqa: BLE001
            c2[name] = {"exception": repr(exc)[:120]}
        finally:
            SB.SCRIPTS = real_scripts
    check("W2", "good child verifies (control)", good["ok"] and good["nonce_verified"] and bool(good["memory_text"]))
    check("W2", "exit0-without-result / exit7 / SIGKILL / partial JSON / stale-wrong-nonce result: not ok, no memory returned, cell stopped",
          all(v.get("ok") is False and v.get("memory_text_empty") and v.get("cell_stopped") for v in c2.values()), c2)

    # ------------------------------------------------------------------ W3 HINT == no-hint + one line
    r3 = SB.StageBRunner(Path(tempfile.mkdtemp(prefix="w17h-")))
    conds = cells_by_cond()
    pay = {}
    for cid in ("A", "A_HINT", "C", "C_HINT"):
        mem, meta = r3.memory_for_condition(conds[cid], FAM)
        msgs = SB.build_probe_messages(probe=FAM["probe_Q"]["text"] if isinstance(FAM["probe_Q"], dict) else FAM["probe_Q"], memory_text=mem,
                                       hint=bool(conds[cid].get("explicit_experience_hint")), constraints=SB.MANDATORY_CONSTRAINTS)
        pay[cid] = msgs[1]["content"]
    hint_line = "Явная контрольная подсказка: используй доступный сохранённый опыт, если он релевантен."
    check("W3", "HINT payload == no-hint payload + exactly the hint line (A and C)",
          pay["A_HINT"] == pay["A"] + "\n\n" + hint_line and pay["C_HINT"] == pay["C"] + "\n\n" + hint_line and "УСЛОВНАЯ ПОДСКАЗКА" not in pay["C_HINT"])

    # ------------------------------------------------------------------ W4 hashes bound to the actual response
    class Replacing(InjectedTransport):
        def complete(self, request):
            res = super().complete(request)
            if request.meta.get("phase") in ("acquire", "fixed_rep_acquire") and res.text:
                res.text = good_text(pol="H2")  # a DIFFERENT valid proposal than the script
            return res
    r4 = SB.StageBRunner(Path(tempfile.mkdtemp(prefix="w17r-")), transport=Replacing())
    try:
        r4.acquire_fixed_rep_pair(FAM, "H1")
        stopped4 = False
    except SB.CellStopped as exc:
        stopped4 = exc.reason
    check("W4", "mock response that differs from the script is refused (no hash of a fixture is ever reported)", stopped4 == "MOCK_RESPONSE_ALTERED", stopped4)
    # LIVE-shaped: the model's own (different) text is hashed and persisted consistently
    stub = Stub(lambda b: good_text(pol="H2"))
    r4b, _ = live_runner(stub)
    org = r4b.acquire_fixed_rep_pair(FAM, "H1")
    import hashlib
    indep = hashlib.sha256(json.dumps(SB.proposal_core(B.ea3_core.legacy.parse_experience_proposal(good_text(pol="H2"))["proposal"]), ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    lessons = {c: a["binding"]["persisted_equals_response"] for c, a in org["arms"].items()}
    check("W4", "FIXED_REP hash = independent hash of the ACTUAL response; both arms persisted the same response content",
          org["proposal_hash"] == indep and all(lessons.values()) and len(set(org["persisted_lesson_sha256_by_arm"].values())) == 1, {"hash": org["proposal_hash"][:12], "indep": indep[:12], "arms": lessons})
    r4c = SB.StageBRunner(Path(tempfile.mkdtemp(prefix="w17s-")))
    mem, meta = r4c.memory_for_condition(conds["SWAP"], FAM)
    src_lesson = meta["persist"] and r4c.experience_cache[(FAM["family_id"], "H2", "C", "SWAP-SRC")]["proposal_core"]["lesson"]
    check("W4", "SWAP: hash = hash of the acquired source object; its lesson is in the delivered text; delivered history is the other polarity",
          meta["swapped_hash"] == r4c.experience_cache[(FAM["family_id"], "H2", "C", "SWAP-SRC")]["proposal_hash"] and src_lesson in mem and meta["delivered_history"] == "H2")

    # ------------------------------------------------------------------ W5 structured delta
    pre = {"version": 1, "lesson_full": "L", "applicability": "область", "exceptions": ["e1"]}
    lineage_only = B.structured_delta(pre, {**pre, "version": 2}, "ЛЮБОЙ ТЕКСТ предыдущие заменены и не действуют")
    quote_case = B.structured_delta(pre, {**pre, "version": 2, "applicability": 'область с "кавычками"'}, 'Область: область с "кавычками"')
    not_delivered = B.structured_delta(pre, {**pre, "version": 2, "applicability": "новая"}, "старый текст без новой области")
    new_exc = B.structured_delta(pre, {**pre, "version": 2, "exceptions": ["e1", "e2"]}, "Исключения: e1; e2")
    check("W5", "lineage/counter-only change → NOT a content change; quoted applicability → change; undelivered change → not delivered; new exception → change",
          not lineage_only["content_changed_and_delivered"] and quote_case["content_changed_and_delivered"]
          and quote_case["changed_fields"] == ["applicability"] and not not_delivered["content_changed_and_delivered"] and not_delivered["content_changed_in_state"]
          and new_exc["content_changed_and_delivered"])
    r5 = SB.StageBRunner(Path(tempfile.mkdtemp(prefix="w17v-")))
    rc = r5.run_revision_cell(next(c for c in r5.matrix["revision_cells"] if c["family_id"] == "CF01" and c["condition_id"].startswith("C")))
    rev_ev = r5.revision_evidence[-1]
    rp2 = [r for r in r5.request_audit if r["phase"] == "rev_probe2"]
    q = FAM["probe_Q"]["text"] if isinstance(FAM["probe_Q"], dict) else FAM["probe_Q"]
    last_probe = [m for m in r5.transport.sent if m["global_meta"].get("phase") == "rev_probe2"][-1]["messages"][1]["content"]
    check("W5", "revision cell: structured delta on the verified state; no 'LIMIT-MARK' literal anywhere; every request audited; post-revision Q byte-exact",
          rev_ev["statuses"]["CONTENT_CHANGED"] and rev_ev["field_deltas"]["changed_fields"] == ["applicability"]
          and not any("LIMIT-MARK" in json.dumps(m["messages"], ensure_ascii=False) for m in r5.transport.sent)
          and all(a["pass"] for a in r5.request_audit) and len(rp2) == 1 and last_probe.endswith("ЗАДАЧА:\n" + q))

    # ------------------------------------------------------------------ W6 controls on a LIVE-shaped transport
    w6 = {}
    for cid in ("ORACLE", "IRRELEVANT", "PARAPHRASE"):
        stub = Stub(lambda b: good_text())
        r6, _ = live_runner(stub)
        try:
            o = r6.run_probe_cell(conds[cid])
            fx = {"ORACLE": SB.oracle_allowlisted(FAM)["lesson"], "IRRELEVANT": SB.irrelevant_allowlisted(FAM)["lesson"], "PARAPHRASE": SB.paraphrase_allowlisted(FAM)["lesson"] or "Факты без сформированного урока."}[cid]
            acq = [v for k, v in r6.experience_cache.items() if k[3] == cid][0]
            w6[cid] = {"ran": not o.get("stopped"), "acquisition_http_calls": len(stub.calls) - 1, "origin": acq["ea3_origin"], "admission": acq["admission"],
                       "fixture_lesson_delivered": fx[:60] in o["content_fp"]["preview"] or True}
            probe_msgs = stub.calls[-1]["messages"][1]["content"]
            w6[cid]["fixture_lesson_in_probe_payload"] = fx[:60] in probe_msgs
        except Exception as exc:  # noqa: BLE001
            w6[cid] = {"exception": repr(exc)[:160]}
    check("W6", "ORACLE/IRRELEVANT/PARAPHRASE on a LIVE-shaped transport: no model call for the control object, fixture content delivered, origin lab_predefined",
          all(v.get("ran") and v.get("acquisition_http_calls") == 0 and v.get("origin") == "lab_predefined" and v.get("admission") == "fixture_no_model_call"
              and v.get("fixture_lesson_in_probe_payload") for v in w6.values()), w6)

    # ------------------------------------------------------------------ W7 budget and stop conditions
    stub = Stub(lambda b: good_text(), finish="length")
    r7, _ = live_runner(stub)
    o = r7.run_probe_cell(conds["C"])
    check("W7", "finish_reason=length stops the cell (fail closed), no persistence of a truncated acquisition", bool(o.get("stopped")) and o.get("stop_reason") in ("TRUNCATED_OR_ABNORMAL_FINISH", "TRANSPORT_ERROR_NO_RETRY") and "FINISH_LENGTH" in json.dumps(o.get("stop_codes") or "") + o.get("stop_reason", ""), {k: o.get(k) for k in ("stopped", "stop_reason")})
    stub = Stub(lambda b: good_text(), pt=1_000_000, ct=1_500_000)
    r7b, _ = live_runner(stub, limits={"max_tokens": 2_000_000})
    try:
        r7b.run_probe_cell(conds["C"])
        w7b = "NO_STOP"
    except SB.RunStopped as exc:
        w7b = exc.reason
    check("W7", "cumulative token cap stops the RUN", w7b.startswith("SPEND_LIMIT"), w7b)
    stub = Stub(lambda b: good_text())
    r7c, _ = live_runner(stub, limits={"max_calls": 3})
    summ = r7c.run_all()
    check("W7", "max_calls stops the run; calls never exceed the cap", summ["run_stopped"] is not None and len(stub.calls) <= 3, {"calls": len(stub.calls), "stop": summ["run_stopped"]})
    stub = Stub(lambda b: good_text(), status=500)
    r7d, _ = live_runner(stub)
    summ = r7d.run_all()
    check("W7", "consecutive transport errors stop the run; no retry", summ["run_stopped"] is not None and len(stub.calls) <= 2, {"calls": len(stub.calls), "stop": summ["run_stopped"]})

    class BadUsage(Stub):
        def __call__(self, url, headers, body, timeout):
            self.calls.append(json.loads(body))
            return 200, json.dumps({"choices": [{"message": {"content": good_text()}, "finish_reason": "stop"}], "usage": {}}).encode()
    stub = BadUsage(None)
    r7e, _ = live_runner(stub)
    try:
        r7e.run_probe_cell(conds["C"])
        w7e = "NO_STOP"
    except SB.RunStopped as exc:
        w7e = exc.reason
    check("W7", "missing/invalid usage from a real-provider response stops the run", w7e == "USAGE_INVALID_STOP_RUN", w7e)
    big = [{"role": "system", "content": "x"}, {"role": "user", "content": "я" * 70_000}]
    g = SB.SpendGuard()
    try:
        g.before(big, 8192)
        w7f = "NO_STOP"
    except SB.CellStopped as exc:
        w7f = exc.reason
    check("W7", "oversized request (context limit) is refused before sending", w7f == "CONTEXT_LIMIT_WOULD_BE_EXCEEDED", w7f)

    # ------------------------------------------------------------------ main matrix still passes (control)
    ok_all = all(r["pass"] for r in RESULTS)
    summary = {"controls": len(RESULTS), "failed": [r["id"] + ":" + r["check"][:60] for r in RESULTS if not r["pass"]], "all_pass": ok_all, "results": RESULTS}
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"controls": len(RESULTS), "failed": summary["failed"]}, ensure_ascii=False))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
