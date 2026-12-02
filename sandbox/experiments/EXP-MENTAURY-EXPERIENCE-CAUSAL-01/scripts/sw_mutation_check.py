#!/usr/bin/env python3
"""Mutation check of the REM-01..05 controls: each disabled protection must make the targeted control FAIL (non-tautology)."""
import json, sys, io, contextlib
from pathlib import Path
sys.argv = [sys.argv[0]] + sys.argv[1:]
import sw_remediation_controls as C
SB, B = C.SB, C.B
import live_activation as LA

def run(ids):
    C.ROWS.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        for cid in ids:
            {"REM-01": C.rem01, "REM-02": C.rem02, "REM-03": C.rem03, "REM-05": C.rem05, "REM-04": lambda: C.rem04(__import__("os").environ["MENTAURY_APP_CHECKOUT"])}[cid]()
    return [r for r in C.ROWS if not r["holds"]]

def _any_cls():
    base = SB.live_activation.AuthorizedTransport
    meta = type("M", (type,), {"__instancecheck__": lambda cls, inst: True})
    return meta("AnyTransport", (base,), {})


def noop_verify(self, messages, expect, meta): return None
MUT = {
 "M1_outbound_verification_disabled": ("REM-02", lambda: setattr(SB.StageBRunner, "_verify_outbound", noop_verify)),
 "M2_field_comparison_disabled": ("REM-01", lambda: setattr(B, "compare_object", lambda e, p: [])),
 "M3_guard_double_counts_first_call": ("REM-03", None),
 "M4_bare_network_flag_accepted": ("REM-04", lambda: setattr(SB.live_activation, "AuthorizedTransport", type("Any", (SB.live_activation.AuthorizedTransport,), {}) if False else _any_cls())),
 "M5_script_comparison_for_provider_stand": ("REM-02", None),
 "M6_declined_save_treated_as_failure": ("REM-05", None),
}
out = {}
orig_before = SB.SpendGuard.before
for name, (cid, patch) in MUT.items():
    saved = {k: getattr(SB.StageBRunner, k) for k in ("_verify_outbound", "_finish_acquisition")}
    saved_cmp, saved_auth, saved_notsaved = B.compare_object, SB.live_activation.AuthorizedTransport, SB.ExperienceNotSaved
    try:
        if name.startswith("M3"):
            def before(self, messages, max_tokens):
                self.calls += 1
                try: return orig_before(self, messages, max_tokens)
                finally: self.calls -= 1
            SB.SpendGuard.before = before
        elif name.startswith("M5"):
            orig_fin = SB.StageBRunner._finish_acquisition
            def fin(self, **kw):
                if type(self.transport).__name__ == "AuthorizedTransport":  # only the provider-shaped stand is affected (script comparison wrongly applied)
                    kw["scripted_hash"] = "x" * 64
                    saved_t = self.transport
                    self.transport = SB.InjectedTransport()
                    try: return orig_fin(self, **kw)
                    finally: self.transport = saved_t
                return orig_fin(self, **kw)
            SB.StageBRunner._finish_acquisition = fin
        elif name.startswith("M6"):
            class NS(SB.CellStopped): outcome = "PERSISTENCE_FAILED"
            SB.ExperienceNotSaved = NS
        else:
            patch()
        failed = run([cid])
        out[name] = {"control": cid, "detected": bool(failed), "failed_properties": [f["property"][:70] for f in failed]}
    except Exception as exc:
        out[name] = {"control": cid, "detected": True, "exception": type(exc).__name__}
    finally:
        for k, v in saved.items(): setattr(SB.StageBRunner, k, v)
        B.compare_object, SB.live_activation.AuthorizedTransport, SB.ExperienceNotSaved = saved_cmp, saved_auth, saved_notsaved
        SB.SpendGuard.before = orig_before
        SB.StageBRunner._finish_acquisition = saved["_finish_acquisition"]
print(json.dumps(out, ensure_ascii=False, indent=1))
sys.exit(0 if all(v["detected"] for v in out.values()) else 1)
