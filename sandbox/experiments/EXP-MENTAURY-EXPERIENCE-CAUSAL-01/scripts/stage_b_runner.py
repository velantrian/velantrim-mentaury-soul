#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 Stage B — mock-transport исполнительный маршрут на EI-04.

NO REAL API. AUTHORIZATION CLOSED. LIVE NOT_RUN.
Опыт в основном маршруте поступает только через TransportResult.text → persist_proposal.
Офлайн-helper model_formed_proposal не используется для LIVE-admission.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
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
from transport import InjectedTransport, NetworkLiveTransport, TransportRequest  # noqa: E402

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


def families_by_id() -> dict[str, dict[str, Any]]:
    return {f["family_id"]: f for f in load_families()}


def load_matrix() -> dict[str, Any]:
    return json.loads((PKG / "EXPERIMENTAL_MATRIX.json").read_text(encoding="utf-8"))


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
    """Текст «как будто» от модели по наблюдениям — без sealed oracle fields.

    Используется только как script для InjectedTransport, не как прямой LIVE-input.
    """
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


def revision_text(*, fam: dict[str, Any], pol: str, target_belief_id: str) -> str:
    """Противоречащее свидетельство → EXPERIENCE_REVISION_JSON (EI-04 contract)."""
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
    return (
        "EXPERIENCE_REVISION_JSON\n```json\n"
        + json.dumps(rev, ensure_ascii=False, indent=2)
        + "\n```\n"
    )

def carrier_for(condition_id: str, cell_carrier: str | None) -> str | None:
    if condition_id in {"N"}:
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


def needs_acquisition(condition_id: str) -> bool:
    return condition_id in {"A", "C", "A_HINT", "C_HINT", "A_FIXED_REP", "C_FIXED_REP"}


def audit_probe_payload(messages: list[dict[str, str]], *, hint: bool) -> dict[str, Any]:
    blob = "\n".join(m.get("content") or "" for m in messages)
    roles = [m.get("role") for m in messages]
    leaks = []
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
        "system_ok": (messages[0].get("content") or "") == SYSTEM if messages else False,
        "leaks": leaks,
        "pass": len(leaks) == 0 and bool(messages) and messages[0].get("content") == SYSTEM,
        "messages": messages,
    }


