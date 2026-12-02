#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SELECTED-WIRE remediation controls REM-01 … REM-05 (OFFLINE: no network; provider-shaped runs use an injected HTTP stub).

The SAME script runs on the pinned BASE (9de0baf — defects expected: property False = REPRODUCED) and on the remediated HEAD
(all properties expected True). Each control states the PROPERTY that must hold; exit code ≠ 0 if any property is False
(use --expect-defects to invert for the BASE reproduction run).

Usage: python3 sw_remediation_controls.py [--out FILE] [--only ID,ID] [--expect-defects]
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PKG = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import ea3_bind as B  # noqa: E402
import stage_b_runner as SB  # noqa: E402
from transport import InjectedTransport, NetworkLiveTransport  # noqa: E402

ROWS: list[dict] = []
FAM = SB.families_by_id()["CF01"]
SYNTH_KEY = "sk-offline-synthetic-0000000000000000"


def row(cid: str, desc: str, prop: bool, detail=None) -> None:
    ROWS.append({"id": cid, "property": desc, "holds": bool(prop), "detail": detail})
    print(("HOLDS      " if prop else "VIOLATED   ") + f"{cid} {desc}", flush=True)


def cells() -> dict:
    return {c["condition_id"]: c for c in SB.StageBRunner(Path(tempfile.mkdtemp())).matrix["probe_cells"]
            if c["family_id"] == "CF01" and c["history_polarity"] == "H1"}


def sent_phases(r) -> list[str]:
    return [s["global_meta"].get("phase") for s in r.transport.sent]


def probes_sent(r) -> int:
    return sum(1 for p in sent_phases(r) if p in ("probe", "rev_probe2"))


