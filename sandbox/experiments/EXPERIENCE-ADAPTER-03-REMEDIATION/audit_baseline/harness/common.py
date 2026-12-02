"""EXPERIENCE-TRACK-RECONCILIATION-01 — shared harness.

Imports the REAL experience track (EI-04 prompt_build + revision_verify, EI-03 durable_cycle,
LP04 experience_adapter_02, Observation Lab 1.1.0 bridge) over the REAL Soul core (a8c41f83).
Only the LLM is replaced: model outputs are fixed fixture texts (STUB). Nothing here modifies
the core, the adapter or historical artifacts; every test writes into its own fresh directory.

Environment (set by run_all.py):
  MENTAURY_SOUL_REPO    research worktree at 6a90cef7…
  MENTAURY_APP_CHECKOUT application checkout at a8c41f83…
  OBSLAB_ROOT           extracted sandbox/observation-lab/OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip
  ETR_OUT               output directory for artifacts
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

REPO = Path(os.environ["MENTAURY_SOUL_REPO"]).resolve()
EXP = REPO / "sandbox" / "experiments"
EI04 = EXP / "EXPERIENCE-INTERFACE-04" / "scripts"
# Same import order as EI-04 orchestrator: its own scripts first, then EI-03, EI-02, LP04 appended.
sys.path.insert(0, str(EI04))
for extra in (EXP / "EXPERIENCE-INTERFACE-03" / "scripts", EXP / "EXPERIENCE-INTERFACE-02" / "scripts",
              EXP / "LIVE-PILOT-04" / "scripts"):
    sys.path.append(str(extra))

import durable_cycle as dc  # noqa: E402  (EI-03, real)
import experience_adapter_02 as ad  # noqa: E402  (LP04, real)
import prompt_build as pb  # noqa: E402  (EI-04, real)
import revision_verify as rv  # noqa: E402  (EI-04, real)
from obslab.runner import make_config  # noqa: E402  (Observation Lab 1.1.0, real)

APP = Path(os.environ["MENTAURY_APP_CHECKOUT"]).resolve()
OUT = Path(os.environ["ETR_OUT"]).resolve()
SEQ = "D01"
BID = "ea2-d01-proposal"  # fixture_scripts.belief_id_for("D01")
FIX = Path(__file__).resolve().parents[1] / "fixtures"


def fixture_text(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def model_block(marker: str, obj: dict[str, Any]) -> str:
    """STUB model output in the exact fenced format the adapter parses."""
    return f"Ответ модели (FIXTURE STUB).\n\n{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def proposal_obj(name: str = "proposal_D01.json") -> dict[str, Any]:
    return json.loads(fixture_text(name))


def test_dir(test_id: str) -> Path:
    d = OUT / "artifacts" / test_id
    if d.exists():
        raise RuntimeError(f"artifact dir exists (fresh run required): {d}")
    d.mkdir(parents=True)
    return d


def cell(root: Path, config: str = "C", seq: str = SEQ) -> tuple[Path, Path]:
    state = dc.cell_state_dir(root, run_id="ETR", model="F", config=config, seq_id=seq)
    snap = dc.cell_snap_dir(root, run_id="ETR", model="F", config=config, seq_id=seq)
    state.mkdir(parents=True, exist_ok=True)
    return state, snap


def user_text_for(seq: str = SEQ, phase: str = "proposal_after_T01_T04", config: str = "C") -> str:
    msgs, _ = pb.build_messages(config=config, phase=phase, seq_id=seq,
                                turn_id=dc_turn(seq, 3), session="S1", memory="", call_index=0)
    return msgs[1]["content"]


def dc_turn(seq: str, idx: int) -> str:
    from dialogue_sequence import load_dialogue_sequence
    return load_dialogue_sequence(pb.lp04_corpus() / f"{seq}.jsonl")[idx].turn_id


def t05_messages(state: Path, config: str = "C", seq: str = SEQ) -> tuple[list[dict[str, str]], dict[str, Any], str]:
    """Exactly what the orchestrator does for an S2 T05 call: memory_block → build_messages."""
    mem, meta = dc.memory_block(config, state)
    msgs, pmeta = pb.build_messages(config=config, phase="T05_transfer", seq_id=seq,
                                    turn_id=dc_turn(seq, 4), session="S2", memory=mem, call_index=0)
    return msgs, {"memory_meta": meta, "prompt_meta": pmeta}, mem


def bridge_ledger(state: Path) -> list[dict[str, Any]]:
    """Observation Lab bridge evidence-input ledger (records actually offered to the gate)."""
    rows = []
    for p in sorted((state / "labcfg").rglob("*.jsonl")):
        if "ledger" in p.name:
            rows += [json.loads(x) for x in p.read_text("utf-8").splitlines() if x]
    return rows


def claim_record_payload(state: Path, belief_id: str = BID) -> dict[str, Any] | None:
    """Read the persisted BELIEF_CREATED(-from-claim) payload (PCR fields) via the bridge history."""
    cfg = make_config("C", state / "labcfg", APP)
    try:
        hist = cfg.bridge._history(belief_id)  # read-only accessor of the bridge
        for item in hist:
            if item["payload"] is not None:
                return json.loads(cfg.bridge.api.canonical_json_bytes(item["payload"]))
        return None
    finally:
        cfg.close()


def snapshot(state: Path) -> dict[str, Any]:
    cfg = make_config("C", state / "labcfg", APP)
    try:
        snap = cfg.snapshot()
        snap["verify"] = cfg.bridge.verify()
        return snap
    finally:
        cfg.close()


def bridge_apply(state: Path, op: dict[str, Any], at: str) -> dict[str, Any]:
    """DIAGNOSTIC INTERVENTION (path B): direct bridge op, not issued by the normal track."""
    cfg = make_config("C", state / "labcfg", APP)
    try:
        try:
            return cfg.bridge.apply(op, at=at)
        except Exception as exc:  # noqa: BLE001
            return {"accepted": False, "exception": f"{type(exc).__name__}: {exc}"}
    finally:
        cfg.close()


def dump(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(obj, str):
        path.write_text(obj, encoding="utf-8")
    else:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def sqlite_files(state: Path) -> list[Path]:
    return sorted(p for p in state.rglob("*") if p.is_file() and p.suffix in (".sqlite3", ".db", ".sqlite"))


def result(test_id: str, *, title: str, path: str, components: dict[str, list[str]], expected: str,
           actual: Any, verdict: str, interpretation: str, code_refs: list[str], trace: list[str],
           controls: list[str] | None = None) -> dict[str, Any]:
    assert verdict in {"REPRODUCED", "NOT_REPRODUCED_ON_TESTED_PATH", "NOT_TESTABLE_WITH_CURRENT_CONTRACT",
                       "BLOCKED", "CONTROL_PASSED", "CONTROL_FAILED", "OBSERVATION"}, verdict
    r = {"test_id": test_id, "title": title, "path": path, "components": components, "expected": expected,
         "actual": actual, "verdict": verdict, "interpretation": interpretation, "code_refs": code_refs,
         "trace": trace, "controls": controls or [], "artifacts": f"artifacts/{test_id}/"}
    dump(OUT / "artifacts" / test_id / "RESULT.json", r)
    return r


REAL = ["Soul core a8c41f83 (via Observation Lab bridge 1.1.0)", "experience_adapter_02.py (LP04)",
        "durable_cycle.py (EI-03)", "prompt_build.py (EI-04)"]
STUB = ["LLM output → fixed fixture text"]


def sql_exec(db: Path, sql: str, params: tuple = ()) -> int:
    con = sqlite3.connect(db)
    try:
        cur = con.execute(sql, params)
        con.commit()
        return cur.rowcount
    finally:
        con.close()