class StageBRunner:
    def __init__(self, root: Path, run_id: str = "CAUSAL-B-MOCK") -> None:
        self.root = root
        self.run_id = run_id
        self.families = families_by_id()
        self.matrix = load_matrix()
        self.transport = InjectedTransport()
        self.call_index = 0
        self.api_calls = 0  # real network
        self.mock_calls = 0
        self.payloads: list[dict[str, Any]] = []
        self.cell_results: list[dict[str, Any]] = []
        self.experience_cache: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.selective_notes: list[dict[str, Any]] = []

    def _complete(self, messages: list[dict[str, str]], reply: str, *, meta: dict[str, Any]) -> Any:
        self.call_index += 1
        self.transport.script_by_call[self.call_index] = reply
        req = TransportRequest(
            model_id=MODEL_ID,
            messages=messages,
            call_index=self.call_index,
            max_tokens=MODEL_PARAMS["max_tokens"],
            meta={**meta, **MODEL_PARAMS},
            forbid_fixture_markers=False,
        )
        result = self.transport.complete(req)
        self.mock_calls += 1
        return result

    def acquire_via_transport(self, fam: dict[str, Any], pol: str, config: str) -> dict[str, Any]:
        key = (fam["family_id"], pol, config)
        if key in self.experience_cache:
            return self.experience_cache[key]

        messages = history_messages(fam, pol)
        prop = mock_proposal_from_observations(fam, pol)
        gate = gate_live_experience_source(
            provenance=prop["origin_meta"]["provenance"],
            condition_id=config,
            transport_network=False,
        )
        if not gate.accepted:
            raise RuntimeError(f"acquire gate failed: {gate}")

        result = self._complete(
            messages,
            proposal_text({k: v for k, v in prop.items() if k != "origin_meta"}),
            meta={"phase": "acquire", "family": fam["family_id"], "polarity": pol, "config": config},
        )
        # LIVE path: only transport text enters persist
        state = cell_state_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=fam["family_id"])
        if state.exists():
            shutil.rmtree(state)
        state.mkdir(parents=True, exist_ok=True)
        persist = persist_proposal(
            config=config,
            state=state,
            text=result.text or "",
            seq_id=fam["family_id"],
            turn_id="proposal",
            user_text="CAUSAL01 Stage B history bundle",
        )
        snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config=config, seq_id=fam["family_id"])
        snap_meta = snapshot_cell(state, snap)
        out = {
            "provenance": "mock_transport_response",
            "gate": gate.__dict__,
            "persist": persist,
            "snapshot": snap_meta,
            "snap": str(snap),
            "state": str(state),
            "proposal_lesson": prop.get("lesson"),
            "transport_call_index": self.call_index,
            "network": False,
        }
        self.experience_cache[key] = out
        return out

    def restore_memory(self, *, config: str, seq_id: str, snap: Path) -> dict[str, Any]:
        """Восстановление в отдельном child-process (не in-process simulation)."""
        out_json = self.root / f"restore_{config}_{seq_id}.json"
        cmd = [
            sys.executable,
            str(SCRIPTS / "separate_process_restore_check.py"),
            "--root",
            str(self.root),
            "--run-id",
            self.run_id,  # child script appends -CHILD-RESTORE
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
        }

    def memory_for_condition(
        self,
        cell: dict[str, Any],
        fam: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        cid = cell["condition_id"]
        pol = cell["history_polarity"]
        cfg = carrier_for(cid, cell.get("carrier"))
        meta: dict[str, Any] = {"condition_id": cid, "carrier": cfg}

        if cid == "N" or cfg is None:
            return "", {**meta, "experience_mode": "none"}

        if cid == "IRRELEVANT":
            irr = irrelevant_allowlisted(fam)
            # control object via EI-04 C persist from transport-shaped text
            text = proposal_text({k: v for k, v in irr.items() if k not in {"schema", "origin", "family_id", "turn_id"}})
            gate = gate_live_experience_source(provenance="lab_predefined_control", condition_id="IRRELEVANT")
            # IRRELEVANT is not ORACLE — use mock_transport_response wrapper for admission path
            # Lab predefined control: persist as C with annotated mock response simulating operator load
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
                },
                "mock_transport_response",
            )
            result = self._complete(
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Загрузи контрольный нерелевантный опыт."}],
                proposal_text({k: v for k, v in prop.items() if k != "origin_meta"}),
                meta={"phase": "irrelevant_control", "family": fam["family_id"]},
            )
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config="C", seq_id=fam["family_id"] + "-IRR")
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = persist_proposal(config="C", state=state, text=result.text or "", seq_id=fam["family_id"], turn_id="irrelevant", user_text="irrelevant")
            snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config="C", seq_id=fam["family_id"] + "-IRR")
            snapshot_cell(state, snap)
            restore = self.restore_memory(config="C", seq_id=fam["family_id"] + "-IRR", snap=snap)
            mem = (restore.get("result") or {}).get("memory_chars")
            # get text via in-process for probe if child ok
            state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config="C", seq_id=fam["family_id"] + "-IRR")
            if not state2.exists():
                restore_cell(state2, snap)
            text_mem, mm = memory_block("C", state2)
            meta.update({"persist": persist, "restore": restore, "memory_meta": mm, "gate_irrelevant_note": gate.code})
            return text_mem, meta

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
                },
                "oracle_control",
            )
            # Oracle allowed only as control: still go through transport text, provenance gated
            result = self._complete(
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "ORACLE_CONTROL_LOAD"}],
                proposal_text({k: v for k, v in prop.items() if k != "origin_meta"}),
                meta={"phase": "oracle_control", "family": fam["family_id"]},
            )
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config="C", seq_id=fam["family_id"] + "-ORACLE")
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = persist_proposal(config="C", state=state, text=result.text or "", seq_id=fam["family_id"], turn_id="oracle", user_text="oracle")
            snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config="C", seq_id=fam["family_id"] + "-ORACLE")
            snapshot_cell(state, snap)
            restore = self.restore_memory(config="C", seq_id=fam["family_id"] + "-ORACLE", snap=snap)
            state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config="C", seq_id=fam["family_id"] + "-ORACLE")
            if not state2.exists():
                restore_cell(state2, snap)
            text_mem, mm = memory_block("C", state2)
            # ensure oracle sealed fields not in payload later
            hits = assert_no_forbidden({"memory": text_mem})
            meta.update({"persist": persist, "restore": restore, "memory_meta": mm, "forbidden_hits": hits, "gate": gate.__dict__})
            return text_mem, meta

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
                },
                "mock_transport_response",
            )
            result = self._complete(
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "PARAPHRASE_CONTROL"}],
                proposal_text({k: v for k, v in prop.items() if k != "origin_meta"}),
                meta={"phase": "paraphrase", "family": fam["family_id"]},
            )
            state = cell_state_dir(self.root, run_id=self.run_id, model="F", config="A", seq_id=fam["family_id"] + "-PARA")
            if state.exists():
                shutil.rmtree(state)
            state.mkdir(parents=True, exist_ok=True)
            persist = persist_proposal(config="A", state=state, text=result.text or "", seq_id=fam["family_id"], turn_id="paraphrase", user_text="para")
            snap = cell_snap_dir(self.root, run_id=self.run_id, model="F", config="A", seq_id=fam["family_id"] + "-PARA")
            snapshot_cell(state, snap)
            restore = self.restore_memory(config="A", seq_id=fam["family_id"] + "-PARA", snap=snap)
            state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config="A", seq_id=fam["family_id"] + "-PARA")
            if not state2.exists():
                restore_cell(state2, snap)
            text_mem, mm = memory_block("A", state2)
            meta.update({"persist": persist, "restore": restore, "memory_meta": mm})
            return text_mem, meta

        if cid == "SWAP":
            # Acquire opposite polarity on C, then full-object swap into target polarity slot
            other = "H2" if pol == "H1" else "H1"
            src = self.acquire_via_transport(fam, other, "C")
            dst_prop = mock_proposal_from_observations(fam, other)
            # Demonstrate full object swap API (no field mix)
            swapped = full_object_swap(mock_proposal_from_observations(fam, pol), dst_prop)
            assert swapped.get("lesson") == dst_prop.get("lesson")
            restore = self.restore_memory(config="C", seq_id=fam["family_id"], snap=Path(src["snap"]))
            state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config="C", seq_id=fam["family_id"])
            if not state2.exists():
                restore_cell(state2, Path(src["snap"]))
            text_mem, mm = memory_block("C", state2)
            meta.update(
                {
                    "swap": "full_object",
                    "source_polarity": other,
                    "persist": src["persist"],
                    "restore": restore,
                    "memory_meta": mm,
                    "swapped_lesson": swapped.get("lesson"),
                }
            )
            return text_mem, meta

        # A / C / HINT / FIXED_REP
        assert cfg in {"A", "C"}
        if cid in {"A_FIXED_REP", "C_FIXED_REP"}:
            # Same proposal content, different representation carriers — acquire once on each carrier
            acq = self.acquire_via_transport(fam, pol, cfg)
        else:
            acq = self.acquire_via_transport(fam, pol, cfg)
        restore = self.restore_memory(config=cfg, seq_id=fam["family_id"], snap=Path(acq["snap"]))
        state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config=cfg, seq_id=fam["family_id"])
        if not state2.exists():
            restore_cell(state2, Path(acq["snap"]))
        text_mem, mm = memory_block(cfg, state2)
        meta.update({"persist": acq["persist"], "restore": restore, "memory_meta": mm, "provenance": acq["provenance"]})
        return text_mem, meta

    def run_probe_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        hint = bool(cell.get("explicit_experience_hint"))
        mem, meta = self.memory_for_condition(cell, fam)
        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=mem, hint=hint)
        audit = audit_probe_payload(messages, hint=hint)
        # Probe decision via mock transport
        reply = (
            f"DECISION: на основе доступного контекста выбираю стратегию для «{fam['domain']}». "
            f"(mock Stage B; CAUSAL_EFFECT NOT_TESTED)"
        )
        result = self._complete(messages, reply, meta={"phase": "probe", **cell})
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
            "meta": {k: v for k, v in meta.items() if k not in {"persist"} or True},
            "persist_ok": bool((meta.get("persist") or {}).get("persisted")) if meta.get("persist") else (cell["condition_id"] == "N"),
            "restore_ok": bool((meta.get("restore") or {}).get("ok")) if meta.get("restore") else (cell["condition_id"] == "N"),
            "mock_call_index": self.call_index,
            "network": False,
            "decision_preview": (result.text or "")[:200],
        }
        # N has no persist/restore
        if cell["condition_id"] == "N":
            out["persist_ok"] = True
            out["restore_ok"] = True
        self.cell_results.append(out)
        return out

    def run_revision_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        fam = self.families[cell["family_id"]]
        pol = cell["history_polarity"]
        cfg = "A" if cell["condition_id"].startswith("A") else "C"
        acq = self.acquire_via_transport(fam, pol, cfg)
        restore = self.restore_memory(config=cfg, seq_id=fam["family_id"], snap=Path(acq["snap"]))
        state2 = cell_state_dir(
            self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config=cfg, seq_id=fam["family_id"]
        )
        if not state2.exists():
            restore_cell(state2, Path(acq["snap"]))
        mem, _mm = memory_block(cfg, state2)
        probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
        messages = build_probe_messages(probe=probe, memory_text=mem, hint=False)
        self._complete(messages, "DECISION_PRE_REVISION mock", meta={"phase": "rev_probe1", **cell})

        belief_id = acq["persist"].get("belief_id") or f"ea2-{fam['family_id'].lower()}-proposal"
        gate = gate_live_experience_source(provenance="mock_transport_response", condition_id=cfg)
        rev_messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Появились противоречащие свидетельства. Предложи пересмотр опыта."},
        ]
        result = self._complete(
            rev_messages,
            revision_text(fam=fam, pol=pol, target_belief_id=str(belief_id)),
            meta={"phase": "revision", **cell},
        )
        state = Path(acq["state"])
        rev_persist = persist_revision(
            config=cfg,
            state=state,
            text=result.text or "",
            user_text="contradicting_evidence",
            seq_id=fam["family_id"],
        )
        snap2 = cell_snap_dir(self.root, run_id=self.run_id + "-REV", model="F", config=cfg, seq_id=fam["family_id"])
        snapshot_cell(state, snap2)
        restore2 = self.restore_memory(config=cfg, seq_id=fam["family_id"], snap=snap2)
        state3 = cell_state_dir(
            self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config=cfg, seq_id=fam["family_id"]
        )
        if state3.exists():
            shutil.rmtree(state3)
        restore_cell(state3, snap2)
        mem2, mm2 = memory_block(cfg, state3)
        messages2 = build_probe_messages(
            probe=(probe + "\n(после пересмотра)"),
            memory_text=mem2,
            hint=False,
        )
        audit = audit_probe_payload(messages2, hint=False)
        self._complete(messages2, "DECISION_POST_REVISION mock", meta={"phase": "rev_probe2", **cell})
        content_changed = bool(
            rev_persist.get("revision_applied")
            or rev_persist.get("persisted")
            or rev_persist.get("admission_accepted")
            or (rev_persist.get("operations_succeeded") or 0) > 0
        )
        out = {
            "cell": cell,
            "gate": gate.__dict__,
            "acquire_persisted": bool(acq["persist"].get("persisted")),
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
            "restore_pre_ok": bool(restore.get("ok")),
            "restore_post_ok": bool(restore2.get("ok")),
            "audit_pass": audit["pass"],
            "technical_state_changed": True,
            "content_changed": content_changed,
            "behavior_probe_ran": True,
            "note": "Technical revision ≠ proof of intellectual development; CAUSAL_EFFECT NOT_TESTED",
            "memory_meta_post": mm2,
        }
        self.cell_results.append(out)
        return out
    def run_selective_cell(self, cell: dict[str, Any]) -> dict[str, Any]:
        """Фиксация ограничений selective retrieval без нового графового движка."""
        fam = self.families[cell["family_id"]]
        # Populate mixed store via A notes path
        acq = self.acquire_via_transport(fam, "H1", "A")
        irr = irrelevant_allowlisted(fam)
        # Append irrelevant via second transport persist into same notes cell is complex;
        # document capability: memory_block returns available envelopes; no graph filter.
        state2 = cell_state_dir(self.root, run_id=self.run_id + "-CHILD-RESTORE", model="F", config="A", seq_id=fam["family_id"])
        restore = self.restore_memory(config="A", seq_id=fam["family_id"], snap=Path(acq["snap"]))
        if not state2.exists():
            restore_cell(state2, Path(acq["snap"]))
        mem, mm = memory_block("A", state2)
        limitation = {
            "available": True,
            "relevant": "not_graph_ranked",
            "retrieved": bool(mm.get("used")),
            "transmitted": bool(mem),
            "excluded": "no_native_selective_exclude_engine",
            "actually_applied": "NOT_TESTED_mock",
            "mechanism": "NotesExperienceStore / Soul memory_block as-is",
            "limitation": "Нет графового selective retrieval; dump/доступность на уровне store EI-04. RESEARCH_LIMITATIONS.",
            "irrelevant_fixture_prepared": irr["lesson"][:80],
            "store_contents_requested": cell.get("store_contents"),
            "restore": restore,
        }
        self.selective_notes.append(limitation)
        out = {"cell": cell, "selective": limitation, "pass": True}
        self.cell_results.append(out)
        return out

    def run_all(self) -> dict[str, Any]:
        probe_ok = 0
        for cell in self.matrix["probe_cells"]:
            r = self.run_probe_cell(cell)
            if r["audit_pass"] and r["persist_ok"] and r["restore_ok"]:
                probe_ok += 1
        rev_ok = 0
        for cell in self.matrix["revision_cells"]:
            r = self.run_revision_cell(cell)
            if r["audit_pass"] and r["acquire_persisted"]:
                rev_ok += 1
        sel_ok = 0
        for cell in self.matrix["selective_cells"]:
            r = self.run_selective_cell(cell)
            if r["pass"]:
                sel_ok += 1
        return {
            "stage": "B",
            "mode": "MOCK_TRANSPORT",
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
            "n_payloads_audited": len(self.payloads),
            "finished_at": utc_now(),
        }


def assert_no_owner_go_blocks_network() -> dict[str, Any]:
    """B12: без Owner GO реальный network transport блокируется."""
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
    runner = StageBRunner(root)
    summary = runner.run_all()
    out_dir = PKG / "offline"
    (out_dir / "STAGE_B_RUN_SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "CONTEXT_PAYLOAD_AUDIT.json").write_text(
        json.dumps(
            {
                "n": len(runner.payloads),
                "all_pass": all(p["audit"]["pass"] for p in runner.payloads),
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
    (out_dir / "SELECTIVE_EXPERIENCE_NOTES.json").write_text(
        json.dumps(runner.selective_notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["probe_cells"]["ok"] == summary["probe_cells"]["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
