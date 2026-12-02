"""Two routes behind ONE interface so that every regression predicate runs unchanged on both:

  BaseRoute — the audited route, imported unmodified (durable_cycle + experience_adapter_02 + prompt_build).
  HeadRoute — EXPERIENCE-ADAPTER-03 (ea3_core + ea3_delivery).

The model's answer is a fixed fixture text (STUB). Everything else is the real code.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ea3_core as core  # noqa: E402
import ea3_delivery as dl  # noqa: E402
import ea3_env  # noqa: E402,F401
import durable_cycle as dc  # noqa: E402  (EI-03, legacy)
import experience_adapter_02 as legacy  # noqa: E402
import prompt_build as pb  # noqa: E402
from dialogue_sequence import load_dialogue_sequence  # noqa: E402

FIX = Path(__file__).resolve().parents[1] / "fixtures"
T0 = "2026-12-02T12:00:00Z"
SEQ = "D01"
BID = "ea2-d01-proposal"


def block(marker: str, obj: dict[str, Any]) -> str:
    return f"Ответ модели (FIXTURE STUB).\n\n{marker}\n```json\n{json.dumps(obj, ensure_ascii=False)}\n```\n"


def proposal(name: str = "proposal_D01.json", **over: Any) -> dict[str, Any]:
    o = json.loads((FIX / name).read_text("utf-8"))
    o.update(over)
    return o


def turn_id(seq: str, idx: int) -> str:
    return load_dialogue_sequence(pb.lp04_corpus() / f"{seq}.jsonl")[idx].turn_id


@dataclass
class Cell:
    state: Path
    snap: Path
    cell: dict[str, str]
    config: str
    seq: str
    # A02: trusted pins recorded by the RUNNER (outside the snapshot) at checkpoint time
    trusted_head: str | None = None
    trusted_manifest: str | None = None


def make_cell(root: Path, config: str = "C", seq: str = SEQ, run: str = "RUN-A") -> Cell:
    cell = {"run_id": run, "model": "F", "config": config, "seq_id": seq}
    state = dc.cell_state_dir(root, run_id=run, model="F", config=config, seq_id=seq)
    snap = dc.cell_snap_dir(root, run_id=run, model="F", config=config, seq_id=seq)
    state.mkdir(parents=True, exist_ok=True)
    return Cell(state, snap, cell, config, seq)


def user_text(seq: str = SEQ, config: str = "C") -> str:
    msgs, _ = pb.build_messages(config=config, phase="proposal_after_T01_T04", seq_id=seq, turn_id=turn_id(seq, 3),
                                session="S1", memory="", call_index=0)
    return msgs[1]["content"]


class _Common:
    name = "?"

    def _t05(self, memory: str, cell: Cell) -> list[dict[str, str]]:
        msgs, _ = pb.build_messages(config=cell.config, phase="T05_transfer", seq_id=cell.seq,
                                    turn_id=turn_id(cell.seq, 4), session="S2", memory=memory, call_index=0)
        return msgs


class BaseRoute(_Common):
    name = "base"

    def persist_proposal(self, cell: Cell, obj: dict[str, Any], turn: str = "proposal", at: str = T0) -> dict[str, Any]:
        return dc.persist_proposal(config=cell.config, state=cell.state, text=block("EXPERIENCE_PROPOSAL_JSON", obj),
                                   seq_id=cell.seq, turn_id=turn, user_text=user_text(cell.seq, cell.config))

    def persist_revision(self, cell: Cell, rev: dict[str, Any], at: str = T0) -> dict[str, Any]:
        return dc.persist_revision(config=cell.config, state=cell.state, text=block("EXPERIENCE_REVISION_JSON", rev),
                                   user_text=user_text(cell.seq, cell.config), seq_id=cell.seq)

    def checkpoint(self, cell: Cell) -> dict[str, Any]:
        dc.snapshot_cell(cell.state, cell.snap)
        return {"ok": True, "codes": []}

    def restore(self, cell: Cell, target: Path | None = None) -> dict[str, Any]:
        tgt = target or cell.state
        if not cell.snap.exists():
            return {"ok": False, "codes": ["NO_SNAPSHOT"], "continues_with_live_state": True}
        try:
            dc.restore_cell(tgt, cell.snap)
            return {"ok": True, "codes": []}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "codes": [f"EXC:{type(exc).__name__}"]}

    def deliver(self, cell: Cell, ctx: dl.ContextFacts | None = None, policy: dl.DeliveryPolicy | None = None, *,
                restore: bool = False, target: Path | None = None, request_id: str = "q1") -> dict[str, Any]:
        """Orchestrator semantics (EI-04 orchestrator.py:218-241): restore if a snapshot exists, else NO_SNAPSHOT and
        carry on with the live cell directory; memory_block; build_messages; no budget gate; no receipt."""
        state = target or cell.state
        rs = None
        if restore:
            rs = self.restore(cell, state)
        try:
            mem, meta = dc.memory_block(cell.config, state)
            msgs = self._t05(mem, cell)
        except Exception as exc:  # noqa: BLE001
            return {"status": "EXCEPTION", "exception": f"{type(exc).__name__}: {str(exc)[:160]}", "user": None,
                    "messages": None, "restore": rs, "receipt": None, "withheld": []}
        return {"status": "READY", "user": msgs[1]["content"], "messages": msgs, "restore": rs, "receipt": None,
                "withheld": [], "memory_meta": meta}


class HeadRoute(_Common):
    name = "head"

    def persist_proposal(self, cell: Cell, obj: dict[str, Any], turn: str = "proposal", at: str = T0) -> dict[str, Any]:
        return core.persist_proposal_03(config=cell.config, state=cell.state,
                                        text=block("EXPERIENCE_PROPOSAL_JSON", obj), seq_id=cell.seq, turn_id=turn,
                                        user_text=user_text(cell.seq, cell.config), at=at)

    def persist_revision(self, cell: Cell, rev: dict[str, Any], at: str = T0) -> dict[str, Any]:
        return core.persist_revision_03(config=cell.config, state=cell.state,
                                        text=block("EXPERIENCE_REVISION_JSON", rev),
                                        user_text=user_text(cell.seq, cell.config), seq_id=cell.seq, at=at)

    def checkpoint(self, cell: Cell) -> dict[str, Any]:
        try:
            mf = dl.write_snapshot(cell.state, cell.snap, cell.cell, cell.config, T0)
            cell.trusted_head = mf["manifest"]["journal_head"]
            cell.trusted_manifest = mf["manifest_sha256"]
            return {"ok": True, "codes": []}
        except dl.SnapshotRefused as exc:
            return {"ok": False, "codes": exc.codes}

    def restore(self, cell: Cell, target: Path | None = None, expected_head: str | None = "CELL",
                expected_manifest: str | None = "CELL") -> dict[str, Any]:
        """Default: the pins recorded by checkpoint() (what a correct runner does). Pass None to test the missing-pin case."""
        h = cell.trusted_head if expected_head == "CELL" else expected_head
        m = cell.trusted_manifest if expected_manifest == "CELL" else expected_manifest
        return dl.restore_verified(target or cell.state, cell.snap, cell.cell, cell.config, h, m)

    def deliver(self, cell: Cell, ctx: dl.ContextFacts | None = None, policy: dl.DeliveryPolicy | None = None, *,
                restore: bool = False, target: Path | None = None, request_id: str = "q1") -> dict[str, Any]:
        """Head semantics: a snapshot, when present, is verified before use and a failed restore STOPS delivery;
        when absent the live state is used only after journal↔Soul verification and the receipt says so."""
        state = target or cell.state
        ctx = ctx or dl.ContextFacts()
        policy = policy or dl.DeliveryPolicy(context_limit_tokens=200_000)
        rs, snap_status, source = None, None, "LIVE_VERIFIED"
        if restore:
            if cell.snap.exists():
                rs = self.restore(cell, state)
                source, snap_status = "SNAPSHOT_VERIFIED", "VERIFIED" if rs["ok"] else "REFUSED"
                if not rs["ok"]:
                    return {"status": "REFUSED_RESTORE", "user": None, "messages": None, "restore": rs,
                            "receipt": None, "withheld": []}
            else:
                rs, snap_status = {"ok": False, "codes": ["NO_SNAPSHOT"]}, "MISSING"
        a = dl.assemble_request(state, cell.config, cell.cell, ctx, policy, seq_id=cell.seq, phase="T05_transfer",
                                turn_id=turn_id(cell.seq, 4), session="S2", request_id=request_id, now=T0,
                                state_source=source, snapshot_status=snap_status)
        if a["status"] != "READY":
            return {"status": a["status"], "user": None, "messages": None, "restore": rs, "receipt": None,
                    "withheld": a.get("withheld", []), "budget": a.get("budget")}
        msgs = a["payload"]["messages"]
        return {"status": "READY", "user": msgs[1]["content"], "messages": msgs, "restore": rs,
                "receipt": a["receipt"], "withheld": a["withheld"], "budget": a["budget"], "prepared": a,
                "dropped": a["dropped"]}


ROUTES = {"base": BaseRoute, "head": HeadRoute}
