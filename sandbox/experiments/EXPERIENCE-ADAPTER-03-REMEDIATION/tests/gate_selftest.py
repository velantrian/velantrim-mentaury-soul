"""Self-test of the two drivers' GATES (findings T01/T02): a process that writes its result files successfully must still
exit non-zero when a verdict is bad.

  G1  regression driver: an injected predicate that FAILS on head            → exit 1 (and GATE.json = FAIL)
  G2  regression driver: an injected predicate that RAISES                    → exit 1 (label ERROR)
  G3  regression driver: all-good subset                                      → exit 0 (control)
  G4  mutation driver: a KILL-expected mutant that SURVIVES                    → exit 1
  G5  mutation driver: a mutant with a STALE SIGNATURE (the old M10 defect)    → counted as ERROR, NOT as a kill, exit 1
  G6  mutation driver: a mutant whose patched function is never called         → INERT, exit 1
  G7  mutation driver: a correct KILL mutant                                   → exit 0 (control)

Usage: MENTAURY_APP_CHECKOUT=<a8c41f83…> python3.13 -B gate_selftest.py <out_dir>   (exit 0 iff every gate behaves as declared)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import regression as G
import mutation_audit as M

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
results: dict[str, dict] = {}


def run_reg(only: list[str], sub: str) -> int:
    sys.argv = ["regression.py", str(OUT / sub), "--route", "head", "--only", ",".join(only)]
    return G.main()


def run_mut(mutants: list, sub: str) -> tuple[int, dict]:
    saved = M.MUTANTS
    M.MUTANTS = mutants
    sys.argv = ["mutation_audit.py", str(OUT / sub)]
    try:
        rc = M.main()
    finally:
        M.MUTANTS = saved
    return rc, json.loads((OUT / sub / "MUTATION_AUDIT.json").read_text())


# --- regression gates -----------------------------------------------------------------------------------------------
G.TESTS["ZZ_FAIL"] = ("feature", lambda route, root: (False, {"why": "injected failing predicate"}, "self-test"))


def _boom(route, root):
    raise RuntimeError("injected crash")


G.TESTS["ZZ_RAISE"] = ("feature", _boom)
results["G1_failing_predicate"] = {"exit": run_reg(["ZZ_FAIL"], "g1")}
results["G2_raising_predicate"] = {"exit": run_reg(["ZZ_RAISE"], "g2")}
results["G3_good_control"] = {"exit": run_reg(["F01", "A08"], "g3")}
for k in ("ZZ_FAIL", "ZZ_RAISE"):
    del G.TESTS[k]

# --- mutation gates -------------------------------------------------------------------------------------------------
good = ("Z_good_kill", M.m_budget_always_fits, ["B01"], "KILL")
survivor = ("Z_survivor", lambda: M.patch(G.dl, "budget_check", G.dl.budget_check), ["B01"], "KILL")  # called, but no behavioural change


def stale_signature():
    def bad(messages):  # the OLD M10 defect: fixed arity, the real call passes more arguments
        return G.dl.policy_problems  # never reached
    return M.patch(G.dl, "budget_check", bad)


stale = ("Z_stale_signature", stale_signature, ["B01"], "KILL")
inert = ("Z_inert", lambda: M.patch(G.dl, "never_called_helper_xyz", lambda *a, **k: None) if hasattr(G.dl, "never_called_helper_xyz") else _inert_ctx(), ["B01"], "KILL")


def _inert_ctx():
    import contextlib

    @contextlib.contextmanager
    def cm():
        yield  # patches nothing → HITS unchanged → INERT
    return cm()


rc, rep = run_mut([good], "g7")
results["G7_good_kill"] = {"exit": rc, "status": rep["mutants"][0]["status"]}
rc, rep = run_mut([survivor], "g4")
results["G4_survivor"] = {"exit": rc, "status": rep["mutants"][0]["status"]}
rc, rep = run_mut([stale], "g5")
m = rep["mutants"][0]
results["G5_stale_signature"] = {"exit": rc, "status": m["status"], "counted_as_kill": m["status"] == "KILLED", "errors": m["errors"]}
rc, rep = run_mut([inert], "g6")
results["G6_inert"] = {"exit": rc, "status": rep["mutants"][0]["status"]}

expect = {"G1_failing_predicate": lambda r: r["exit"] == 1, "G2_raising_predicate": lambda r: r["exit"] == 1, "G3_good_control": lambda r: r["exit"] == 0,
          "G4_survivor": lambda r: r["exit"] == 1 and r["status"] == "SURVIVED",
          "G5_stale_signature": lambda r: r["exit"] == 1 and r["status"] == "ERROR" and not r["counted_as_kill"],
          "G6_inert": lambda r: r["exit"] == 1 and r["status"] == "INERT",
          "G7_good_kill": lambda r: r["exit"] == 0 and r["status"] == "KILLED"}
verdict = {k: bool(f(results[k])) for k, f in expect.items()}
(OUT / "GATE_SELFTEST.json").write_text(json.dumps({"results": results, "as_declared": verdict, "all_as_declared": all(verdict.values())}, indent=1) + "\n")
print(json.dumps(verdict))
sys.exit(0 if all(verdict.values()) else 1)
