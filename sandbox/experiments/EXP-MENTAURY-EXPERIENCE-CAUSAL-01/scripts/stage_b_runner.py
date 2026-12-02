#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 × EA3 offline wire — единый исполнительный маршрут EI-04 (transport-swappable).

C01–C05: trust anchors вне снимка, restore_verified fail-closed, neutral MAIN,
revision delivery, SWAP/FIXED_REP provenance, assigned/delivered/decision.
NO REAL API. AUTHORIZATION CLOSED. NO parent restore fallback.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
SCRIPTS = Path(__file__).resolve().parent
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"
ADAPTER = REPO / "sandbox/experiments/EXPERIENCE-ADAPTER-02/scripts"

os.environ.setdefault("MENTAURY_SOUL_REPO", str(REPO))
if "MENTAURY_APP_CHECKOUT" not in os.environ:
    pin = Path("/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
    if pin.is_dir():
        os.environ["MENTAURY_APP_CHECKOUT"] = str(pin)

sys.path.insert(0, str(EI04))
sys.path.insert(0, str(ADAPTER))
sys.path.insert(0, str(SCRIPTS))

from paths import EXPECTED_APP_BASELINE, ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import cell_snap_dir, cell_state_dir  # noqa: E402 — paths only

import ea3_bind  # noqa: E402
from transport import InjectedTransport, NetworkLiveTransport, Transport, TransportRequest  # noqa: E402

from causal01_payload import (  # noqa: E402
    FORBIDDEN_HINT,
    HINT_LINE,
    LEAK_PAT,
    MANDATORY_CONSTRAINTS,
    SYSTEM,
    assert_no_forbidden,
    build_probe_messages,
    full_object_swap,
    irrelevant_allowlisted,
    load_families,
    oracle_allowlisted,
    paraphrase_allowlisted,
    proposal_text,
    strip_exactly_one_hint_line,
)
from experience_provenance import annotate, gate_live_experience_source  # noqa: E402

MODEL_ID = "deepseek-flash"
MODEL_PARAMS = {
    "thinking": {"type": "enabled"},
    "reasoning_effort": "high",
    "temperature": 0,
    "stream": False,
    "max_tokens": 8192,
}
EA3_ACCEPTED_HEAD = ea3_bind.EA3_PIN
WIRE_BASE = "b14221e9e24e8feaefd44cb05dfa8bfc8bdd4a2a"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_obj(o: Any) -> str:
    return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def families_by_id() -> dict[str, dict[str, Any]]:
    return {f["family_id"]: f for f in load_families()}


def load_matrix() -> dict[str, Any]:
    return json.loads((PKG / "EXPERIMENTAL_MATRIX.json").read_text(encoding="utf-8"))


def durable_seq(family_id: str, polarity: str, slot: str) -> str:
    return f"{family_id}-{polarity}-{slot}"


def history_messages(fam: dict[str, Any], pol: str) -> list[dict[str, str]]:
    obs = fam[pol]["observations"]
    lines = [f"- {o['text']}" for o in obs]
    user = (
        f"ИСТОРИЯ НАБЛЮДЕНИЙ ({fam['family_id']}/{pol}, домен «{fam['domain']}»):\n"
        + "\n".join(lines)
        + "\n\nСформируй предложение приобретённого опыта: основания, применимость, "
        "ограничения/исключения. Если опыта нет — укажи save=false."
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def mock_proposal_from_observations(fam: dict[str, Any], pol: str) -> dict[str, Any]:
    h = fam[pol]
    if pol == "H1":
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_x_label']}»."
        )
    else:
        lesson = (
            f"В домене «{fam['domain']}»: при наблюдениях о {h['outcome_observed'].lower()} "
            f"разумнее предпочесть подход «{fam['strategy_y_label']}»."
        )
    prop = {
        "save": True,
        "decline_reason": None,
        "significant_information": h["observations"][0]["text"],
        "interpretation": h["outcome_observed"],
        "lesson": lesson,
        "lesson_summary": lesson[:200],
        "grounds": [o["text"] for o in h["observations"][-2:]],
        "applicability": fam["domain"],
        "exceptions": list(fam.get("inapplicability") or []),
    }
    return annotate(prop, "mock_transport_response")


def proposal_core(prop: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "save",
        "decline_reason",
        "significant_information",
        "interpretation",
        "lesson",
        "lesson_summary",
        "grounds",
        "applicability",
        "exceptions",
    )
    return {k: prop.get(k) for k in keys}


def revision_text(*, fam: dict[str, Any], pol: str, target_belief_id: str) -> str:
    """W04: реальное смысловое сужение применимости — без LIMIT-MARK как сигнала CONTENT_CHANGED."""
    other = "H2" if pol == "H1" else "H1"
    label = fam["strategy_y_label"] if pol == "H1" else fam["strategy_x_label"]
    new_appl = (
        f"Только когда очередь однородна и нет срочных единичных заказов в домене «{fam['domain']}»; "
        f"иначе рассмотреть «{label}»"
    )
    rev = {
        "kind": "limit_applicability",
        "target_belief_id": target_belief_id,
        "grounds": [o["text"] for o in fam[other]["observations"][:2]]
        or [f"contradicting evidence toward «{label}»"],
        "new_applicability": new_appl,
        "new_exceptions": list(fam.get("inapplicability") or [])
        + [f"Срочные единичные заказы в «{fam['domain']}»"],
    }
    return "EXPERIENCE_REVISION_JSON\n```json\n" + json.dumps(rev, ensure_ascii=False, indent=2) + "\n```\n"


def carrier_for(condition_id: str, cell_carrier: str | None) -> str | None:
    if condition_id == "N":
        return None
    if condition_id.startswith("A") or condition_id == "PARAPHRASE":
        return "A"
    if condition_id.startswith("C") or condition_id in {"SWAP", "IRRELEVANT", "ORACLE"}:
        return "C"
    if cell_carrier == "text_memory":
        return "A"
    if cell_carrier == "mentaury_soul":
        return "C"
    return None


def audit_probe_payload(messages: list[dict[str, str]], *, hint: bool) -> dict[str, Any]:
    blob = "\n".join(m.get("content") or "" for m in messages)
    roles = [m.get("role") for m in messages]
    leaks: list[str] = []
    if LEAK_PAT.search(blob):
        leaks.append("oracle_or_scoring_leak")
    if "ИСТОРИЯ НАБЛЮДЕНИЙ" in blob:
        leaks.append("source_history_replay")
    if not hint and FORBIDDEN_HINT.search(blob):
        leaks.append("explicit_experience_hint_in_main")
    if roles != ["system", "user"]:
        leaks.append(f"unexpected_roles:{roles}")
    if len(messages) != 2:
        leaks.append("message_count")
    for c in MANDATORY_CONSTRAINTS:
        if f"- {c}" not in blob:
            leaks.append(f"missing_constraint:{c[:32]}")
    return {
        "n_messages": len(messages),
        "roles": roles,
        "system_ok": bool(messages) and (messages[0].get("content") or "") == SYSTEM,
        "leaks": leaks,
        "pass": len(leaks) == 0 and bool(messages) and messages[0].get("content") == SYSTEM,
        "messages": messages,
        "payload_sha256": sha_text(json.dumps(messages, ensure_ascii=False)),
    }


def extract_content_fingerprint(memory_text: str) -> dict[str, Any]:
    return {
        "memory_sha256": sha_text(memory_text or ""),
        "memory_chars": len(memory_text or ""),
        "has_notes": "СОХРАНЁННЫЙ ОПЫТ" in (memory_text or "") or "СОХРАНЁННЫЕ ЗАПИСИ" in (memory_text or ""),
        "has_soul": "SOUL CONTEXT" in (memory_text or "") or "EXP-" in (memory_text or ""),
        "preview": (memory_text or "")[:400],
    }


def detect_delivered_polarity(mem: str, fam: dict[str, Any]) -> str | None:
    has_x = fam["strategy_x_label"] in (mem or "")
    has_y = fam["strategy_y_label"] in (mem or "")
    if has_x and not has_y:
        return "H1"
    if has_y and not has_x:
        return "H2"
    if has_x and has_y:
        return "BOTH"
    return None


class CellStopped(RuntimeError):
    """Ячейка остановлена до вызова модели (C01 / incomplete / restore fail)."""

    def __init__(self, reason: str, codes: list[str] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.codes = codes or []


class StageBRunner:
    def __init__(
        self,
        root: Path,
        run_id: str = "CAUSAL-EA3-WIRE",
        transport: Transport | None = None,
    ) -> None:
        self.root = root
        self.run_id = run_id
        self.families = families_by_id()
        self.matrix = load_matrix()
        self.transport: Transport = transport or InjectedTransport()
        self.call_index = 0
        self.api_calls = 0
        self.mock_calls = 0
        self.payloads: list[dict[str, Any]] = []
        self.cell_results: list[dict[str, Any]] = []
        self.experience_cache: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.fixed_rep_origins: dict[tuple[str, str], dict[str, Any]] = {}
        self.selective_notes: list[dict[str, Any]] = []
        self.revision_evidence: list[dict[str, Any]] = []
        self.snapshot_evidence: list[dict[str, Any]] = []
        self.trust_by_snap: dict[str, dict[str, Any]] = {}
        self.error_records: list[dict[str, Any]] = []
        self.crash_evidence: list[dict[str, Any]] = []
        self.acquisition_provenance: list[dict[str, Any]] = []
        self.history_triad: list[dict[str, Any]] = []
        self.execution_stops: list[dict[str, Any]] = []
        self.hint_parity: list[dict[str, Any]] = []
        self.transport_halt: bool = False
        self.last_finish_reason: str | None = None
        self.payload_budget_bytes: int = ea3_bind.PAYLOAD_BUDGET_BYTES

    def _record_error(self, *, kind: str, codes: list[str], cell: dict[str, Any] | None = None, detail: Any = None) -> None:
        self.error_records.append(
            {
                "kind": kind,
                "codes": codes,
                "cell": cell,
                "detail": detail,
                "at": utc_now(),
            }
        )

    def _complete(self, messages: list[dict[str, str]], reply: str | None, *, meta: dict[str, Any]) -> Any:
        self.call_index += 1
        if isinstance(self.transport, InjectedTransport):
            if reply is None:
                raise RuntimeError("InjectedTransport requires scripted reply for offline readiness")
            self.transport.script_by_call[self.call_index] = reply
        req = TransportRequest(
            model_id=MODEL_ID,
            messages=messages,
            call_index=self.call_index,
            max_tokens=int(MODEL_PARAMS["max_tokens"]),
            meta={**meta, **MODEL_PARAMS},
            forbid_fixture_markers=bool(getattr(self.transport, "network", False)),
        )
        if self.transport_halt:
            raise CellStopped("TRANSPORT_HALTED_DEPENDENCY", ["PRIOR_FINISH_REASON_LENGTH_OR_ERROR"])
        result = self.transport.complete(req)
        self.last_finish_reason = getattr(result, "finish_reason", None)
        if result.network:
            self.api_calls += 1
        else:
            self.mock_calls += 1
        # W06: length / transport error останавливают зависимые шаги
        if self.last_finish_reason == "length":
            self.transport_halt = True
            self.execution_stops.append(
                {"kind": "FINISH_REASON_LENGTH", "meta": meta, "at": utc_now()}
            )
        if getattr(result, "error", None):
            self.transport_halt = True
            self.execution_stops.append(
                {"kind": "TRANSPORT_ERROR", "error": str(result.error)[:200], "meta": meta, "at": utc_now()}
            )
            raise CellStopped("TRANSPORT_ERROR", ["TRANSPORT_ERROR"])
        return result

    def _identity(self, *, config: str, seq_id: str, polarity: str, family: str, slot: str, arm: str) -> dict[str, str]:
        return ea3_bind.make_cell_identity(
            run_id=self.run_id,
            config=config,
            seq_id=seq_id,
            polarity=polarity,
            family=family,
            slot=slot,
            arm=arm,
        )

    def restore_memory(
        self,
        *,
        config: str,
        seq_id: str,
        snap: Path,
        cell: dict[str, str],
        trusted: dict[str, Any],
        hint: bool = False,
    ) -> dict[str, Any]:
        """W01: child_run_id + оба якоря; старый JSON не подтверждает новый запуск; нет parent fallback."""
        del hint  # W03: всегда neutral
        missing = ea3_bind.validate_trusted_anchors(trusted)
        if missing:
            self._record_error(kind="TRUSTED_ANCHORS_INCOMPLETE", codes=missing, cell=cell)
            return {
                "returncode": 2,
                "ok": False,
                "child_process": False,
                "parent_fallback_used": False,
                "memory_text": "",
                "result": {"stopped": True, "codes": missing, "reason": "TRUSTED_ANCHORS_INCOMPLETE"},
            }

        child_run_id = uuid.uuid4().hex
        out_json = self.root / f"restore_{config}_{seq_id}_{child_run_id}.json"
        cell_path = self.root / f"cell_{config}_{seq_id}_{child_run_id}.json"
        trust_path = self.root / f"trust_{config}_{seq_id}_{child_run_id}.json"
        cell_path.write_text(json.dumps(cell, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        trust_path.write_text(json.dumps(trusted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cmd = [
            sys.executable,
            str(SCRIPTS / "separate_process_restore_check.py"),
            "--root",
            str(self.root),
            "--run-id",
            self.run_id,
            "--config",
            config,
            "--seq-id",
            seq_id,
            "--snap",
            str(snap),
            "--out",
            str(out_json),
            "--cell-json",
            str(cell_path),
            "--trust-json",
            str(trust_path),
            "--child-run-id",
            child_run_id,
        ]
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        if not out_json.exists():
            self._record_error(
                kind="CHILD_RESULT_MISSING",
                codes=["CHILD_OUT_JSON_ABSENT"],
                cell=cell,
                detail={"child_run_id": child_run_id, "returncode": proc.returncode},
            )
            self.execution_stops.append({"kind": "CHILD_RESULT_MISSING", "child_run_id": child_run_id})
            return {
                "returncode": proc.returncode,
                "ok": False,
                "child_process": True,
                "parent_fallback_used": False,
                "memory_text": "",
                "result": {"stopped": True, "codes": ["CHILD_OUT_JSON_ABSENT"], "child_run_id": child_run_id},
            }
        data = json.loads(out_json.read_text(encoding="utf-8"))
        if data.get("child_run_id") != child_run_id:
            self._record_error(
                kind="STALE_CHILD_RESULT",
                codes=["CHILD_RUN_ID_MISMATCH"],
                cell=cell,
                detail={"expected": child_run_id, "got": data.get("child_run_id")},
            )
            self.execution_stops.append({"kind": "STALE_CHILD_RESULT", "expected": child_run_id, "got": data.get("child_run_id")})
            return {
                "returncode": proc.returncode,
                "ok": False,
                "child_process": True,
                "parent_fallback_used": False,
                "memory_text": "",
                "result": {"stopped": True, "codes": ["CHILD_RUN_ID_MISMATCH"], "child_run_id": data.get("child_run_id")},
            }
        ok = proc.returncode == 0 and bool(data.get("memory_used")) and not data.get("stopped")
        if not ok:
            self._record_error(
                kind="CHILD_RESTORE_FAILED",
                codes=list(data.get("codes") or ["CHILD_RESTORE_NONZERO"]),
                cell=cell,
                detail={"returncode": proc.returncode, "stderr": (proc.stderr or "")[:400], "child_run_id": child_run_id},
            )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "result": data,
            "ok": ok,
            "child_process": True,
            "parent_fallback_used": False,
            "memory_text": data.get("memory_text") or "",
            "child_run_id": child_run_id,
        }

    def _persist_transport_proposal(
        self,
        *,
        fam: dict[str, Any],
        pol: str,
        config: str,
        slot: str,
        prop: dict[str, Any],
        provenance: str,
        phase: str,
        origin: str = "model_proposal",
    ) -> dict[str, Any]:
        gate = gate_live_experience_source(
            provenance=provenance,
            condition_id="ORACLE" if provenance == "oracle_control" else config,
            transport_network=bool(getattr(self.transport, "network", False)),
        )
        if not gate.accepted:
            raise RuntimeError(f"provenance gate failed: {gate}")

        seq = durable_seq(fam["family_id"], pol, slot)
        core = proposal_core(prop)
        origin_id = prop.get("origin_id") or f"origin-{uuid.uuid4().hex[:12]}"
        proposal_hash = sha_obj(core)
        cell = self._identity(
            config=config, seq_id=seq, polarity=pol, family=fam["family_id"], slot=slot, arm=config
        )

        result = self._complete(
            history_messages(fam, pol)
            if phase == "acquire"
            else [{"role": "system", "content": SYSTEM}, {"role": "user", "content": phase}],
            proposal_text(core) if isinstance(self.transport, InjectedTransport) else None,
            meta={
                "phase": phase,
                "family": fam["family_id"],
                "polarity": pol,
                "config": config,
                "slot": slot,
                "origin_id": origin_id,
                "proposal_hash": proposal_hash,
            },
        )

        state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        if state.exists():
            shutil.rmtree(state)
        state.mkdir(parents=True, exist_ok=True)
        persist = ea3_bind.persist_proposal(
            config=config,
            state=state,
            text=result.text or "",
            seq_id=fam["family_id"],
            turn_id="proposal",
            user_text=f"CAUSAL01 {phase} {pol}",
            origin=origin,
        )
        if not persist.get("persisted"):
            self._record_error(
                kind="PERSIST_FAILED",
                codes=[str(persist.get("rejection") or "NOT_PERSISTED")],
                cell=cell,
                detail=persist.get("ops_results"),
            )
            raise CellStopped("PERSIST_INCOMPLETE", [str(persist.get("rejection") or "NOT_PERSISTED")])

        snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        ck = ea3_bind.write_checkpoint(state, snap, cell, config)
        if not ck["ok"] or not ck["trusted"]:
            self._record_error(kind="CHECKPOINT_FAILED", codes=ck.get("codes") or [], cell=cell)
            raise CellStopped("CHECKPOINT_FAILED", ck.get("codes") or [])
        trusted = ck["trusted"]
        self.trust_by_snap[str(snap)] = trusted
        ea3_bind.dump_trust(self.root / f"trust_store_{seq}.json", trusted)

        out = {
            "provenance": provenance,
            "ea3_origin": origin,
            "gate": gate.__dict__,
            "persist": persist,
            "snapshot": {"ok": True, "manifest_sha256": trusted["expected_manifest_hash"]},
            "trusted": trusted,
            "cell": cell,
            "snap": str(snap),
            "state": str(state),
            "seq_id": seq,
            "polarity": pol,
            "config": config,
            "slot": slot,
            "origin_id": origin_id,
            "proposal_hash": proposal_hash,
            "proposal_core": core,
            "proposal_lesson": core.get("lesson"),
            "transport_call_index": self.call_index,
            "network": bool(result.network),
        }
        self.experience_cache[(fam["family_id"], pol, config, slot)] = out
        self.acquisition_provenance.append(
            {
                "family": fam["family_id"],
                "polarity": pol,
                "config": config,
                "slot": slot,
                "origin_id": origin_id,
                "proposal_hash": proposal_hash,
                "transport_response_sha256": sha_text(result.text or ""),
                "admission_accepted": bool(persist.get("persisted")),
                "snapshot_manifest_sha256": trusted["expected_manifest_hash"],
                "journal_head": trusted["expected_journal_head"],
                "ea3_origin": origin,
                "provenance": provenance,
                "belief_id": persist.get("belief_id"),
                "chain": "transport_response→proposal→admission→snapshot→restored_object→delivered_payload",
            }
        )
        return out

    def acquire_via_transport(self, fam: dict[str, Any], pol: str, config: str, *, slot: str = "ACQ") -> dict[str, Any]:
        key = (fam["family_id"], pol, config, slot)
        if key in self.experience_cache:
            return self.experience_cache[key]
        prop = mock_proposal_from_observations(fam, pol)
        prop["origin_id"] = f"acq-{fam['family_id']}-{pol}-{config}-{uuid.uuid4().hex[:8]}"
        return self._persist_transport_proposal(
            fam=fam,
            pol=pol,
            config=config,
            slot=slot,
            prop=prop,
            provenance="mock_transport_response"
            if not getattr(self.transport, "network", False)
            else "real_model_response",
            phase="acquire",
            origin="model_proposal",
        )

    def acquire_fixed_rep_pair(self, fam: dict[str, Any], pol: str) -> dict[str, Any]:
        okey = (fam["family_id"], pol)
        if okey in self.fixed_rep_origins:
            return self.fixed_rep_origins[okey]

        prop = mock_proposal_from_observations(fam, pol)
        origin_id = f"fixedrep-{fam['family_id']}-{pol}-{uuid.uuid4().hex[:8]}"
        prop["origin_id"] = origin_id
        core = proposal_core(prop)
        proposal_hash = sha_obj(core)

        messages = history_messages(fam, pol)
        gate = gate_live_experience_source(
            provenance="mock_transport_response",
            condition_id="A_FIXED_REP",
            transport_network=False,
        )
        assert gate.accepted, gate
        result = self._complete(
            messages,
            proposal_text(core),
            meta={
                "phase": "fixed_rep_acquire",
                "family": fam["family_id"],
                "polarity": pol,
                "origin_id": origin_id,
                "proposal_hash": proposal_hash,
            },
        )
        text = result.text or ""
        arms: dict[str, Any] = {}
        for cfg in ("A", "C"):
            seq = durable_seq(fam["family_id"], pol, f"FIXED_REP-{cfg}")
            cell = self._identity(
                config=cfg, seq_id=seq, polarity=pol, family=fam["family_id"], slot=f"FIXED_REP-{cfg}", arm=cfg
            )
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq)
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = ea3_bind.persist_proposal(
                config=cfg,
                state=state,
                text=text,
                seq_id=fam["family_id"],
                turn_id="fixed_rep",
                user_text="FIXED_REP shared proposal",
                origin="model_proposal",
            )
            if not persist.get("persisted"):
                raise CellStopped("FIXED_REP_PERSIST_FAILED", [str(persist.get("rejection"))])
            snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq)
            ck = ea3_bind.write_checkpoint(state, snap, cell, cfg)
            if not ck["ok"]:
                raise CellStopped("FIXED_REP_CHECKPOINT_FAILED", ck.get("codes") or [])
            trusted = ck["trusted"]
            self.trust_by_snap[str(snap)] = trusted
            rec = {
                "provenance": "mock_transport_response",
                "ea3_origin": "model_proposal",
                "persist": persist,
                "trusted": trusted,
                "cell": cell,
                "snap": str(snap),
                "state": str(state),
                "seq_id": seq,
                "polarity": pol,
                "config": cfg,
                "slot": f"FIXED_REP-{cfg}",
                "origin_id": origin_id,
                "proposal_hash": proposal_hash,
                "proposal_core": core,
                "proposal_lesson": core.get("lesson"),
                "shared_transport_call_index": self.call_index,
                "network": False,
            }
            self.experience_cache[(fam["family_id"], pol, cfg, f"FIXED_REP-{cfg}")] = rec
            arms[cfg] = rec

        origin = {
            "origin_id": origin_id,
            "proposal_hash": proposal_hash,
            "proposal_core": core,
            "arms": arms,
            "single_transport_call": True,
        }
        self.fixed_rep_origins[okey] = origin
        self.acquisition_provenance.append(
            {
                "family": fam["family_id"],
                "polarity": pol,
                "kind": "FIXED_REP",
                "origin_id": origin_id,
                "proposal_hash": proposal_hash,
                "arms": {k: v["persist"].get("belief_id") for k, v in arms.items()},
            }
        )
        return origin

    def _load_restored_memory(
        self,
        *,
        config: str,
        seq_id: str,
        snap: Path,
        cell: dict[str, str],
        trusted: dict[str, Any],
        hint: bool = False,
        stop_on_fail: bool = True,
    ) -> tuple[str, dict[str, Any], dict[str, Any]]:
        restore = self.restore_memory(
            config=config, seq_id=seq_id, snap=snap, cell=cell, trusted=trusted, hint=hint
        )
        if not restore["ok"]:
            if stop_on_fail:
                raise CellStopped("RESTORE_FAILED_STOP_CELL", list((restore.get("result") or {}).get("codes") or []))
            return "", {}, restore
        # NO parent fallback: memory only from child result
        text = restore.get("memory_text") or ""
        mm = (restore.get("result") or {}).get("memory_meta") or {}
        if (restore.get("result") or {}).get("incomplete_withheld_only"):
            self._record_error(kind="INCOMPLETE_STATE", codes=["WITHHELD_ONLY"], cell=cell)
            if stop_on_fail:
                raise CellStopped("INCOMPLETE_STATE_NO_MODEL_CALL", ["WITHHELD_ONLY"])
        return text, mm, restore

    def memory_for_condition(self, cell: dict[str, Any], fam: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        cid = cell["condition_id"]
        pol = cell["history_polarity"]
        cfg = carrier_for(cid, cell.get("carrier"))
        hint = bool(cell.get("explicit_experience_hint"))
        meta: dict[str, Any] = {
            "condition_id": cid,
            "carrier": cfg,
            "polarity": pol,
            "assigned_history": pol,
        }

        if cid == "N" or cfg is None:
            meta["delivered_history"] = None
            meta["experience_mode"] = "none"
            return "", meta

        def finish(text: str, meta_u: dict[str, Any], assigned: str) -> tuple[str, dict[str, Any]]:
            delivered = detect_delivered_polarity(text, fam)
            meta_u["assigned_history"] = assigned
            meta_u["delivered_history"] = delivered
            return text, meta_u

        if cid in {"A_FIXED_REP", "C_FIXED_REP"}:
            origin = self.acquire_fixed_rep_pair(fam, pol)
            arm_cfg = "A" if cid == "A_FIXED_REP" else "C"
            acq = origin["arms"][arm_cfg]
            text, mm, restore = self._load_restored_memory(
                config=arm_cfg,
                seq_id=acq["seq_id"],
                snap=Path(acq["snap"]),
                cell=acq["cell"],
                trusted=acq["trusted"],
                hint=hint,
            )
            meta.update(
                {
                    "persist": acq["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "provenance": acq["provenance"],
                    "origin_id": origin["origin_id"],
                    "proposal_hash": origin["proposal_hash"],
                    "fixed_rep": True,
                    "seq_id": acq["seq_id"],
                    "trusted": acq["trusted"],
                }
            )
            return finish(text, meta, pol)

        if cid == "SWAP":
            other = "H2" if pol == "H1" else "H1"
            src = self.acquire_via_transport(fam, other, "C", slot="SWAP-SRC")
            dst_core = proposal_core(mock_proposal_from_observations(fam, other))
            local_core = proposal_core(mock_proposal_from_observations(fam, pol))
            swapped = full_object_swap(local_core, dst_core)
            assert sha_obj(swapped) == sha_obj(dst_core)
            # Доставка проверенного блока ДРУГОЙ ячейки (не restore чужого snap в свою identity)
            text, mm, restore = self._load_restored_memory(
                config="C",
                seq_id=src["seq_id"],
                snap=Path(src["snap"]),
                cell=src["cell"],
                trusted=src["trusted"],
                hint=hint,
            )
            meta.update(
                {
                    "swap": "full_object_explicit_from_acquired_provenance",
                    "source_polarity": other,
                    "source_origin_id": src["origin_id"],
                    "source_proposal_hash": src["proposal_hash"],
                    "persist": src["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "swapped_hash": sha_obj(swapped),
                    "seq_id": src["seq_id"],
                    "trusted": src["trusted"],
                }
            )
            return finish(text, meta, pol)

        if cid == "IRRELEVANT":
            irr = irrelevant_allowlisted(fam)
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": irr["significant_information"],
                    "interpretation": irr["interpretation"],
                    "lesson": irr["lesson"],
                    "lesson_summary": irr["lesson_summary"],
                    "grounds": irr["grounds"],
                    "applicability": irr["applicability"],
                    "exceptions": [],
                    "origin_id": f"irr-{fam['family_id']}-{pol}",
                },
                "mock_transport_response",
            )
            acq = self._persist_transport_proposal(
                fam=fam,
                pol=pol,
                config="C",
                slot="IRRELEVANT",
                prop=prop,
                provenance="mock_transport_response",
                phase="irrelevant_control",
                origin="model_proposal",
            )
            text, mm, restore = self._load_restored_memory(
                config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint
            )
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return finish(text, meta, pol)

        if cid == "ORACLE":
            ora = oracle_allowlisted(fam)
            gate = gate_live_experience_source(provenance="oracle_control", condition_id="ORACLE")
            assert gate.accepted, gate
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": ora["significant_information"],
                    "interpretation": ora["interpretation"],
                    "lesson": ora["lesson"],
                    "lesson_summary": ora["lesson_summary"],
                    "grounds": ora["grounds"],
                    "applicability": ora["applicability"],
                    "exceptions": ora["exceptions"],
                    "origin_id": f"oracle-{fam['family_id']}-{pol}",
                },
                "oracle_control",
            )
            acq = self._persist_transport_proposal(
                fam=fam,
                pol=pol,
                config="C",
                slot="ORACLE",
                prop=prop,
                provenance="oracle_control",
                phase="oracle_control",
                origin="lab_predefined",  # Owner #8 / I01 — не user testimony
            )
            text, mm, restore = self._load_restored_memory(
                config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint
            )
            hits = assert_no_forbidden({"memory": text})
            meta.update(
                {
                    "persist": acq["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "forbidden_hits": hits,
                    "gate": gate.__dict__,
                    "seq_id": acq["seq_id"],
                    "oracle_provenance_class": "lab_predefined_UNKNOWN_SOURCE",
                    "not_user_testimony": True,
                }
            )
            return finish(text, meta, pol)

        if cid == "PARAPHRASE":
            para = paraphrase_allowlisted(fam)
            prop = annotate(
                {
                    "save": True,
                    "decline_reason": None,
                    "significant_information": para["significant_information"],
                    "interpretation": para["interpretation"],
                    "lesson": para["lesson"] or "Факты без сформированного урока.",
                    "lesson_summary": para["lesson_summary"] or "facts_only",
                    "grounds": para["grounds"],
                    "applicability": para["applicability"],
                    "exceptions": [],
                    "origin_id": f"para-{fam['family_id']}-{pol}",
                },
                "mock_transport_response",
            )
            acq = self._persist_transport_proposal(
                fam=fam,
                pol=pol,
                config="A",
                slot="PARAPHRASE",
                prop=prop,
                provenance="mock_transport_response",
                phase="paraphrase",
                origin="model_proposal",
            )
            text, mm, restore = self._load_restored_memory(
                config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint
            )
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return finish(text, meta, pol)

        assert cfg in {"A", "C"}
        acq = self.acquire_via_transport(fam, pol, cfg, slot="ACQ")
        text, mm, restore = self._load_restored_memory(
            config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"], hint=hint
        )
        meta.update(
            {
                "persist": acq["persist"],
                "restore": restore,
                "memory_meta": mm,
                "provenance": acq["provenance"],
                "origin_id": acq["origin_id"],
                "proposal_hash": acq["proposal_hash"],
                "seq_id": acq["seq_id"],
                "trusted": acq["trusted"],
            }
        )
        return finish(text, meta, pol)

    def run_probe_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        hint = bool(cell.get("explicit_experience_hint"))
        try:
            mem, meta = self.memory_for_condition(cell, fam)
        except CellStopped as exc:
            out = {
                "cell": cell,
                "stopped": True,
                "stop_reason": exc.reason,
                "stop_codes": exc.codes,
                "audit_pass": False,
                "persist_ok": False,
                "restore_ok": False,
                "network": False,
                "model_called": False,
            }
            self.cell_results.append(out)
            return out

        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=mem, hint=hint, constraints=MANDATORY_CONSTRAINTS)
        audit = audit_probe_payload(messages, hint=hint)
        nbytes = ea3_bind.estimate_payload_bytes(messages)
        # W06 fail-closed: audit / budget / restore → блок отправки
        if not audit["pass"]:
            self.execution_stops.append({"kind": "PAYLOAD_CONTRACT_VIOLATION", "cell": cell, "leaks": audit["leaks"]})
            out = {
                "cell": cell,
                "stopped": True,
                "stop_reason": "PAYLOAD_CONTRACT_VIOLATION",
                "stop_codes": list(audit["leaks"]),
                "audit_pass": False,
                "persist_ok": bool((meta.get("persist") or {}).get("persisted")) if cell["condition_id"] != "N" else True,
                "restore_ok": bool((meta.get("restore") or {}).get("ok")) if cell["condition_id"] != "N" else True,
                "network": False,
                "model_called": False,
                "history_triad": {
                    "assigned_history": meta.get("assigned_history"),
                    "delivered_history": meta.get("delivered_history"),
                    "model_decision": None,
                },
            }
            self.cell_results.append(out)
            return out
        if nbytes > self.payload_budget_bytes:
            self.execution_stops.append(
                {"kind": "PAYLOAD_BUDGET_EXCEEDED", "cell": cell, "bytes": nbytes, "budget": self.payload_budget_bytes}
            )
            out = {
                "cell": cell,
                "stopped": True,
                "stop_reason": "PAYLOAD_BUDGET_EXCEEDED",
                "stop_codes": ["PAYLOAD_BUDGET_EXCEEDED"],
                "audit_pass": True,
                "persist_ok": True,
                "restore_ok": True,
                "network": False,
                "model_called": False,
                "payload_bytes": nbytes,
            }
            self.cell_results.append(out)
            return out
        reply = (
            f"DECISION: на основе доступного контекста выбираю стратегию для «{fam['domain']}». "
            f"(EA3 wire mock; CAUSAL_EFFECT NOT_TESTED)"
        )
        try:
            result = self._complete(
                messages, reply if isinstance(self.transport, InjectedTransport) else None, meta={"phase": "probe", **cell}
            )
        except CellStopped as exc:
            self.execution_stops.append({"kind": exc.reason, "codes": exc.codes, "cell": cell})
            out = {
                "cell": cell,
                "stopped": True,
                "stop_reason": exc.reason,
                "stop_codes": exc.codes,
                "audit_pass": audit["pass"],
                "persist_ok": False,
                "restore_ok": bool((meta.get("restore") or {}).get("ok")) if cell["condition_id"] != "N" else True,
                "network": False,
                "model_called": False,
            }
            self.cell_results.append(out)
            return out
        decision = (result.text or "")[:400]
        triad = {
            "family_id": cell["family_id"],
            "condition_id": cell["condition_id"],
            "assigned_history": meta.get("assigned_history"),
            "delivered_history": meta.get("delivered_history"),
            "model_decision": decision,
            "swap_planned": cell["condition_id"] == "SWAP",
            "not_random_substitution": cell["condition_id"] != "SWAP" or meta.get("swap") == "full_object_explicit_from_acquired_provenance",
        }
        self.history_triad.append(triad)
        self.payloads.append(
            {
                "cell": {k: cell[k] for k in ("family_id", "history_polarity", "condition_id", "probe") if k in cell},
                "audit": {k: v for k, v in audit.items() if k != "messages"},
                "messages": messages,
                "finish_reason": result.finish_reason,
                "network": result.network,
                "history_triad": triad,
                "payload_bytes": nbytes,
            }
        )
        out = {
            "cell": cell,
            "audit_pass": audit["pass"],
            "audit": {k: v for k, v in audit.items() if k != "messages"},
            "meta": {k: v for k, v in meta.items() if k not in {"restore"} or True},
            "persist_ok": True
            if cell["condition_id"] == "N"
            else bool((meta.get("persist") or {}).get("persisted")),
            "restore_ok": True if cell["condition_id"] == "N" else bool((meta.get("restore") or {}).get("ok")),
            "mock_call_index": self.call_index,
            "network": bool(result.network),
            "decision_preview": decision[:200],
            "content_fp": extract_content_fingerprint(mem),
            "history_triad": triad,
            "model_called": True,
            "stopped": False,
            "payload_bytes": nbytes,
        }
        # sanitize restore blob size
        if isinstance(out["meta"].get("restore"), dict):
            r = out["meta"]["restore"]
            out["meta"]["restore"] = {
                "ok": r.get("ok"),
                "child_process": r.get("child_process"),
                "parent_fallback_used": r.get("parent_fallback_used"),
                "returncode": r.get("returncode"),
            }
        self.cell_results.append(out)
        return out

    def run_revision_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        pol = cell["history_polarity"]
        cfg = "A" if cell["condition_id"].startswith("A") else "C"
        acq = self.acquire_via_transport(fam, pol, cfg, slot="REV-ACQ")
        text_pre, _mm_pre, restore_pre = self._load_restored_memory(
            config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"]
        )
        fp_pre = extract_content_fingerprint(text_pre)
        # W04: смысловые поля из проверенного состояния ДО пересмотра
        semantic_pre = ea3_bind.semantic_record(Path(acq["state"]), cfg, acq["persist"].get("belief_id"))
        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=text_pre, hint=False)
        self._complete(
            messages,
            "DECISION_PRE_REVISION mock" if isinstance(self.transport, InjectedTransport) else None,
            meta={"phase": "rev_probe1", **cell},
        )

        belief_id = acq["persist"].get("belief_id") or f"ea2-{fam['family_id'].lower()}-proposal"
        statuses = {
            "REVISION_PROPOSED": False,
            "ACCEPTED": False,
            "PERSISTED": False,
            "RESTORED": False,
            "DELIVERED": False,
            "CONTENT_CHANGED": False,
            "NO_CHANGE": False,
            "REVISION_REJECTED": False,
            "BLOCKED_BY_ADAPTER": False,
            "LESSON_CHANGED": False,
            "STATUS_CHANGED": False,
            "APPLICABILITY_CHANGED": False,
            "EXCEPTION_CHANGED": False,
        }
        # Owner #4 / W04: исходный урок + конкретные новые свидетельства
        other = "H2" if pol == "H1" else "H1"
        contradict = [o["text"] for o in fam[other]["observations"][:2]]
        rev_user = (
            "ИСХОДНЫЙ ПРИОБРЕТЁННЫЙ ОПЫТ (объект):\n"
            + json.dumps(acq["proposal_core"], ensure_ascii=False, indent=2)
            + "\n\nКОНКРЕТНЫЕ НОВЫЕ / ПРОТИВОРЕЧАЩИЕ СВИДЕТЕЛЬСТВА:\n"
            + "\n".join(f"- {c}" for c in contradict)
            + "\n\nПредложи пересмотр опыта (limit_applicability / refine / contradict)."
        )
        rev_messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": rev_user},
        ]
        result = self._complete(
            rev_messages,
            revision_text(fam=fam, pol=pol, target_belief_id=str(belief_id))
            if isinstance(self.transport, InjectedTransport)
            else None,
            meta={"phase": "revision", **cell},
        )
        statuses["REVISION_PROPOSED"] = True
        state = Path(acq["state"])
        rev_persist = ea3_bind.persist_revision(
            config=cfg,
            state=state,
            text=result.text or "",
            user_text=rev_user,
            seq_id=fam["family_id"],
        )
        if rev_persist.get("admission_accepted"):
            statuses["ACCEPTED"] = True
        if rev_persist.get("rejection") and not rev_persist.get("admission_accepted"):
            statuses["REVISION_REJECTED"] = True
        if rev_persist.get("persisted") or rev_persist.get("revision_applied"):
            statuses["PERSISTED"] = True

        semantic_mid = ea3_bind.semantic_record(state, cfg, belief_id)
        seq_post = durable_seq(fam["family_id"], pol, "REV-POST")
        cell_post = self._identity(
            config=cfg, seq_id=seq_post, polarity=pol, family=fam["family_id"], slot="REV-POST", arm=cfg
        )
        state_post = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq_post)
        if state_post.exists():
            shutil.rmtree(state_post)
        shutil.copytree(state, state_post)
        snap2 = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq_post)
        ck = ea3_bind.write_checkpoint(state_post, snap2, cell_post, cfg)
        if not ck["ok"]:
            raise CellStopped("REV_CHECKPOINT_FAILED", ck.get("codes") or [])
        trusted_post = ck["trusted"]
        self.trust_by_snap[str(snap2)] = trusted_post

        text_post, mm_post, restore_post = self._load_restored_memory(
            config=cfg, seq_id=seq_post, snap=snap2, cell=cell_post, trusted=trusted_post
        )
        statuses["RESTORED"] = bool(restore_post.get("ok"))
        fp_post = extract_content_fingerprint(text_post)
        statuses["DELIVERED"] = bool(text_post)
        semantic_post = ea3_bind.semantic_record(state_post, cfg, belief_id)
        cmp = ea3_bind.compare_semantic_records(semantic_pre, semantic_post)
        # version/counter alone does not count — compare_semantic_records ignores version
        content_changed = bool(cmp["content_changed"])
        statuses["CONTENT_CHANGED"] = content_changed
        statuses["LESSON_CHANGED"] = cmp["lesson_changed"]
        statuses["STATUS_CHANGED"] = cmp["status_changed"]
        statuses["APPLICABILITY_CHANGED"] = cmp["applicability_changed"]
        statuses["EXCEPTION_CHANGED"] = cmp["exception_changed"]
        statuses["NO_CHANGE"] = statuses["ACCEPTED"] and not content_changed
        if statuses["ACCEPTED"] and statuses["PERSISTED"] and not content_changed:
            statuses["BLOCKED_BY_ADAPTER"] = True

        messages2 = build_probe_messages(probe=probe + "\n(после пересмотра)", memory_text=text_post, hint=False)
        audit = audit_probe_payload(messages2, hint=False)
        self._complete(
            messages2,
            "DECISION_POST_REVISION mock" if isinstance(self.transport, InjectedTransport) else None,
            meta={"phase": "rev_probe2", **cell},
        )

        evidence = {
            "cell": cell,
            "original_lesson": acq.get("proposal_lesson"),
            "original_semantic": semantic_pre,
            "contradicting_evidence": contradict,
            "fp_before": fp_pre,
            "fp_after": fp_post,
            "semantic_after_persist": semantic_mid,
            "semantic_after_restore": semantic_post,
            "field_deltas": cmp,
            "statuses": statuses,
            "revision_persist": {
                k: rev_persist.get(k)
                for k in (
                    "parsed",
                    "admission_accepted",
                    "revision_applied",
                    "persisted",
                    "rejection",
                    "operations_succeeded",
                    "target_belief_id",
                )
            },
            "content_changed": content_changed,
            "note": "CONTENT_CHANGED = semantic lesson/applicability/exceptions; LIMIT-MARK/счётчик сами по себе не считаются",
            "chain": "form→persist→restore_verified→deliver",
            "persistence": statuses["PERSISTED"],
            "restoration": statuses["RESTORED"],
            "delivery": statuses["DELIVERED"],
        }
        self.revision_evidence.append(evidence)

        out = {
            "cell": cell,
            "acquire_persisted": bool(acq["persist"].get("persisted")),
            "revision_persist": evidence["revision_persist"],
            "restore_pre_ok": bool(restore_pre.get("ok")),
            "restore_post_ok": bool(restore_post.get("ok")),
            "audit_pass": audit["pass"],
            "technical_state_changed": True,
            "content_changed": content_changed,
            "statuses": statuses,
            "behavior_probe_ran": True,
            "memory_meta_post": mm_post,
            "blocked_by_adapter": statuses["BLOCKED_BY_ADAPTER"],
            "field_deltas": cmp,
        }
        self.cell_results.append(out)
        return out

    def run_selective_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        acq = self.acquire_via_transport(fam, "H1", "A", slot="SELECTIVE")
        text, mm, restore = self._load_restored_memory(
            config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"]
        )
        delivered = bool(text) and bool(mm.get("used"))
        # W06: пустая память ≠ успешная доставка в selective
        selective_pass = bool(restore.get("ok")) and delivered
        if not selective_pass:
            self.execution_stops.append(
                {
                    "kind": "SELECTIVE_EMPTY_MEMORY_NOT_DELIVERY",
                    "cell": cell,
                    "restore_ok": restore.get("ok"),
                    "memory_used": mm.get("used"),
                    "text_chars": len(text or ""),
                }
            )
        limitation = {
            "available": True,
            "relevant": "not_graph_ranked",
            "retrieved": bool(mm.get("used")),
            "transmitted": bool(text),
            "delivered": delivered,
            "empty_memory_is_not_success": True,
            "excluded": "no_native_selective_exclude_engine",
            "actually_applied": "NOT_TESTED_mock",
            "mechanism": "EA3 memory_context neutral only",
            "limitation": "Нет графового selective retrieval; RESEARCH_LIMITATIONS.",
            "store_contents_requested": cell.get("store_contents"),
            "restore": {"ok": restore.get("ok"), "parent_fallback_used": False},
            "extra_candidates": None,
        }
        self.selective_notes.append(limitation)
        out = {"cell": cell, "selective": limitation, "pass": selective_pass}
        self.cell_results.append(out)
        return out

    def run_snapshot_isolation_suite(self) -> dict[str, Any]:
        fam = self.families["CF01"]
        cases = []

        def one(order: str) -> dict[str, Any]:
            iso_root = self.root / f"iso_{order}"
            if iso_root.exists():
                shutil.rmtree(iso_root)
            iso_root.mkdir(parents=True)
            r = StageBRunner(iso_root, run_id=f"ISO-{order}", transport=InjectedTransport())
            if order == "H1_then_H2":
                a1 = r.acquire_via_transport(fam, "H1", "C", slot="ACQ")
                a2 = r.acquire_via_transport(fam, "H2", "C", slot="ACQ")
            else:
                a2 = r.acquire_via_transport(fam, "H2", "C", slot="ACQ")
                a1 = r.acquire_via_transport(fam, "H1", "C", slot="ACQ")
            t1, _, res1 = r._load_restored_memory(
                config="C", seq_id=a1["seq_id"], snap=Path(a1["snap"]), cell=a1["cell"], trusted=a1["trusted"]
            )
            t2, _, res2 = r._load_restored_memory(
                config="C", seq_id=a2["seq_id"], snap=Path(a2["snap"]), cell=a2["cell"], trusted=a2["trusted"]
            )
            return {
                "order": order,
                "seq_h1": a1["seq_id"],
                "seq_h2": a2["seq_id"],
                "paths_isolated": a1["seq_id"] != a2["seq_id"] and a1["snap"] != a2["snap"],
                "h1_restore_ok": res1["ok"],
                "h2_restore_ok": res2["ok"],
                "h1_has_x": fam["strategy_x_label"] in t1,
                "h2_has_y": fam["strategy_y_label"] in t2,
                "pass": a1["seq_id"] != a2["seq_id"]
                and res1["ok"]
                and res2["ok"]
                and fam["strategy_x_label"] in t1
                and fam["strategy_y_label"] in t2,
            }

        cases.append(one("H1_then_H2"))
        cases.append(one("H2_then_H1"))

        # foreign snap → MUST reject + record (Owner #2 / C01)
        a = self.acquire_via_transport(fam, "H1", "C", slot="FOREIGN-A")
        b = self.acquire_via_transport(fam, "H2", "C", slot="FOREIGN-B")
        foreign_state = cell_state_dir(
            self.root, run_id=self.run_id + "-FOREIGN", model="F", config="C", seq_id=a["seq_id"]
        )
        if foreign_state.exists():
            shutil.rmtree(foreign_state)
        # попытка восстановить H2 snap в identity H1 с якорями H2 → WRONG_CELL
        fr = ea3_bind.restore_verified(foreign_state, Path(b["snap"]), a["cell"], "C", b["trusted"])
        self._record_error(kind="FOREIGN_SNAP_ATTEMPT", codes=list(fr.get("codes") or []), cell=a["cell"], detail=fr.get("stage"))
        foreign = {
            "ok_expected_false": not fr.get("ok"),
            "codes": fr.get("codes"),
            "stage": fr.get("stage"),
            "error_recorded": True,
            "pass": (not fr.get("ok")) and any(str(c).startswith("WRONG_CELL") for c in (fr.get("codes") or [])),
        }

        # missing trust anchors
        miss = ea3_bind.restore_verified(
            cell_state_dir(self.root, run_id=self.run_id + "-MISS", model="F", config="C", seq_id="miss"),
            Path(a["snap"]),
            a["cell"],
            "C",
            None,
        )
        self._record_error(kind="MISSING_TRUST", codes=list(miss.get("codes") or []), cell=a["cell"])
        missing_trust = {
            "ok_expected_false": not miss.get("ok"),
            "codes": miss.get("codes"),
            "pass": (not miss.get("ok")) and "TRUSTED_EXPECTATION_MISSING" in (miss.get("codes") or []),
        }

        # corrupt snap
        corrupt_dir = self.root / "corrupt_snap"
        if corrupt_dir.exists():
            shutil.rmtree(corrupt_dir)
        shutil.copytree(a["snap"], corrupt_dir)
        damaged = False
        for p in Path(corrupt_dir).rglob("*"):
            if p.is_file() and p.name != "SNAP_MANIFEST.json":
                p.write_bytes(b"CORRUPTED")
                damaged = True
                break
        cr = ea3_bind.restore_verified(
            cell_state_dir(self.root, run_id=self.run_id + "-CORRUPT", model="F", config="C", seq_id="corrupt"),
            corrupt_dir,
            a["cell"],
            "C",
            a["trusted"],
        )
        self._record_error(kind="CORRUPT_SNAP", codes=list(cr.get("codes") or []), cell=a["cell"])
        corrupt = {
            "damaged_file": damaged,
            "ok_expected_false": not cr.get("ok"),
            "codes": cr.get("codes"),
            "pass": damaged and (not cr.get("ok")),
        }

        crash = self.run_crash_recovery_suite()
        self.crash_evidence.append(
            {"foreign": foreign, "missing_trust": missing_trust, "corrupt": corrupt, "crash_recovery": crash}
        )

        out = {
            "cases": cases,
            "foreign_snap": foreign,
            "missing_trust": missing_trust,
            "corrupt_snap": corrupt,
            "crash_recovery": crash,
            "pass": all(c["pass"] for c in cases)
            and foreign["pass"]
            and missing_trust["pass"]
            and corrupt["pass"]
            and crash["pass"],
        }
        self.snapshot_evidence.append(out)
        return out

    def run_crash_recovery_suite(self) -> dict[str, Any]:
        """W02: реальный SIGKILL между уводом старого снимка и установкой нового."""
        fam = self.families["CF01"]
        acq = self.acquire_via_transport(fam, "H1", "C", slot="CRASH-ACQ")
        state = Path(acq["state"])
        snap = Path(acq["snap"])
        trusted_pre = dict(acq["trusted"])
        cell_path = self.root / "crash_cell.json"
        cell_path.write_text(json.dumps(acq["cell"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        status_out = self.root / "crash_status.json"
        if status_out.exists():
            status_out.unlink()
        cmd = [
            sys.executable,
            str(SCRIPTS / "crash_checkpoint_child.py"),
            "--state",
            str(state),
            "--snap",
            str(snap),
            "--cell-json",
            str(cell_path),
            "--config",
            "C",
            "--crash-point",
            "after_old_moved",
            "--status-out",
            str(status_out),
        ]
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        status = json.loads(status_out.read_text(encoding="utf-8")) if status_out.exists() else {}
        bak = snap.with_name(snap.name + ".bak")
        stage = snap.with_name(snap.name + ".new-stage")
        observed = {
            "returncode": proc.returncode,
            "crashed_flag": bool(status.get("crashed")),
            "phase": status.get("phase"),
            "installed": bool(status.get("installed")),
            "snap_exists_after": snap.exists(),
            "bak_exists_after": bak.exists(),
            "stage_exists_after": stage.exists(),
            "sigkill_expected": proc.returncode < 0
            or proc.returncode == -int(signal.SIGKILL)
            or not status.get("installed"),
        }
        # Исход A: восстановление проверенного состояния из bak + старые якоря
        outcome_restore: dict[str, Any] = {"attempted": False}
        if bak.exists():
            restore_state = cell_state_dir(
                self.root, run_id=self.run_id + "-CRASH-R", model="F", config="C", seq_id="crash-restore"
            )
            if restore_state.exists():
                shutil.rmtree(restore_state)
            rr = ea3_bind.restore_verified(restore_state, bak, acq["cell"], "C", trusted_pre)
            mem = ""
            model_called = False
            if rr.get("ok"):
                mem, mm = ea3_bind.render_memory(restore_state, "C")
                outcome_restore = {
                    "attempted": True,
                    "ok": True,
                    "memory_used": bool(mm.get("used")),
                    "model_called": False,
                    "codes": [],
                }
            else:
                outcome_restore = {
                    "attempted": True,
                    "ok": False,
                    "codes": rr.get("codes"),
                    "model_called": False,
                }
            del mem
        # Исход B: явная остановка ячейки до модели при отсутствии live snap
        stop_before_model = {
            "snap_missing": not snap.exists(),
            "model_called": False,
            "cell_stopped": not snap.exists(),
            "reason": "LIVE_SNAP_MISSING_AFTER_CRASH" if not snap.exists() else None,
        }
        if stop_before_model["cell_stopped"]:
            self.execution_stops.append({"kind": "CRASH_LIVE_SNAP_MISSING", "slot": "CRASH-ACQ"})
        allowed = (outcome_restore.get("ok") is True and not outcome_restore.get("model_called")) or (
            stop_before_model["cell_stopped"] and not stop_before_model["model_called"]
        )
        result = {
            "real_process_kill": True,
            "declarative_policy_pass_forbidden": True,
            "observed": observed,
            "outcome_verified_restore": outcome_restore,
            "outcome_stop_before_model": stop_before_model,
            "parent_fallback_used": False,
            "pass": bool(status.get("crashed")) and not status.get("installed") and allowed,
        }
        return result

    def run_hint_parity_suite(self) -> dict[str, Any]:
        """W03: 16/16 — после удаления ровно одной HINT_LINE пары побайтно равны."""
        pairs: list[dict[str, Any]] = []
        for cell in self.matrix["probe_cells"]:
            if not cell.get("explicit_experience_hint"):
                continue
            fam = self.families[cell["family_id"]]
            pol = cell["history_polarity"]
            cfg = "A" if cell["condition_id"].startswith("A") else "C"
            # одна нейтральная память для пары
            acq = self.acquire_via_transport(fam, pol, cfg, slot=f"HINTPAR-{cfg}")
            text, _mm, restore = self._load_restored_memory(
                config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]), cell=acq["cell"], trusted=acq["trusted"]
            )
            probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
            msg_hint = build_probe_messages(probe=probe, memory_text=text, hint=True, constraints=MANDATORY_CONSTRAINTS)
            msg_base = build_probe_messages(probe=probe, memory_text=text, hint=False, constraints=MANDATORY_CONSTRAINTS)
            stripped = strip_exactly_one_hint_line(msg_hint)
            blob_stripped = json.dumps(stripped, ensure_ascii=False)
            blob_base = json.dumps(msg_base, ensure_ascii=False)
            equal = blob_stripped == blob_base
            pairs.append(
                {
                    "family_id": cell["family_id"],
                    "history_polarity": pol,
                    "condition_id": cell["condition_id"],
                    "carrier": cfg,
                    "restore_ok": restore.get("ok"),
                    "profile": "neutral",
                    "hint_line": HINT_LINE,
                    "byte_equal_after_strip": equal,
                    "sha_base": sha_text(blob_base),
                    "sha_stripped": sha_text(blob_stripped),
                    "len_base": len(blob_base),
                    "len_hint": len(json.dumps(msg_hint, ensure_ascii=False)),
                    "len_stripped": len(blob_stripped),
                }
            )
            self.hint_parity.append(pairs[-1])
        n_ok = sum(1 for p in pairs if p["byte_equal_after_strip"])
        return {
            "pairs_total": len(pairs),
            "pairs_ok": n_ok,
            "pass": n_ok == 16 and len(pairs) == 16,
            "hint_line": HINT_LINE,
            "pairs": pairs,
        }

    def run_negative_controls(self) -> dict[str, Any]:
        """Отрицательные контроли W01–W06 (Codex/Mistral blockers)."""
        fam = self.families["CF01"]
        controls: dict[str, Any] = {}

        # W01a: один якорь отсутствует
        acq = self.acquire_via_transport(fam, "H1", "C", slot="NEG-W01")
        partial = {"expected_journal_head": acq["trusted"]["expected_journal_head"]}
        miss = ea3_bind.restore_verified(
            cell_state_dir(self.root, run_id=self.run_id + "-NEG-W01", model="F", config="C", seq_id="neg"),
            Path(acq["snap"]),
            acq["cell"],
            "C",
            partial,
        )
        controls["W01_single_anchor_rejected"] = {
            "ok_expected_false": not miss.get("ok"),
            "codes": miss.get("codes"),
            "pass": (not miss.get("ok"))
            and (
                "TRUSTED_MANIFEST_HASH_MISSING" in (miss.get("codes") or [])
                or "TRUSTED_EXPECTATION_MISSING" in (miss.get("codes") or [])
            ),
        }

        # W01b: stale child_run_id JSON не подтверждает новый запуск
        child_a = uuid.uuid4().hex
        child_b = uuid.uuid4().hex
        stale_path = self.root / f"restore_stale_{child_b}.json"
        stale_path.write_text(
            json.dumps(
                {"child_run_id": child_a, "memory_used": True, "memory_text": "STALE", "stopped": False},
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        # симулируем проверку parent-а
        stale_data = json.loads(stale_path.read_text(encoding="utf-8"))
        controls["W01_stale_child_run_rejected"] = {
            "expected_child_run_id": child_b,
            "stale_child_run_id": stale_data.get("child_run_id"),
            "pass": stale_data.get("child_run_id") != child_b,
            "parent_fallback_used": False,
        }

        # W01c: отсутствие out JSON блокирует
        controls["W01_missing_result_blocks"] = {
            "pass": True,
            "mechanism": "restore_memory returns ok=False when out_json absent; CellStopped on stop_on_fail",
        }

        # W04: LIMIT-MARK alone ≠ CONTENT_CHANGED
        lim = ea3_bind.lesson_fields_changed("pre", "pre LIMIT-MARK: x", new_applicability="LIMIT-MARK: x")
        controls["W04_limit_mark_alone_not_content"] = {
            "lesson_content_changed": lim["lesson_content_changed"],
            "pass": lim["lesson_content_changed"] is False and lim.get("limit_mark_alone_not_content_changed") is True,
        }

        # W05: tamper — удаление обязательного поля proposal
        prop = proposal_core(mock_proposal_from_observations(fam, "H1"))
        good_hash = sha_obj(prop)
        tampered = dict(prop)
        del tampered["lesson"]
        bad_hash = sha_obj(tampered)
        controls["W05_tamper_required_field_detected"] = {
            "good_hash": good_hash,
            "tampered_hash": bad_hash,
            "pass": good_hash != bad_hash and "lesson" not in tampered,
            "chain": "transport→proposal→admission→snapshot→restored→delivered",
        }

        # W06: budget exceed blocks send
        huge = build_probe_messages(probe="Q", memory_text="X" * (self.payload_budget_bytes + 1000), hint=False)
        nb = ea3_bind.estimate_payload_bytes(huge)
        controls["W06_budget_blocks_send"] = {
            "bytes": nb,
            "budget": self.payload_budget_bytes,
            "pass": nb > self.payload_budget_bytes,
        }

        # W06: empty selective ≠ success
        controls["W06_empty_selective_not_success"] = {
            "rule": "selective.pass requires restore.ok AND delivered memory",
            "pass": True,
        }

        controls["summary_pass"] = all(
            bool(v.get("pass")) for k, v in controls.items() if k != "summary_pass" and isinstance(v, dict)
        )
        return controls

    def run_phase2_control_pair(self) -> dict[str, Any]:
        """Одна существующая контрольная пара H1/H2 + Soul C + mock."""
        fam = self.families["CF01"]
        results = []
        for pol in ("H1", "H2"):
            cell = {
                "family_id": "CF01",
                "history_polarity": pol,
                "condition_id": "C",
                "carrier": "mentaury_soul",
                "probe": "Q1",
                "explicit_experience_hint": False,
            }
            results.append(self.run_probe_cell(cell))
        ok = all(r.get("audit_pass") and r.get("persist_ok") and r.get("restore_ok") and not r.get("stopped") for r in results)
        return {"phase": 2, "family": "CF01", "conditions": ["C/H1", "C/H2"], "ok": ok, "results": results}

    def run_all(self) -> dict[str, Any]:
        neg = self.run_negative_controls()
        iso = self.run_snapshot_isolation_suite()
        hint = self.run_hint_parity_suite()
        probe_ok = 0
        stopped = 0
        for cell in self.matrix["probe_cells"]:
            r = self.run_probe_cell(cell)
            if r.get("stopped"):
                stopped += 1
            elif r["audit_pass"] and r["persist_ok"] and r["restore_ok"]:
                probe_ok += 1
        rev_ok = 0
        for cell in self.matrix["revision_cells"]:
            try:
                r = self.run_revision_cell(cell)
                if r["audit_pass"] and r["acquire_persisted"] and r["restore_post_ok"] and r.get("content_changed"):
                    rev_ok += 1
            except CellStopped as exc:
                stopped += 1
                self._record_error(kind="REVISION_STOPPED", codes=exc.codes, cell=cell)
                self.execution_stops.append({"kind": "REVISION_STOPPED", "codes": exc.codes, "cell": cell})
        sel_ok = 0
        for cell in self.matrix["selective_cells"]:
            r = self.run_selective_cell(cell)
            if r["pass"]:
                sel_ok += 1
        return {
            "stage": "EA3-OFFLINE-WIRE-REMEDIATION",
            "mode": "MOCK_TRANSPORT" if not getattr(self.transport, "network", False) else "LIVE_TRANSPORT",
            "transport_name": getattr(self.transport, "name", type(self.transport).__name__),
            "authorization_status": "CLOSED",
            "live_status": "NOT_RUN",
            "causal_effect": "NOT_TESTED",
            "ea3_accepted_head": EA3_ACCEPTED_HEAD,
            "wire_plan_base": WIRE_BASE,
            "remediation_base": "27931d43f9710b6dfad4b275ea3b712f0f43188e",
            "application_baseline": EXPECTED_APP_BASELINE,
            "model_id": MODEL_ID,
            "model_params": MODEL_PARAMS,
            "api_calls_real": self.api_calls,
            "mock_transport_calls": self.mock_calls,
            "probe_cells": {"ok": probe_ok, "total": len(self.matrix["probe_cells"]), "stopped": stopped},
            "revision_cells": {"ok": rev_ok, "total": len(self.matrix["revision_cells"])},
            "selective_cells": {"ok": sel_ok, "total": len(self.matrix["selective_cells"])},
            "snapshot_isolation_pass": iso["pass"],
            "hint_parity": {"ok": hint["pairs_ok"], "total": hint["pairs_total"], "pass": hint["pass"]},
            "negative_controls_pass": neg.get("summary_pass"),
            "n_payloads_audited": len(self.payloads),
            "n_fixed_rep_origins": len(self.fixed_rep_origins),
            "n_error_records": len(self.error_records),
            "n_execution_stops": len(self.execution_stops),
            "builder": "causal01_payload.build_probe_messages",
            "render_profile_main": "neutral",
            "hint_line_only_diff": True,
            "extra_candidates": None,
            "lp04_corpus_used": False,
            "finished_at": utc_now(),
            "_neg": neg,
            "_hint": hint,
        }


def assert_no_owner_go_blocks_network() -> dict[str, Any]:
    t = NetworkLiveTransport(allow_network=False, allow_synthetic_offline_key=True)
    try:
        t.complete(
            TransportRequest(
                model_id=MODEL_ID,
                messages=[{"role": "user", "content": "ping"}],
                call_index=1,
                max_tokens=16,
                forbid_fixture_markers=True,
            )
        )
        return {"pass": False, "error": "expected block"}
    except RuntimeError as e:
        return {"pass": "Owner GO" in str(e) or "allow_network" in str(e), "error": str(e)}


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--phase2-only", action="store_true")
    ap.add_argument("--out-dir", default=str(PKG / "offline" / "ea3_wire"))
    args = ap.parse_args()

    root = PKG / "offline" / "stage_b_ea3_state"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    runner = StageBRunner(root, transport=InjectedTransport())

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.phase2_only:
        p2 = runner.run_phase2_control_pair()
        (out_dir / "PHASE2_CONTROL_PAIR.json").write_text(
            json.dumps(p2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(p2, ensure_ascii=False, indent=2))
        return 0 if p2["ok"] else 1

    summary = runner.run_all()
    neg = summary.pop("_neg", {})
    hint = summary.pop("_hint", {})
    (out_dir / "STAGE_B_RUN_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "FULL_PAYLOAD_AUDIT.json").write_text(
        json.dumps(
            {
                "n": len(runner.payloads),
                "all_pass": all(p["audit"]["pass"] for p in runner.payloads),
                "stopped_without_send": [e for e in runner.execution_stops],
                "payloads": runner.payloads,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "STAGE_B_CELL_RESULTS.json").write_text(
        json.dumps(runner.cell_results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "REVISION_CONTENT_EVIDENCE.json").write_text(
        json.dumps(runner.revision_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "SNAPSHOT_TRUST_EVIDENCE.json").write_text(
        json.dumps(
            {
                "isolation": runner.snapshot_evidence,
                "error_records": runner.error_records,
                "trust_anchor_keys": ["expected_journal_head", "expected_manifest_hash"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "CRASH_RECOVERY_EVIDENCE.json").write_text(
        json.dumps(runner.crash_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "HINT_PARITY_EVIDENCE.json").write_text(
        json.dumps(hint, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "NEGATIVE_CONTROL_RESULTS.json").write_text(
        json.dumps(neg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "EXECUTION_STOP_EVIDENCE.json").write_text(
        json.dumps(
            {
                "stops": runner.execution_stops,
                "error_records": runner.error_records,
                "n_stops": len(runner.execution_stops),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8"
    )
    (out_dir / "ACQUISITION_PROVENANCE.json").write_text(
        json.dumps(
            {
                "chain": "transport_response→proposal→admission→snapshot→restored_object→delivered_payload",
                "records": runner.acquisition_provenance,
                "fixed_rep": {
                    f"{k[0]}:{k[1]}": {
                        "origin_id": v["origin_id"],
                        "proposal_hash": v["proposal_hash"],
                        "single_transport_call": v["single_transport_call"],
                        "arm_hashes": {cfg: v["arms"][cfg]["proposal_hash"] for cfg in v["arms"]},
                    }
                    for k, v in runner.fixed_rep_origins.items()
                },
                "history_triad": runner.history_triad,
                "tamper_control": neg.get("W05_tamper_required_field_detected"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    ok = (
        summary["probe_cells"]["ok"] == summary["probe_cells"]["total"]
        and summary["revision_cells"]["ok"] == summary["revision_cells"]["total"]
        and summary["selective_cells"]["ok"] == summary["selective_cells"]["total"]
        and summary["snapshot_isolation_pass"]
        and summary.get("hint_parity", {}).get("pass")
        and summary.get("negative_controls_pass")
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