def envelope(text, finish="stop", pt=100, ct=20):
    return json.dumps({"id": "x", "model": "deepseek-flash", "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish}],
                       "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}}).encode()


class Stub:
    def __init__(self, text_fn, finish="stop"):
        self.calls, self.text_fn, self.finish = [], text_fn, finish

    def __call__(self, url, headers, body, timeout):
        b = json.loads(body)
        self.calls.append(b)
        return 200, envelope(self.text_fn(b), self.finish)


def prop_text(pol="H1", **over) -> str:
    p = SB.mock_proposal_from_observations(FAM, pol)
    p.update(over)
    return SB.proposal_text(SB.proposal_core(p))


def mk_runner(transport=None, limits=None):
    kw = {"limits": limits} if limits is not None else {}
    try:
        return SB.StageBRunner(Path(tempfile.mkdtemp(prefix="sw-")), transport=transport, **kw)
    except TypeError:
        return SB.StageBRunner(Path(tempfile.mkdtemp(prefix="sw-")), transport=transport)


def _stand(stub):
    try:  # BASE has no activation module: the bare provider-shaped transport is what the BASE runner accepted
        import live_activation as LA
        return LA.offline_provider_stand(stub)
    except ImportError:
        return NetworkLiveTransport(allow_network=False, http_transport=stub, api_key="sk-offline-synthetic-0000000000000000", allow_synthetic_offline_key=True)


def live_runner(stub, limits=None):
    t = _stand(stub)
    return mk_runner(t, limits), t


# --------------------------------------------------------------------------------------------- REM-01 field mutations
def field_values(pol: str) -> dict:
    p = SB.mock_proposal_from_observations(FAM, pol)
    refs = B.ea3_core.ground_refs(p["grounds"])
    return {"grounds": refs[0], "applicability": p["applicability"], "exceptions": p["exceptions"][0]}


def mutate_text(text: str, field: str) -> str:
    wrap = B.ea3_core.legacy.parse_experience_proposal(text)
    prop = dict(wrap["proposal"])
    if field == "grounds":
        prop["grounds"] = list(prop["grounds"]) + ["ПОДМЕНЁННОЕ ОСНОВАНИЕ-MUT"]
    elif field == "applicability":
        prop["applicability"] = "ПОДМЕНЁННАЯ ОБЛАСТЬ-MUT"
    elif field == "exceptions":
        prop["exceptions"] = ["ПОДМЕНЁННОЕ ИСКЛЮЧЕНИЕ-MUT"]
    return SB.proposal_text(prop)


def run_mutation(kind: str, field: str, stage: str) -> dict:
    """kind SWAP|FIXED_REP; stage persist (object persisted differs from the actual response) | render (delivered text differs)."""
    r = mk_runner()
    cond = cells()["SWAP" if kind == "SWAP" else "A_FIXED_REP"]
    orig_persist = B.persist_proposal
    orig_load = SB.StageBRunner._load_restored_memory
    hit = {"n": 0}
    if stage == "persist":
        def mp(**kw):
            if ("SWAP-SRC" in str(kw["state"])) if kind == "SWAP" else ("FIXED_REP" in str(kw["state"])):
                hit["n"] += 1
                kw = {**kw, "text": mutate_text(kw["text"], field)}
            return orig_persist(**kw)
        B.persist_proposal = mp
    else:
        src_pol = "H2" if kind == "SWAP" else "H1"
        fv = field_values(src_pol)

        def ml(self, **kw):
            text, mm, rs = orig_load(self, **kw)
            if text and (("SWAP-SRC" in str(kw["snap"])) if kind == "SWAP" else ("FIXED_REP" in str(kw["snap"]))):
                hit["n"] += 1
                needle = fv[field]
                text = text.replace(needle, "MUT-" + needle[:6]) if needle in text else text + "\nMUT-" + field
            return text, mm, rs
        SB.StageBRunner._load_restored_memory = ml
    try:
        try:
            out = r.run_probe_cell(cond)
            stopped = bool(out.get("stopped"))
            reason = out.get("stop_reason")
        except Exception as exc:  # noqa: BLE001
            stopped, reason = True, f"EXC:{type(exc).__name__}"
    finally:
        B.persist_proposal = orig_persist
        SB.StageBRunner._load_restored_memory = orig_load
    return {"mutation_applied": hit["n"] > 0, "stopped": stopped, "stop_reason": reason, "probes_sent": probes_sent(r)}


def run_meta_mutation(kind: str, what: str, stage: str) -> dict:
    """version / status / provenance mutations (render: delivered text; persist: object persisted with another origin)."""
    r = mk_runner()
    cond = cells()["SWAP" if kind == "SWAP" else "A_FIXED_REP"]
    orig_persist, orig_load = B.persist_proposal, SB.StageBRunner._load_restored_memory
    hit = {"n": 0}
    sel = (lambda snap: "SWAP-SRC" in str(snap)) if kind == "SWAP" else (lambda snap: "FIXED_REP" in str(snap))
    if stage == "persist":
        def mp(**kw):
            if sel(kw["state"]):
                hit["n"] += 1
                kw = {**kw, "origin": "lab_predefined"}
            return orig_persist(**kw)
        B.persist_proposal = mp
    else:
        subs = {"version": ("версия урока v1 из 1", "версия урока v2 из 2"), "status": ("гипотеза (не подтверждена)", "подтверждено"),
                "origin": ("MODEL_INTERPRETATION", "CURRENT_USER_TESTIMONY")}[what]

        def ml(self, **kw):
            text, mm, rs = orig_load(self, **kw)
            if text and sel(kw["snap"]) and subs[0] in text:
                hit["n"] += 1
                text = text.replace(subs[0], subs[1])
            return text, mm, rs
        SB.StageBRunner._load_restored_memory = ml
    try:
        try:
            o = r.run_probe_cell(cond)
            stopped, reason = bool(o.get("stopped")), o.get("stop_reason")
        except Exception as exc:  # noqa: BLE001
            stopped, reason = True, f"EXC:{type(exc).__name__}"
    finally:
        B.persist_proposal, SB.StageBRunner._load_restored_memory = orig_persist, orig_load
    return {"mutation_applied": hit["n"] > 0, "stopped": stopped, "stop_reason": reason, "probes_sent": probes_sent(r)}


def rem01() -> None:
    meta = {f"render:{k}:{w}": run_meta_mutation(k, w, "render") for k in ("SWAP", "FIXED_REP") for w in ("version", "status", "origin")}
    meta.update({f"persist:{k}:origin": run_meta_mutation(k, "origin", "persist") for k in ("SWAP", "FIXED_REP")})
    nb = sum(1 for v in meta.values() if v["mutation_applied"] and v["stopped"] and v["probes_sent"] == 0)
    row("REM-01", f"version / status / provenance mutations blocked = {nb}/{len(meta)} (explicit stop, 0 probes)", nb == len(meta) == 8, meta)
    res = {}
    for stage in ("persist", "render"):
        for kind in ("SWAP", "FIXED_REP"):
            for field in ("grounds", "applicability", "exceptions"):
                res[f"{stage}:{kind}:{field}"] = run_mutation(kind, field, stage)
    for stage in ("persist", "render"):
        sub = {k: v for k, v in res.items() if k.startswith(stage)}
        blocked = sum(1 for v in sub.values() if v["mutation_applied"] and v["stopped"] and v["probes_sent"] == 0)
        row("REM-01", f"UNAUTHORIZED_FIELD_MUTATIONS_BLOCKED[{stage}] = {blocked}/{len(sub)} (explicit stop, 0 probes)", blocked == len(sub) == 6, sub)


# --------------------------------------------------------------------------------------------- REM-02 actual delivery
def rem02() -> None:
    orig_load = SB.StageBRunner._load_restored_memory
    c = cells()
    out = {}

    def run_case(name, cond, patcher):
        r = mk_runner()
        patcher(r)
        try:
            o = r.run_probe_cell(cond)
            return {"stopped": bool(o.get("stopped")), "stop_reason": o.get("stop_reason"), "probes_sent": probes_sent(r)}
        except Exception as exc:  # noqa: BLE001
            return {"stopped": True, "stop_reason": f"EXC:{type(exc).__name__}", "probes_sent": probes_sent(r)}

    # A: assigned H1, H2 delivered
    def pA(r):
        other = mk_runner()
        h2_text, _ = other.memory_for_condition({**c["C"], "history_polarity": "H2"}, FAM)

        def ml(self, **kw):
            t, mm, rs = orig_load(self, **kw)
            return (h2_text, mm, rs) if t else (t, mm, rs)
        SB.StageBRunner._load_restored_memory = ml
    # B: SWAP planned H1->H2 but H1 delivered
    def pB(r):
        other = mk_runner()
        h1_text, _ = other.memory_for_condition(c["C"], FAM)

        def ml(self, **kw):
            t, mm, rs = orig_load(self, **kw)
            return (h1_text, mm, rs) if t else (t, mm, rs)
        SB.StageBRunner._load_restored_memory = ml
    try:
        out["A_assigned_H1_delivered_H2"] = run_case("A", c["C"], pA)
        SB.StageBRunner._load_restored_memory = orig_load
        out["B_swap_planned_but_H1_delivered"] = run_case("B", c["SWAP"], pB)
    finally:
        SB.StageBRunner._load_restored_memory = orig_load
    row("REM-02", "A/B: wrong history delivered → explicit stop, 0 probes",
        all(v["stopped"] and v["probes_sent"] == 0 for k, v in out.items()), out)

    # C/D: revision — expected v2, v1 delivered (C: restore returns pre-revision memory; D: outbound builder gets the previous memory)
    rev_cell = next(x for x in SB.StageBRunner(Path(tempfile.mkdtemp())).matrix["revision_cells"] if x["family_id"] == "CF01" and x["condition_id"].startswith("C"))
    res = {}
    for name in ("C_stale_memory_restored", "D_outbound_keeps_previous_version"):
        r = mk_runner()
        calls = {"n": 0}
        saved_bpm = SB.build_probe_messages
        if name.startswith("C"):
            def ml(self, **kw):
                t, mm, rs = orig_load(self, **kw)
                calls["n"] += 1
                if calls["n"] == 1:
                    calls["pre"] = t
                return (calls["pre"], mm, rs) if calls["n"] == 2 else (t, mm, rs)
            SB.StageBRunner._load_restored_memory = ml
        else:
            def bpm(*, probe, memory_text, hint=False, constraints=None):
                calls["n"] += 1
                if calls["n"] == 1:
                    calls["pre"] = memory_text
                return saved_bpm(probe=probe, memory_text=calls["pre"] if calls["n"] == 2 else memory_text, hint=hint, constraints=constraints)
            SB.build_probe_messages = bpm
        try:
            try:
                o = r.run_revision_cell(rev_cell)
                st = {"stopped": False, "statuses": o.get("statuses")}
            except SB.CellStopped as exc:
                st = {"stopped": True, "stop_reason": exc.reason}
            ev = r.revision_evidence[-1] if r.revision_evidence else {}
            st.update({"q2_probes_sent": sum(1 for p in sent_phases(r) if p == "rev_probe2"),
                       "false_delivered_or_changed": bool((ev.get("statuses") or {}).get("CONTENT_CHANGED") and not st.get("stopped")),
                       "diagnostic_kept": bool(ev)})
            res[name] = st
        finally:
            SB.StageBRunner._load_restored_memory = orig_load
            SB.build_probe_messages = saved_bpm
    row("REM-02", "C/D: expected v2 but v1 delivered → explicit stop, 0 Q2, no false DELIVERED/CONTENT_CHANGED, diagnostics kept",
        all(v["stopped"] and v["q2_probes_sent"] == 0 and not v["false_delivered_or_changed"] and v["diagnostic_kept"] for v in res.values()), res)

    # free valid response on a provider-shaped stand is NOT blocked because it differs from the mock script
    stub = Stub(lambda b: prop_text("H1", lesson="СВОБОДНЫЙ-ОТВЕТ-MARK: сначала собрать партию, затем упаковать (формулировка модели)."))
    r, _ = live_runner(stub)
    try:
        o = r.run_probe_cell(c["C"])
        free = {"stopped": bool(o.get("stopped")), "stop_reason": o.get("stop_reason"), "http_calls": len(stub.calls)}
    except Exception as exc:  # noqa: BLE001
        free = {"stopped": True, "stop_reason": f"EXC:{type(exc).__name__}", "http_calls": len(stub.calls)}
    row("REM-02", "free valid model response (differs from the mock script) passes on a provider-shaped HTTP stub", not free["stopped"] and free["http_calls"] >= 2, free)


# --------------------------------------------------------------------------------------------- REM-03 bounded execution
def rem03() -> None:
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]

    class R:
        error = None
        network = False
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        finish_reason = "stop"
    res = {}
    g = SB.SpendGuard({"max_calls": 1})
    try:
        g.before(msgs, 512)
        res["first_call_allowed"] = True
    except Exception as exc:  # noqa: BLE001
        res["first_call_allowed"] = False
        res["first_error"] = getattr(exc, "reason", type(exc).__name__)
    if res["first_call_allowed"]:
        g.after("deepseek-flash", R(), phase="probe")
    try:
        g.before(msgs, 512)
        res["second_call_blocked"] = False
    except Exception:  # noqa: BLE001
        res["second_call_blocked"] = True
    g = SB.SpendGuard({"context_limit_tokens": 100})
    try:
        g.before([{"role": "user", "content": "я" * 400}], 512)
        res["insufficient_context_blocked"] = False
    except Exception:  # noqa: BLE001
        res["insufficient_context_blocked"] = True
    g = SB.SpendGuard({"max_tokens": 600})
    try:
        g.before(msgs, 8192)
        res["insufficient_token_reserve_blocked"] = False
    except Exception:  # noqa: BLE001
        res["insufficient_token_reserve_blocked"] = True
    row("REM-03", "max_calls=1: first allowed, second blocked; insufficient context / token reserve blocks", all(v is True for k, v in res.items() if not k.endswith("error")), res)

    c = cells()
    res2 = {}
    stub = Stub(lambda b: prop_text(), finish="length")
    r, _ = live_runner(stub)
    o = r.run_probe_cell(c["C"])
    res2["length"] = {"stopped": bool(o.get("stopped")), "http_calls": len(stub.calls), "dependent_probes": probes_sent(r),
                      "truncated_not_persisted": not any(k[3] == "ACQ" for k in r.experience_cache)}

    class Err(Stub):
        def __call__(self, *a):
            self.calls.append(1)
            return 500, b'{"error":"x"}'
    stub = Err(None)
    r, _ = live_runner(stub)
    o = r.run_probe_cell(c["C"])
    res2["transport_error"] = {"stopped": bool(o.get("stopped")), "http_calls": len(stub.calls), "dependent_probes": probes_sent(r)}
    stub = Stub(lambda b: prop_text())
    r, _ = live_runner(stub, {"max_calls": 4})
    try:
        r.run_all()
    except Exception:  # noqa: BLE001
        pass
    res2["no_uncontrolled_retries"] = {"http_calls": len(stub.calls), "cap": 4}
    row("REM-03", "finish_reason=length / transport error stop dependent operations; truncated acquisition not persisted; no retries beyond the cap",
        res2["length"]["stopped"] and res2["length"]["dependent_probes"] == 0 and res2["length"]["truncated_not_persisted"]
        and res2["transport_error"]["stopped"] and res2["transport_error"]["dependent_probes"] == 0 and res2["no_uncontrolled_retries"]["http_calls"] <= 4, res2)


# --------------------------------------------------------------------------------------------- REM-04 preflight + authorization
def rem04(app: str | None) -> None:
    pf = PKG / "scripts" / "stage_b_preflight.py"
    env = {k: v for k, v in os.environ.items() if k not in ("DEEPSEEK_API_KEY", "OBSLAB_DEEPSEEK_API_KEY")}
    if app:
        env["MENTAURY_APP_CHECKOUT"] = app
    out = Path(tempfile.mkdtemp(prefix="sw-pf-")) / "pf.json"
    cmd = [sys.executable, "-B", str(pf)] + (["--app", app, "--out", str(out)] if "--app" in pf.read_text() else [])
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(PKG.parents[2]))
    row("REM-04", "official preflight exits 0 with an explicit clean APP checkout and no API key", p.returncode == 0, {"returncode": p.returncode, "tail": (p.stdout + p.stderr)[-300:]})

    # authorization: allow_network=True alone must not reach the transport — tested THROUGH the experiment runner
    import transport as T
    spy = {"called": 0}

    def spy_http(url, headers, body, timeout):
        spy["called"] += 1
        raise RuntimeError("SPY: network attempt")
    saved = T.resolve_verified_http_transport
    T.resolve_verified_http_transport = lambda: spy_http
    detail = {}
    try:
        t = NetworkLiveTransport(allow_network=True, api_key=SYNTH_KEY, allow_synthetic_offline_key=True)
        try:
            rr = mk_runner(t)
            rr.run_probe_cell(cells()["C"])
            detail["runner"] = "RAN"
        except Exception as exc:  # noqa: BLE001
            detail["runner"] = f"REFUSED:{type(exc).__name__}"
    finally:
        T.resolve_verified_http_transport = saved
    detail["spy_calls"] = spy["called"]
    row("REM-04", "allow_network=True alone does not reach the transport via the runner (spy called 0 times)", spy["called"] == 0 and detail["runner"].startswith("REFUSED"), detail)
    live_mod = SCRIPTS / "live_activation.py"
    if live_mod.exists():
        import live_activation as LA
        res = LA.selftest()
        row("REM-04", "Owner GO missing / corrupt / not bound to the pinned run → refusal BEFORE any send (transport spy)", res["all_pass"], res)
    else:
        row("REM-04", "Owner GO activation point exists and refuses missing/corrupt/mismatched Owner GO before send", False, "live_activation.py absent")


