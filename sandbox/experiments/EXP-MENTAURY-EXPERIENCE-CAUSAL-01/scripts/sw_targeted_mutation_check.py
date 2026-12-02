#!/usr/bin/env python3
"""Mutation check of the TARGETED controls (P0-01, P0-02): each disabled protection must make the targeted control FAIL.
Expected-survivor logic is explicit: the Owner-GO binding has TWO layers (runner bind + transport enforcement); disabling ONE layer must be
caught by the control that belongs to that layer; disabling BOTH must be caught by the behavioural controls."""
import contextlib, io, json, sys
sys.argv = [sys.argv[0]]
import sw_targeted_controls as T
import live_activation as LA
B, SB = T.B, T.SB

def run(fns):
    T.ROWS.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for f in fns:
            f()
    return [r["property"][:90] for r in T.ROWS if not r["holds"]]

def substring_block(expected, block):  # the pre-remediation behaviour
    if not expected: return []
    if expected.get("none"): return [] if block == "" else ["X"]
    t = block or ""
    codes = []
    for f in ("lesson_full", "applicability"):
        if expected.get(f) and expected[f] not in t: codes.append(f)
    for e in expected.get("exceptions") or []:
        if e not in t: codes.append("exc")
    for r in expected.get("derivation_refs") or []:
        if r not in t: codes.append("ref")
    return codes

orig = dict(verify_block=B.verify_block, compare_object=B.compare_object, bind_run=LA.AuthorizedTransport.bind_run, complete=LA.AuthorizedTransport.complete,
            load=SB.StageBRunner._load_restored_memory)
def reset():
    B.verify_block, B.compare_object = orig["verify_block"], orig["compare_object"]
    LA.AuthorizedTransport.bind_run, LA.AuthorizedTransport.complete = orig["bind_run"], orig["complete"]
    SB.StageBRunner._load_restored_memory = orig["load"]

def m_prov_ref():
    oc = orig["compare_object"]
    B.compare_object = lambda e, p: [c for c in oc(e, p) if c != "FIELD_MISMATCH:provenance_ref"]
def m_restored_unchecked():
    SB.StageBRunner._load_restored_memory = lambda self, **kw: orig["load"](self, **{**kw, "expected": None})
def m_bind_off():
    LA.AuthorizedTransport.bind_run = lambda self, *, run_id, model_id, limits: dict(limits or {})
def m_transport_off():
    oc = orig["complete"]
    def complete(self, request):
        stand = self.stand; self.stand = True
        try: return oc(self, request)
        finally: self.stand = stand
    LA.AuthorizedTransport.complete = complete

MUT = [
 ("T1_substring_block_verification", lambda: setattr(B, "verify_block", substring_block), [T.p01_substitutions, T.p01_revision]),
 ("T2_provenance_ref_not_compared", m_prov_ref, [T.p01_provenance]),
 ("T3_restored_record_not_inspected", m_restored_unchecked, [T.p01_provenance]),
 ("T4_runner_go_binding_off(layer1)", m_bind_off, [T.p02]),
 ("T5_transport_go_enforcement_off(layer2)", m_transport_off, [T.p02]),
 ("T6_both_go_layers_off", lambda: (m_bind_off(), m_transport_off()), [T.p02]),
]
out = {}
for name, patch, fns in MUT:
    try:
        patch()
        failed = run(fns)
        out[name] = {"detected": bool(failed), "failed_properties": failed}
    except Exception as e:
        out[name] = {"detected": True, "exception": type(e).__name__}
    finally:
        reset()
print(json.dumps(out, ensure_ascii=False, indent=1))
sys.exit(0 if all(v["detected"] for v in out.values()) else 1)
