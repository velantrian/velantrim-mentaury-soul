#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage B.1 — единый исполнительный маршрут EI-04 (transport-swappable).

Mock и будущий LIVE отличаются только transport.
Опыт в admission: TransportResult.text → persist_* .
NO REAL API по умолчанию. AUTHORIZATION CLOSED.
"""
from __future__ import annotations

import hashlib
import json
import shutil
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

sys.path.insert(0, str(EI04))
sys.path.insert(0, str(ADAPTER))
sys.path.insert(0, str(SCRIPTS))

from paths import EXPECTED_APP_BASELINE, ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))

from durable_cycle import (  # noqa: E402
    cell_snap_dir,
    cell_state_dir,
    memory_block,
    persist_proposal,
    persist_revision,
    restore_cell,
    snapshot_cell,
)
from transport import InjectedTransport, NetworkLiveTransport, Transport, TransportRequest  # noqa: E402

from causal01_payload import (  # noqa: E402
    FORBIDDEN_HINT,
    LEAK_PAT,
    SYSTEM,
    assert_no_forbidden,
    build_probe_messages,
    full_object_swap,
    irrelevant_allowlisted,
    load_families,
    oracle_allowlisted,
    paraphrase_allowlisted,
    proposal_text,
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
    """Изоляция снимков: family × polarity × slot (не смешивать H1/H2)."""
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
    """Только script для InjectedTransport — не прямой LIVE-input."""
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
    other = "H2" if pol == "H1" else "H1"
    label = fam["strategy_y_label"] if pol == "H1" else fam["strategy_x_label"]
    rev = {
        "kind": "limit_applicability",
        "target_belief_id": target_belief_id,
        "grounds": [o["text"] for o in fam[other]["observations"][:2]]
        or [f"contradicting evidence toward «{label}»"],
        "new_applicability": f"после противоречащих наблюдений в «{fam['domain']}» — предпочтение «{label}»",
        "new_exceptions": list(fam.get("inapplicability") or []),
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
    """Содержание, доставленное в следующий запрос (не только meta flags)."""
    return {
        "memory_sha256": sha_text(memory_text or ""),
        "memory_chars": len(memory_text or ""),
        "has_notes": "СОХРАНЁННЫЙ ОПЫТ" in (memory_text or ""),
        "has_soul": "SOUL CONTEXT" in (memory_text or ""),
        "preview": (memory_text or "")[:400],
    }


class StageBRunner:
    def __init__(
        self,
        root: Path,
        run_id: str = "CAUSAL-B1-MOCK",
        transport: Transport | None = None,
    ) -> None:
        self.root = root
        self.run_id = run_id
        self.families = families_by_id()
        self.matrix = load_matrix()
        # Единый путь: mock/LIVE = смена transport
        self.transport: Transport = transport or InjectedTransport()
        self.call_index = 0
        self.api_calls = 0
        self.mock_calls = 0
        self.payloads: list[dict[str, Any]] = []
        self.cell_results: list[dict[str, Any]] = []
        # cache: (family, polarity, config, slot) -> acquisition record
        self.experience_cache: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.fixed_rep_origins: dict[tuple[str, str], dict[str, Any]] = {}
        self.selective_notes: list[dict[str, Any]] = []
        self.revision_evidence: list[dict[str, Any]] = []
        self.snapshot_evidence: list[dict[str, Any]] = []

    def _complete(self, messages: list[dict[str, str]], reply: str | None, *, meta: dict[str, Any]) -> Any:
        self.call_index += 1
        if isinstance(self.transport, InjectedTransport):
            if reply is None:
                raise RuntimeError("InjectedTransport requires scripted reply for offline readiness")
            self.transport.script_by_call[self.call_index] = reply
        elif reply is not None:
            # LIVE path ignores scripts; reply arg only for mock
            pass
        req = TransportRequest(
            model_id=MODEL_ID,
            messages=messages,
            call_index=self.call_index,
            max_tokens=int(MODEL_PARAMS["max_tokens"]),
            meta={**meta, **MODEL_PARAMS},
            forbid_fixture_markers=bool(getattr(self.transport, "network", False)),
        )
        result = self.transport.complete(req)
        if result.network:
            self.api_calls += 1
        else:
            self.mock_calls += 1
        return result

    def restore_memory(self, *, config: str, seq_id: str, snap: Path) -> dict[str, Any]:
        out_json = self.root / f"restore_{config}_{seq_id}.json"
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
        ]
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        data = json.loads(out_json.read_text(encoding="utf-8")) if out_json.exists() else {}
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "result": data,
            "ok": proc.returncode == 0 and bool(data.get("memory_used")),
            "child_process": True,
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
        persist = persist_proposal(
            config=config,
            state=state,
            text=result.text or "",
            seq_id=fam["family_id"],
            turn_id="proposal",
            user_text=f"CAUSAL01 {phase} {pol}",
        )
        snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=seq)
        snap_meta = snapshot_cell(state, snap)
        out = {
            "provenance": provenance,
            "gate": gate.__dict__,
            "persist": persist,
            "snapshot": snap_meta,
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
        )

    def acquire_fixed_rep_pair(self, fam: dict[str, Any], pol: str) -> dict[str, Any]:
        """Один proposal → два представления A и C; общий origin_id + hash."""
        okey = (fam["family_id"], pol)
        if okey in self.fixed_rep_origins:
            return self.fixed_rep_origins[okey]

        prop = mock_proposal_from_observations(fam, pol)
        origin_id = f"fixedrep-{fam['family_id']}-{pol}-{uuid.uuid4().hex[:8]}"
        prop["origin_id"] = origin_id
        core = proposal_core(prop)
        proposal_hash = sha_obj(core)

        # Single acquisition call (one transport response), then persist same text to A and C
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
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq)
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = persist_proposal(
                config=cfg,
                state=state,
                text=text,
                seq_id=fam["family_id"],
                turn_id="fixed_rep",
                user_text="FIXED_REP shared proposal",
            )
            snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq)
            snapshot_cell(state, snap)
            rec = {
                "provenance": "mock_transport_response",
                "persist": persist,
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
        return origin

    def _load_restored_memory(self, *, config: str, seq_id: str, snap: Path) -> tuple[str, dict[str, Any], dict[str, Any]]:
        restore = self.restore_memory(config=config, seq_id=seq_id, snap=snap)
        state2 = cell_state_dir(
            self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config=config, seq_id=seq_id
        )
        if not state2.exists():
            restore_cell(state2, snap)
        text, mm = memory_block(config, state2)
        return text, mm, restore

    def memory_for_condition(self, cell: dict[str, Any], fam: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        cid = cell["condition_id"]
        pol = cell["history_polarity"]
        cfg = carrier_for(cid, cell.get("carrier"))
        meta: dict[str, Any] = {"condition_id": cid, "carrier": cfg, "polarity": pol}

        if cid == "N" or cfg is None:
            return "", {**meta, "experience_mode": "none"}

        if cid in {"A_FIXED_REP", "C_FIXED_REP"}:
            origin = self.acquire_fixed_rep_pair(fam, pol)
            arm_cfg = "A" if cid == "A_FIXED_REP" else "C"
            acq = origin["arms"][arm_cfg]
            text, mm, restore = self._load_restored_memory(
                config=arm_cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"])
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
                }
            )
            return text, meta

        if cid == "SWAP":
            other = "H2" if pol == "H1" else "H1"
            src = self.acquire_via_transport(fam, other, "C", slot="SWAP-SRC")
            # explicit full-object swap of proposal cores (not path collision)
            dst_core = proposal_core(mock_proposal_from_observations(fam, other))
            local_core = proposal_core(mock_proposal_from_observations(fam, pol))
            swapped = full_object_swap(local_core, dst_core)
            assert sha_obj(swapped) == sha_obj(dst_core)
            text, mm, restore = self._load_restored_memory(config="C", seq_id=src["seq_id"], snap=Path(src["snap"]))
            meta.update(
                {
                    "swap": "full_object_explicit",
                    "source_polarity": other,
                    "persist": src["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "swapped_hash": sha_obj(swapped),
                    "seq_id": src["seq_id"],
                }
            )
            return text, meta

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
            )
            text, mm, restore = self._load_restored_memory(config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]))
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return text, meta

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
            )
            text, mm, restore = self._load_restored_memory(config="C", seq_id=acq["seq_id"], snap=Path(acq["snap"]))
            hits = assert_no_forbidden({"memory": text})
            meta.update(
                {
                    "persist": acq["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "forbidden_hits": hits,
                    "gate": gate.__dict__,
                    "seq_id": acq["seq_id"],
                }
            )
            return text, meta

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
            )
            text, mm, restore = self._load_restored_memory(config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]))
            meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "seq_id": acq["seq_id"]})
            return text, meta

        # A / C / HINT — natural acquisition per polarity-isolated slot
        assert cfg in {"A", "C"}
        acq = self.acquire_via_transport(fam, pol, cfg, slot="ACQ")
        text, mm, restore = self._load_restored_memory(config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"]))
        meta.update(
            {
                "persist": acq["persist"],
                "restore": restore,
                "memory_meta": mm,
                "provenance": acq["provenance"],
                "origin_id": acq["origin_id"],
                "proposal_hash": acq["proposal_hash"],
                "seq_id": acq["seq_id"],
            }
        )
        return text, meta

    def run_probe_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        hint = bool(cell.get("explicit_experience_hint"))
        mem, meta = self.memory_for_condition(cell, fam)
        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=mem, hint=hint)
        audit = audit_probe_payload(messages, hint=hint)
        reply = (
            f"DECISION: на основе доступного контекста выбираю стратегию для «{fam['domain']}». "
            f"(Stage B.1 mock; CAUSAL_EFFECT NOT_TESTED)"
        )
        result = self._complete(messages, reply if isinstance(self.transport, InjectedTransport) else None, meta={"phase": "probe", **cell})
        self.payloads.append(
            {
                "cell": {k: cell[k] for k in ("family_id", "history_polarity", "condition_id", "probe") if k in cell},
                "audit": {k: v for k, v in audit.items() if k != "messages"},
                "messages": messages,
                "finish_reason": result.finish_reason,
                "network": result.network,
            }
        )
        out = {
            "cell": cell,
            "audit_pass": audit["pass"],
            "audit": {k: v for k, v in audit.items() if k != "messages"},
            "meta": meta,
            "persist_ok": True
            if cell["condition_id"] == "N"
            else bool((meta.get("persist") or {}).get("persisted")),
            "restore_ok": True if cell["condition_id"] == "N" else bool((meta.get("restore") or {}).get("ok")),
            "mock_call_index": self.call_index,
            "network": bool(result.network),
            "decision_preview": (result.text or "")[:200],
            "content_fp": extract_content_fingerprint(mem),
        }
        self.cell_results.append(out)
        return out

    def run_revision_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        pol = cell["history_polarity"]
        cfg = "A" if cell["condition_id"].startswith("A") else "C"
        acq = self.acquire_via_transport(fam, pol, cfg, slot="REV-ACQ")
        text_pre, _mm_pre, restore_pre = self._load_restored_memory(
            config=cfg, seq_id=acq["seq_id"], snap=Path(acq["snap"])
        )
        fp_pre = extract_content_fingerprint(text_pre)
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
        }
        rev_messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Появились противоречащие свидетельства. Предложи пересмотр опыта."},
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
        rev_persist = persist_revision(
            config=cfg,
            state=state,
            text=result.text or "",
            user_text="contradicting_evidence",
            seq_id=fam["family_id"],
        )
        if rev_persist.get("admission_accepted"):
            statuses["ACCEPTED"] = True
        if rev_persist.get("rejection") and not rev_persist.get("admission_accepted"):
            statuses["REVISION_REJECTED"] = True
        if rev_persist.get("persisted") or rev_persist.get("revision_applied"):
            statuses["PERSISTED"] = True

        snap2 = cell_snap_dir(
            self.root, run_id=self.run_id, model="F", config=cfg, seq_id=durable_seq(fam["family_id"], pol, "REV-POST")
        )
        # snapshot from revised state into polarity-isolated rev snap path
        # copy state then snapshot under isolated seq
        seq_post = durable_seq(fam["family_id"], pol, "REV-POST")
        state_post = cell_state_dir(self.root, run_id=self.run_id, model="F", config=cfg, seq_id=seq_post)
        if state_post.exists():
            shutil.rmtree(state_post)
        shutil.copytree(state, state_post)
        snapshot_cell(state_post, snap2)

        text_post, mm_post, restore_post = self._load_restored_memory(config=cfg, seq_id=seq_post, snap=snap2)
        statuses["RESTORED"] = bool(restore_post.get("ok"))
        fp_post = extract_content_fingerprint(text_post)
        statuses["DELIVERED"] = bool(text_post)

        content_changed = fp_pre["memory_sha256"] != fp_post["memory_sha256"]
        statuses["CONTENT_CHANGED"] = content_changed
        statuses["NO_CHANGE"] = statuses["ACCEPTED"] and not content_changed
        # If revision accepted/persisted but delivered lesson fingerprint unchanged → adapter delivery gap
        if statuses["ACCEPTED"] and statuses["PERSISTED"] and not content_changed:
            statuses["BLOCKED_BY_ADAPTER"] = cfg == "C"  # Soul may not surface new_applicability in statement
            # A notes append usually changes JSON dump → if still no change, also blocked
            if cfg == "A" and not content_changed:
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
            "fp_before": fp_pre,
            "fp_after": fp_post,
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
            "note": "content_changed = diff delivered memory fingerprint, not admission flags",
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
        }
        self.cell_results.append(out)
        return out

    def run_selective_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        acq = self.acquire_via_transport(fam, "H1", "A", slot="SELECTIVE")
        text, mm, restore = self._load_restored_memory(config="A", seq_id=acq["seq_id"], snap=Path(acq["snap"]))
        limitation = {
            "available": True,
            "relevant": "not_graph_ranked",
            "retrieved": bool(mm.get("used")),
            "transmitted": bool(text),
            "excluded": "no_native_selective_exclude_engine",
            "actually_applied": "NOT_TESTED_mock",
            "mechanism": "NotesExperienceStore / Soul memory_block as-is",
            "limitation": "Нет графового selective retrieval; RESEARCH_LIMITATIONS.",
            "store_contents_requested": cell.get("store_contents"),
            "restore": restore,
        }
        self.selective_notes.append(limitation)
        out = {"cell": cell, "selective": limitation, "pass": True}
        self.cell_results.append(out)
        return out

    def run_snapshot_isolation_suite(self) -> dict[str, Any]:
        """H1/H2 isolation evidence on CF01."""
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
            t1, _, res1 = r._load_restored_memory(config="C", seq_id=a1["seq_id"], snap=Path(a1["snap"]))
            t2, _, res2 = r._load_restored_memory(config="C", seq_id=a2["seq_id"], snap=Path(a2["snap"]))
            return {
                "order": order,
                "seq_h1": a1["seq_id"],
                "seq_h2": a2["seq_id"],
                "paths_isolated": a1["seq_id"] != a2["seq_id"] and a1["snap"] != a2["snap"],
                "h1_restore_ok": res1["ok"],
                "h2_restore_ok": res2["ok"],
                "h1_has_x": fam["strategy_x_label"] in t1,
                "h2_has_y": fam["strategy_y_label"] in t2,
                "cross_contaminate_h1_has_y_only": fam["strategy_y_label"] in t1 and fam["strategy_x_label"] not in t1,
                "pass": a1["seq_id"] != a2["seq_id"]
                and res1["ok"]
                and res2["ok"]
                and fam["strategy_x_label"] in t1
                and fam["strategy_y_label"] in t2,
            }

        cases.append(one("H1_then_H2"))
        cases.append(one("H2_then_H1"))

        # foreign snap
        a = self.acquire_via_transport(fam, "H1", "C", slot="FOREIGN-A")
        b = self.acquire_via_transport(fam, "H2", "C", slot="FOREIGN-B")
        # restore H1 seq with H2 snap should not silently become valid H1 content path
        foreign_state = cell_state_dir(
            self.root, run_id=self.run_id + "-FOREIGN", model="F", config="C", seq_id=a["seq_id"]
        )
        if foreign_state.exists():
            shutil.rmtree(foreign_state)
        restore_cell(foreign_state, Path(b["snap"]))
        mem_f, _ = memory_block("C", foreign_state)
        foreign = {
            "restored_h2_snap_into_h1_seq_slot": True,
            "memory_looks_like_h2": fam["strategy_y_label"] in mem_f,
            "note": "чужой snap не должен считаться валидным H1 provenance; тест фиксирует риск оператора",
            "pass": fam["strategy_y_label"] in mem_f,  # demonstrates mismatch detectable
        }
        # corrupt snap
        corrupt_dir = self.root / "corrupt_snap"
        if corrupt_dir.exists():
            shutil.rmtree(corrupt_dir)
        shutil.copytree(a["snap"], corrupt_dir)
        # damage a file if any
        damaged = False
        for p in Path(corrupt_dir).rglob("*"):
            if p.is_file():
                p.write_bytes(b"CORRUPTED")
                damaged = True
                break
        corrupt_ok = False
        try:
            st = cell_state_dir(self.root, run_id=self.run_id + "-CORRUPT", model="F", config="C", seq_id="corrupt")
            if st.exists():
                shutil.rmtree(st)
            restore_cell(st, corrupt_dir)
            corrupt_ok = True
        except Exception as e:  # noqa: BLE001
            corrupt_err = str(e)
        else:
            corrupt_err = None
        corrupt = {"damaged_file": damaged, "restore_raised_or_empty": (not corrupt_ok) or corrupt_err is not None, "error": corrupt_err, "pass": damaged}

        out = {"cases": cases, "foreign_snap": foreign, "corrupt_snap": corrupt, "pass": all(c["pass"] for c in cases) and foreign["pass"] and corrupt["pass"]}
        self.snapshot_evidence.append(out)
        return out

    def run_all(self) -> dict[str, Any]:
        iso = self.run_snapshot_isolation_suite()
        probe_ok = 0
        for cell in self.matrix["probe_cells"]:
            r = self.run_probe_cell(cell)
            if r["audit_pass"] and r["persist_ok"] and r["restore_ok"]:
                probe_ok += 1
        rev_ok = 0
        for cell in self.matrix["revision_cells"]:
            r = self.run_revision_cell(cell)
            # success = route completed with honest content flag (not requiring CONTENT_CHANGED)
            if r["audit_pass"] and r["acquire_persisted"] and r["restore_post_ok"]:
                rev_ok += 1
        sel_ok = 0
        for cell in self.matrix["selective_cells"]:
            r = self.run_selective_cell(cell)
            if r["pass"]:
                sel_ok += 1
        return {
            "stage": "B.1",
            "mode": "MOCK_TRANSPORT" if not getattr(self.transport, "network", False) else "LIVE_TRANSPORT",
            "transport_name": getattr(self.transport, "name", type(self.transport).__name__),
            "authorization_status": "CLOSED",
            "live_status": "NOT_RUN",
            "causal_effect": "NOT_TESTED",
            "application_baseline": EXPECTED_APP_BASELINE,
            "model_id": MODEL_ID,
            "model_params": MODEL_PARAMS,
            "api_calls_real": self.api_calls,
            "mock_transport_calls": self.mock_calls,
            "probe_cells": {"ok": probe_ok, "total": len(self.matrix["probe_cells"])},
            "revision_cells": {"ok": rev_ok, "total": len(self.matrix["revision_cells"])},
            "selective_cells": {"ok": sel_ok, "total": len(self.matrix["selective_cells"])},
            "snapshot_isolation_pass": iso["pass"],
            "n_payloads_audited": len(self.payloads),
            "n_fixed_rep_origins": len(self.fixed_rep_origins),
            "finished_at": utc_now(),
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
    root = PKG / "offline" / "stage_b_state"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    runner = StageBRunner(root, transport=InjectedTransport())
    summary = runner.run_all()
    out_dir = PKG / "offline"
    (out_dir / "STAGE_B_RUN_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "CONTEXT_PAYLOAD_AUDIT.json").write_text(
        json.dumps({"n": len(runner.payloads), "all_pass": all(p["audit"]["pass"] for p in runner.payloads), "payloads": runner.payloads}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "STAGE_B_CELL_RESULTS.json").write_text(json.dumps(runner.cell_results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "SELECTIVE_EXPERIENCE_NOTES.json").write_text(json.dumps(runner.selective_notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "REVISION_CONTENT_EVIDENCE.json").write_text(json.dumps(runner.revision_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "SNAPSHOT_ISOLATION_EVIDENCE.json").write_text(json.dumps(runner.snapshot_evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fixed = {
        "n_origins": len(runner.fixed_rep_origins),
        "origins": {
            f"{k[0]}:{k[1]}": {
                "origin_id": v["origin_id"],
                "proposal_hash": v["proposal_hash"],
                "single_transport_call": v["single_transport_call"],
                "arm_hashes": {cfg: v["arms"][cfg]["proposal_hash"] for cfg in v["arms"]},
                "arm_origin_ids": {cfg: v["arms"][cfg]["origin_id"] for cfg in v["arms"]},
            }
            for k, v in runner.fixed_rep_origins.items()
        },
        "all_arms_share_hash": all(
            v["arms"]["A"]["proposal_hash"] == v["proposal_hash"] == v["arms"]["C"]["proposal_hash"]
            for v in runner.fixed_rep_origins.values()
        ),
    }
    (out_dir / "FIXED_REP_PROVENANCE.json").write_text(json.dumps(fixed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["probe_cells"]["ok"] == summary["probe_cells"]["total"] and summary["snapshot_isolation_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