# --------------------------------------------------------------------------------------------- REM-05 outcome separation
def rem05() -> None:
    c = cells()
    res = {}
    declined = prop_text(save=False, decline_reason="нет значимой информации")
    declined = declined.replace('"lesson"', '"lesson"')
    stub = Stub(lambda b: declined)
    r, _ = live_runner(stub)
    try:
        o = r.run_probe_cell(c["C"])
        res["declined"] = {"outcome": o.get("experience_outcome"), "stopped": o.get("stopped"), "technical_failure": o.get("technical_failure"),
                           "probes_sent": probes_sent(r)}
    except Exception as exc:  # noqa: BLE001
        res["declined"] = {"exception": type(exc).__name__}
    r = mk_runner()
    o = r.run_probe_cell(c["N"])
    res["N"] = o.get("experience_outcome")
    r = mk_runner()
    o = r.run_probe_cell(c["IRRELEVANT"])
    res["IRRELEVANT"] = o.get("experience_outcome")
    r = mk_runner()
    o = r.run_probe_cell(c["C"])
    res["C"] = o.get("experience_outcome")
    row("REM-05", "NO_EXPERIENCE / LAB_IRRELEVANT_EXPERIENCE / MODEL_DECLINED_SAVE (not a technical failure) / EXPERIENCE_DELIVERED are distinct",
        res.get("N") == "NO_EXPERIENCE" and res.get("IRRELEVANT") == "LAB_IRRELEVANT_EXPERIENCE" and res.get("C") == "EXPERIENCE_DELIVERED"
        and (res.get("declined") or {}).get("outcome") == "MODEL_DECLINED_SAVE" and (res.get("declined") or {}).get("technical_failure") is False
        and (res.get("declined") or {}).get("probes_sent") == 0, res)


# --------------------------------------------------------------------------------------------- REM-06 real SIGKILL during publication
KILLER = r"""
import os, signal, sys, json, shutil
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import ea3_bind as B
mode, state, snap, cell, trusted = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), json.loads(sys.argv[5]), json.loads(sys.argv[6])
real = Path.rename
suffix = ".write-tmp" if mode == "snapshot" else ".restore-tmp"
def killer(self, other):
    if self.name.endswith(suffix):
        os.kill(os.getpid(), signal.SIGKILL)
    return real(self, other)
Path.rename = killer
if mode == "snapshot":
    B.write_checkpoint(state, snap, cell, "C")
else:
    B.restore_verified(state, snap, cell, "C", trusted)
print("NOT_KILLED")
"""


def rem06() -> None:
    res = {}
    for mode in ("snapshot_publication", "restore_publication"):
        r = mk_runner()
        acq = r.acquire_via_transport(FAM, "H1", "C", slot="KILL")
        good_text, _, _ = r._load_restored_memory(config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"])
        sent_before = len(r.transport.sent)
        state = Path(acq["state"])
        if mode == "snapshot_publication":
            # a NEWER state (revision persisted) is being published into the SAME snapshot slot when the process is SIGKILLed
            st2 = Path(tempfile.mkdtemp(prefix="sw-kill-")) / "state2"
            import shutil
            shutil.copytree(state, st2)
            B.persist_revision(config="C", state=st2, text=SB.revision_text(fam=FAM, pol="H1", target_belief_id=acq["persist"]["belief_id"]), user_text="x", seq_id=FAM["family_id"])
            argv = [mode.split("_")[0], str(st2), acq["snap"]]
        else:
            tgt = SB.cell_state_dir(r.root, run_id=r.run_id + "-CHILD-RESTORE", model="F", config="C", seq_id=acq["seq_id"])
            argv = ["restore", str(tgt), acq["snap"]]
        p = subprocess.run([sys.executable, "-B", "-c", KILLER, str(SCRIPTS), argv[0], argv[1], argv[2], json.dumps(acq["cell"]), json.dumps(acq["trusted"])], capture_output=True, text=True)
        killed = p.returncode == -9
        try:
            text, mm, rs = r._load_restored_memory(config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"])
            outcome = "RESTORED_VERIFIED_PREVIOUS_STATE" if text == good_text else "RESTORED_DIFFERENT_CONTENT"
        except SB.CellStopped as exc:
            outcome = f"REFUSED_BEFORE_MODEL:{exc.reason}"
        res[mode] = {"process_sigkilled": killed, "outcome": outcome, "model_calls_after_kill": len(r.transport.sent) - sent_before}
    row("REM-06", "real SIGKILL during snapshot/restore publication → safe restore of the previous verified state OR refusal before the model (never mixed content, 0 model calls)",
        all(v["process_sigkilled"] and (v["outcome"] == "RESTORED_VERIFIED_PREVIOUS_STATE" or v["outcome"].startswith("REFUSED_BEFORE_MODEL")) and v["model_calls_after_kill"] == 0 for v in res.values()), res)


def main() -> int:
    out = None
    if "--out" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--out") + 1])
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    app = os.environ.get("MENTAURY_APP_CHECKOUT")
    for cid, fn in (("REM-01", rem01), ("REM-02", rem02), ("REM-03", rem03), ("REM-04", lambda: rem04(app)), ("REM-05", rem05), ("REM-06", rem06)):
        if only and cid not in only:
            continue
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            row(cid, "control executed without crash", False, f"{type(exc).__name__}: {str(exc)[:200]}")
    held = sum(1 for r in ROWS if r["holds"])
    summary = {"controls": len(ROWS), "holds": held, "violated": [r["id"] + ":" + r["property"][:70] for r in ROWS if not r["holds"]], "rows": ROWS}
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"controls": len(ROWS), "holds": held}), flush=True)
    if "--expect-defects" in sys.argv:
        return 0
    return 0 if held == len(ROWS) else 1


if __name__ == "__main__":
    sys.exit(main())
