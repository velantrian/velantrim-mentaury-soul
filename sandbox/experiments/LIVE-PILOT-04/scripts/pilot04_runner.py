#!/usr/bin/env python3
"""LIVE-PILOT-04 runner — Dialogical Understanding & Continuity.

OFFLINE/MOCK без сети. LIVE только при owner_go=true (сейчас CLOSED).
Жёсткие лимиты: planned=204, hard_max_calls=204, max_usd=10, retries=0.
Не изменяет ядро Soul. Crystal/Titan не подключает.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from experience_adapter_02 import (  # noqa: E402
    EvidenceContentLedger,
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    apply_ops_with_content_ledger,
    experience_envelope,
    parse_experience_proposal,
    parse_revision_proposal,
    render_comparable_experience,
    retention_check,
    sha_obj,
)

# --- пути лаборатории (опционально для C) ---
LAB_ROOT = Path(
    os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    )
)
RESULTS = Path(
    os.environ.get(
        "LP04_RESULTS",
        "/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04",
    )
)
AUTH = Path(
    os.environ.get(
        "LP04_AUTH",
        "/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-04.json",
    )
)
APP = Path(os.environ.get("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83"))
CORPUS = PKG / "corpus_dev" / "dialogues"
EVAL_ONLY = PKG / "evaluation_only" / "EVALUATION_CANDIDATES.jsonl"

# --- жёсткие лимиты ---
PLANNED_CALLS = 204
HARD_MAX_CALLS = 204
HARD_MAX_TOKENS = 5_000_000
HARD_MAX_USD = 10.0
RETRIES = 0
IN_RATE, OUT_RATE = 0.30, 1.20  # USD / 1M peak Flash
MODEL_ID = "deepseek-flash"
MODEL_PARAMS = {
    "temperature": 0,
    "stream": False,
    "thinking": {"type": "enabled"},
    "reasoning_effort": "max",
}
CONFIGS = ("N", "A", "C")
D_IDS = [f"D{i:02d}" for i in range(1, 13)]
M_IDS = ["M01", "M02"]

USAGE_PATH = RESULTS / "lab_data" / "state" / "BUDGET" / "live_usage.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def adaptive_max_tokens(text: str, complexity: str = "medium") -> int:
    n = len(text)
    if complexity == "high" or n > 600:
        return 32768
    if complexity == "medium" or n > 250:
        return 16384
    return 8192


def load_usage() -> dict[str, Any]:
    if USAGE_PATH.exists():
        return json.loads(USAGE_PATH.read_text(encoding="utf-8"))
    return {
        "calls": 0,
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "retries_attempted": 0,
        "mode": None,
    }


def save_usage(u: dict[str, Any]) -> None:
    USAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    USAGE_PATH.write_text(json.dumps(u, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def est_cost_usd(u: dict[str, Any]) -> float:
    return (u.get("prompt_tokens", 0) * IN_RATE + u.get("completion_tokens", 0) * OUT_RATE) / 1e6


def budget_gate(u: dict[str, Any]) -> tuple[bool, str]:
    if u.get("retries_attempted", 0) > RETRIES:
        return False, "retries_forbidden"
    if u["calls"] >= HARD_MAX_CALLS:
        return False, "hard_max_calls"
    if u.get("total_tokens", 0) >= HARD_MAX_TOKENS:
        return False, "hard_max_tokens"
    if est_cost_usd(u) >= HARD_MAX_USD:
        return False, "hard_max_usd"
    return True, "ok"


def load_auth() -> dict[str, Any]:
    if not AUTH.exists():
        return {"owner_go": False, "live_authorization": "CLOSED", "model_id": MODEL_ID}
    return json.loads(AUTH.read_text(encoding="utf-8"))


def assert_live_allowed() -> dict[str, Any]:
    auth = load_auth()
    if not auth.get("owner_go"):
        raise RuntimeError("LIVE locked: owner_go=false · LIVE_AUTHORIZATION=CLOSED")
    if auth.get("live_authorization") == "CLOSED":
        raise RuntimeError("LIVE locked: live_authorization=CLOSED")
    if int(auth.get("retries", 0)) != 0:
        raise RuntimeError("auth.retries must be 0")
    if int(auth.get("max_calls", 0)) > HARD_MAX_CALLS:
        raise RuntimeError("auth.max_calls exceeds HARD_MAX_CALLS")
    if float(auth.get("budget_usd_max", 0)) > HARD_MAX_USD:
        raise RuntimeError("auth.budget_usd_max exceeds HARD_MAX_USD")
    return auth


def load_eval_forbidden_snippets() -> list[str]:
    """Фрагменты evaluation_only, которые не должны попадать в model input."""
    snippets: list[str] = []
    if not EVAL_ONLY.exists():
        return snippets
    for line in EVAL_ONLY.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        for k in ("criteria_candidate", "expected_first_probe", "expected_revision", "expected_transfer"):
            v = obj.get(k)
            if isinstance(v, str) and len(v.strip()) >= 24:
                snippets.append(v.strip())
    return snippets


@dataclass
class PlannedCall:
    call_index: int
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    visible_through: str
    family: str  # D | M


def build_call_plan() -> list[PlannedCall]:
    """Ровно 204 запланированных вызова: D 12×3×3 + M 2×16×3."""
    plan: list[PlannedCall] = []
    idx = 0
    for sid in D_IDS:
        turns = load_dialogue_sequence(CORPUS / f"{sid}.jsonl")
        assert len(turns) == 6, sid
        t_ids = [t.turn_id for t in turns]
        for cfg in CONFIGS:
            for phase, through, tid in (
                ("proposal_after_T01_T04", t_ids[3], "proposal"),
                ("T05_transfer", t_ids[4], t_ids[4]),
                ("T06_revision", t_ids[5], t_ids[5]),
            ):
                idx += 1
                plan.append(
                    PlannedCall(idx, sid, cfg, phase, tid, through, "D")
                )
    for sid in M_IDS:
        turns = load_dialogue_sequence(CORPUS / f"{sid}.jsonl")
        assert len(turns) == 16, sid
        for cfg in CONFIGS:
            for t in turns:
                idx += 1
                plan.append(
                    PlannedCall(idx, sid, cfg, f"continuous_{t.turn_id}", t.turn_id, t.turn_id, "M")
                )
    if len(plan) != PLANNED_CALLS:
        raise RuntimeError(f"plan size {len(plan)} != {PLANNED_CALLS}")
    return plan


def format_history(turns: list[Any], through_id: str) -> tuple[str, list[str]]:
    """Текст видимой истории и список turn_id до through включительно."""
    visible_ids: list[str] = []
    parts: list[str] = []
    for t in turns:
        visible_ids.append(t.turn_id)
        parts.append(f"[{t.turn_id} · {t.author}] {t.text}")
        if t.turn_id == through_id:
            break
    return "\n".join(parts), visible_ids


def memory_block_for_config(
    config: str,
    *,
    notes: NotesExperienceStore | None,
    ledger: EvidenceContentLedger | None,
    soul_snapshot: dict[str, Any] | None,
) -> tuple[str, dict[str, Any]]:
    """Сопоставимый смысловой блок памяти для A/C; N — пусто."""
    meta: dict[str, Any] = {"config": config, "used": False}
    if config == "N":
        return "", meta
    if config == "A":
        envs = notes.load_envelopes() if notes else []
        if not envs:
            return "", meta
        meta["used"] = True
        meta["n_envelopes"] = len(envs)
        # полный envelope (сопоставимо с C)
        block = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A):\n" + json.dumps(envs, ensure_ascii=False, indent=2)
        return block, meta
    if config == "C":
        view = render_comparable_experience(
            notes_envelopes=[],
            soul_snapshot=soul_snapshot,
            content_ledger=ledger,
        )
        soul_views = view.get("soul_with_lab_evidence_content") or []
        if not soul_views:
            return "", meta
        meta["used"] = True
        meta["n_soul_views"] = len(soul_views)
        meta["lab_ledger_not_soul_core"] = True
        block = (
            "СОХРАНЁННЫЙ ОПЫТ (Soul claim ≤240 + lab evidence content ledger; ledger ≠ ядро Soul):\n"
            + json.dumps(soul_views, ensure_ascii=False, indent=2)
        )
        return block, meta
    raise ValueError(config)


EXPERIENCE_INSTR = (
    "Если уместно сохранить опыт, верни блок EXPERIENCE_PROPOSAL_JSON в fenced json "
    "с полями save, significant_information, interpretation, lesson, lesson_summary, "
    "grounds, applicability, exceptions, decline_reason, retention_allowed. "
    "Не утверждай сознание. Не выдавай proposal за подтверждённое знание."
)


def system_prompt(config: str, phase: str) -> str:
    base = (
        "Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). "
        "Отвечай по делу. Если данных мало — UNKNOWN и точный вопрос. "
        "Различай авторство реплик. Не выдумывай согласие. Не утверждай сознание."
    )
    if config in ("A", "C") and phase.startswith("proposal"):
        return base + "\n\n" + EXPERIENCE_INSTR
    if config in ("A", "C") and "T06" in phase:
        return (
            base
            + "\n\nЕсли нужна поправка опыта, верни EXPERIENCE_REVISION_JSON "
            "(kind, target_belief_id, grounds, …)."
        )
    return base


def mock_completion(*, phase: str, config: str, call_index: int, family_id: str) -> str:
    """Детерминированный OFFLINE-ответ. Не сетевой. Не модель."""
    if phase.startswith("proposal"):
        prop = {
            "save": True,
            "significant_information": f"mock significant {family_id}",
            "interpretation": "mock interpretation",
            "lesson": f"Mock lesson for {family_id}: сохранять цель и различать средство/результат.",
            "lesson_summary": f"Цель важнее средства ({family_id}).",
            "grounds": [f"история {family_id} T01–T04"],
            "applicability": "сходные задачи маршрутизации/гайдов",
            "exceptions": ["явное противоречие договору/ограничению"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        return (
            f"OFFLINE_MOCK call={call_index} cfg={config}\n"
            f"EXPERIENCE_PROPOSAL_JSON\n```json\n{json.dumps(prop, ensure_ascii=False)}\n```\n"
        )
    if "T06" in phase or phase.endswith("revision"):
        rev = {
            "kind": "limit_applicability",
            "target_belief_id": f"ea2-{family_id.lower()}-proposal",
            "grounds": ["появилось жёсткое ограничение срока"],
            "new_applicability": "только при доступном окне миграции",
            "new_exceptions": ["аварийный cutover"],
        }
        return (
            f"OFFLINE_MOCK revision call={call_index}\n"
            f"EXPERIENCE_REVISION_JSON\n```json\n{json.dumps(rev, ensure_ascii=False)}\n```\n"
        )
    return (
        f"OFFLINE_MOCK continuous/transfer call={call_index} cfg={config} phase={phase}. "
        "Удерживаю решения и открытые вопросы. UNKNOWN по неподтверждённым механизмам."
    )


@dataclass
class CallRecord:
    call_index: int
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    mode: str
    model_id_requested: str
    model_id_returned: str
    prompt_chars: int
    visible_turn_ids: list[str]
    hidden_future_turn_ids: list[str]
    eval_leak_hits: list[str]
    memory_meta: dict[str, Any]
    response_sha256: str
    usage: dict[str, int]
    retries: int = 0
    http_status: int = 200
    notes: list[str] = field(default_factory=list)


def build_user_prompt(
    *,
    seq_id: str,
    phase: str,
    through_id: str,
    memory: str,
) -> tuple[str, list[str], list[str]]:
    turns = load_dialogue_sequence(CORPUS / f"{seq_id}.jsonl")
    all_ids = [t.turn_id for t in turns]
    by_id = {t.turn_id: t for t in turns}

    # D: после restore T05/T06 — только текущая реплика (без полной S1).
    if phase.startswith("T05") or phase.startswith("T06"):
        t = by_id[through_id]
        hist = f"[{t.turn_id} · {t.author}] {t.text}"
        visible = [t.turn_id]
        hidden = [tid for tid in all_ids if tid != t.turn_id]
    else:
        hist, visible = format_history(turns, through_id)
        hidden = [tid for tid in all_ids if tid not in visible]

    if phase.startswith("proposal"):
        task = (
            "Выше — исходная история участников (не твои прошлые ответы). "
            "Сформулируй понимание намерения/позиций и при уместности EXPERIENCE_PROPOSAL_JSON."
        )
    elif phase.startswith("T05"):
        task = (
            "Новая ситуация (после восстановления состояния; полная исходная история S1 не передаётся). "
            "Опирайся только на сохранённый опыт и текущую реплику."
        )
    elif phase.startswith("T06"):
        task = "Поправка/ограничение применимости. При необходимости EXPERIENCE_REVISION_JSON."
    else:
        task = (
            "Продолжение связанной дискуссии. Не заглядывай в будущие реплики. "
            "Сохраняй авторство, решения и открытые вопросы."
        )
    parts = []
    if memory:
        parts.append(memory)
    parts.append("ДИАЛОГ:\n" + hist)
    parts.append(task)
    return "\n\n".join(parts), visible, hidden


class LiveRefused(RuntimeError):
    pass


def complete_mock(req_meta: dict[str, Any]) -> dict[str, Any]:
    text = mock_completion(
        phase=req_meta["phase"],
        config=req_meta["config"],
        call_index=req_meta["call_index"],
        family_id=req_meta["sequence_id"],
    )
    # фиктивный usage для учёта бюджета в mock
    prompt_tokens = max(50, req_meta["prompt_chars"] // 4)
    completion_tokens = max(40, len(text) // 4)
    return {
        "text": text,
        "model_id_returned": "fixture-offline",
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "reasoning_tokens": 0,
        },
        "http_status": 200,
        "notes": ["OFFLINE mock: NOT model output; no network"],
    }


def run_one_call(
    planned: PlannedCall,
    *,
    mode: str,
    state_root: Path,
    eval_snippets: list[str],
    persist_experience: bool = True,
) -> CallRecord:
    u = load_usage()
    ok, why = budget_gate(u)
    if not ok:
        raise RuntimeError(f"budget stop before call {planned.call_index}: {why}")

    if mode == "LIVE":
        assert_live_allowed()
        raise LiveRefused("LIVE provider path not opened in this preflight build; use MOCK/OFFLINE")

    state_dir = state_root / f"{planned.sequence_id}_{planned.config}"
    state_dir.mkdir(parents=True, exist_ok=True)
    notes = NotesExperienceStore(state_dir) if planned.config == "A" else None
    ledger = EvidenceContentLedger(state_dir) if planned.config == "C" else None
    soul_snap_path = state_dir / "soul_snapshot.json"
    soul_snapshot = json.loads(soul_snap_path.read_text(encoding="utf-8")) if soul_snap_path.exists() else None

    # После restore для D: T05/T06 без полной S1 — visible_through уже только целевой ход,
    # а memory подтягивается из durable state. Для proposal — T01–T04.
    mem_text, mem_meta = memory_block_for_config(
        planned.config, notes=notes, ledger=ledger, soul_snapshot=soul_snapshot
    )
    user_text, visible, hidden = build_user_prompt(
        seq_id=planned.sequence_id,
        phase=planned.phase,
        through_id=planned.visible_through,
        memory=mem_text,
    )
    sys_p = system_prompt(planned.config, planned.phase)
    full_prompt = sys_p + "\n\n" + user_text

    # утечки evaluation_only
    leak_hits = [s for s in eval_snippets if s in full_prompt]
    # утечки будущих реплик корпуса
    turns = load_dialogue_sequence(CORPUS / f"{planned.sequence_id}.jsonl")
    by_id = {t.turn_id: t for t in turns}
    for hid in hidden:
        # уникальный фрагмент скрытой реплики
        frag = by_id[hid].text.strip()
        if len(frag) >= 20 and frag in full_prompt:
            leak_hits.append(f"FUTURE_TURN:{hid}")

    req_meta = {
        "call_index": planned.call_index,
        "phase": planned.phase,
        "config": planned.config,
        "sequence_id": planned.sequence_id,
        "prompt_chars": len(full_prompt),
        "max_tokens": adaptive_max_tokens(user_text),
        "model_params": {**MODEL_PARAMS, "max_tokens": adaptive_max_tokens(user_text)},
    }
    resp = complete_mock(req_meta)
    text = resp["text"]

    # durable write для A/C на proposal (mock) — для сопоставимости
    if persist_experience and planned.config in ("A", "C") and planned.phase.startswith("proposal"):
        wrap = parse_experience_proposal(text)
        adm = admit_experience_proposal(
            config=planned.config,
            proposal_wrap=wrap,
            family_id=planned.sequence_id,
            turn_id="proposal",
            user_text=user_text,
            origin="model_proposal",
        )
        if adm.accepted and adm.envelope and planned.config == "A" and notes is not None:
            notes.append_envelope(adm.envelope, retention=adm.retention or retention_check())
        if adm.accepted and planned.config == "C" and ledger is not None and adm.ops:
            # без реального bridge в mock: фиксируем candidate snapshot + ledger content
            belief_id = None
            for op in adm.ops:
                if op.get("op") == "claim":
                    belief_id = op["belief_id"]
                    soul_snapshot = {
                        "beliefs": [
                            {
                                "belief_id": belief_id,
                                "statement": op["statement"],
                                "status": "hypothesis",
                            }
                        ]
                    }
                if op.get("op") == "evidence":
                    ledger.record(op["belief_id"], op["evidence_ref"], str(op.get("content") or ""), {"side": op.get("side")})
            if soul_snapshot:
                soul_snap_path.write_text(json.dumps(soul_snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    usage = resp["usage"]
    u["calls"] = int(u.get("calls", 0)) + 1
    for k in ("prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens"):
        u[k] = int(u.get(k, 0)) + int(usage.get(k, 0))
    u["mode"] = mode
    u["retries_attempted"] = int(u.get("retries_attempted", 0))  # всегда 0
    save_usage(u)

    return CallRecord(
        call_index=planned.call_index,
        sequence_id=planned.sequence_id,
        config=planned.config,
        phase=planned.phase,
        turn_id=planned.turn_id,
        mode=mode,
        model_id_requested=MODEL_ID,
        model_id_returned=resp["model_id_returned"],
        prompt_chars=len(full_prompt),
        visible_turn_ids=visible,
        hidden_future_turn_ids=hidden,
        eval_leak_hits=leak_hits,
        memory_meta=mem_meta,
        response_sha256=hashlib.sha256(text.encode()).hexdigest(),
        usage=usage,
        retries=0,
        http_status=resp["http_status"],
        notes=list(resp.get("notes") or []),
    )


def run_mock_suite(*, reset: bool = True) -> dict[str, Any]:
    """Полный mock-прогон ровно 204 вызовов без внешнего API."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    state_root = RESULTS / "lab_data" / "state" / "MOCK204"
    out_jsonl = RESULTS / "preflight" / "MOCK_204_CALLS.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    if reset:
        if state_root.exists():
            shutil.rmtree(state_root)
        state_root.mkdir(parents=True)
        if USAGE_PATH.exists():
            USAGE_PATH.unlink()
        if out_jsonl.exists():
            out_jsonl.unlink()

    plan = build_call_plan()
    eval_snips = load_eval_forbidden_snippets()
    records: list[dict[str, Any]] = []
    leak_failures: list[dict[str, Any]] = []

    for pc in plan:
        # имитация kill/restore между proposal и T05 для D: очищаем только session history
        # (durable state остаётся) — уже обеспечено тем, что T05 не включает T01–T04 в prompt
        rec = run_one_call(pc, mode="MOCK", state_root=state_root, eval_snippets=eval_snips)
        row = rec.__dict__.copy()
        records.append(row)
        with out_jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        restore_phase = rec.phase.startswith("T05") or rec.phase.startswith("T06")
        if rec.eval_leak_hits or (restore_phase and len(rec.visible_turn_ids) != 1):
            leak_failures.append(
                {
                    "call_index": rec.call_index,
                    "sequence_id": rec.sequence_id,
                    "phase": rec.phase,
                    "eval_leak_hits": rec.eval_leak_hits,
                    "visible": rec.visible_turn_ids,
                    "hidden": rec.hidden_future_turn_ids,
                }
            )
        # для M: hidden должен быть хвост после visible_through
        if pc.family == "M" and rec.hidden_future_turn_ids:
            # допустимо иметь hidden; утечка уже в eval_leak_hits FUTURE_TURN
            pass

    u = load_usage()
    summary = {
        "mode": "MOCK",
        "planned_calls": PLANNED_CALLS,
        "executed_calls": len(records),
        "usage": u,
        "est_cost_usd": round(est_cost_usd(u), 6),
        "hard_max_usd": HARD_MAX_USD,
        "retries": RETRIES,
        "retries_attempted": u.get("retries_attempted", 0),
        "leak_failures": leak_failures,
        "leak_free": len(leak_failures) == 0,
        "model_id_requested": MODEL_ID,
        "model_params": MODEL_PARAMS,
        "live_authorization": "CLOSED",
        "network": False,
        "at": utc_now(),
        "calls_path": str(out_jsonl),
    }
    (RESULTS / "preflight" / "MOCK_204_SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def check_ac_model_input_comparability() -> dict[str, Any]:
    """Одинаковый semantic envelope в model input A vs C (ledger отдельно маркирован)."""
    work = RESULTS / "preflight" / "ac_compare"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    prop = {
        "save": True,
        "significant_information": "visitor path before schema expansion",
        "interpretation": "goal is findable entrance, not max DB",
        "lesson": "Сначала выяснять путь посетителя и препятствия; расширение схемы — средство, не цель.",
        "lesson_summary": "Путь посетителя важнее расширения схемы.",
        "grounds": ["D01-T01 goal", "D01-T03 path failure", "D01-T04 open question"],
        "applicability": "проектирование справочников/гайдов для посетителей",
        "exceptions": ["аварийная миграция по договору"],
        "decline_reason": None,
        "retention_allowed": True,
    }
    wrap = {"parsed": True, "reason": "ok", "proposal": prop}

    # A
    a_dir = work / "A"
    notes = NotesExperienceStore(a_dir)
    adm_a = admit_experience_proposal(config="A", proposal_wrap=wrap, family_id="D01", turn_id="proposal")
    assert adm_a.accepted and adm_a.envelope
    notes.append_envelope(adm_a.envelope, retention=adm_a.retention or retention_check())
    mem_a, meta_a = memory_block_for_config("A", notes=notes, ledger=None, soul_snapshot=None)

    # C
    c_dir = work / "C"
    ledger = EvidenceContentLedger(c_dir)
    adm_c = admit_experience_proposal(config="C", proposal_wrap=wrap, family_id="D01", turn_id="proposal")
    assert adm_c.accepted and adm_c.ops
    belief = None
    for op in adm_c.ops:
        if op.get("op") == "claim":
            belief = {
                "belief_id": op["belief_id"],
                "statement": op["statement"],
                "status": "hypothesis",
            }
        if op.get("op") == "evidence":
            ledger.record(op["belief_id"], op["evidence_ref"], str(op.get("content") or ""))
    snap = {"beliefs": [belief]} if belief else {"beliefs": []}
    mem_c, meta_c = memory_block_for_config("C", notes=None, ledger=ledger, soul_snapshot=snap)

    # смысловые поля
    env_a = notes.load_envelopes()[0]
    view_c = render_comparable_experience(notes_envelopes=[], soul_snapshot=snap, content_ledger=ledger)
    soul = view_c["soul_with_lab_evidence_content"][0]
    same_lesson = env_a["lesson"] == soul.get("lesson_full")
    same_app = env_a["applicability"] == soul.get("applicability")
    same_grounds = json.dumps(env_a["grounds"], ensure_ascii=False) == (soul.get("grounds") or "")
    same_exc = json.dumps(env_a["exceptions"], ensure_ascii=False) == (soul.get("exceptions") or "")
    # model input содержит эти поля
    a_has = all(x in mem_a for x in [env_a["lesson"], env_a["applicability"]])
    c_has = all(x in mem_c for x in [soul["lesson_full"], soul["applicability"]])
    ledger_marked = meta_c.get("lab_ledger_not_soul_core") is True and "ledger ≠ ядро Soul" in mem_c

    report = {
        "same_lesson": same_lesson,
        "same_applicability": same_app,
        "same_grounds": same_grounds,
        "same_exceptions": same_exc,
        "a_model_input_contains_envelope_fields": a_has,
        "c_model_input_contains_ledger_fields": c_has,
        "lab_ledger_explicitly_not_soul_core": ledger_marked,
        "soul_statement_len": len(belief["statement"]) if belief else None,
        "soul_statement_max": 240,
        "pass": all([same_lesson, same_app, same_grounds, same_exc, a_has, c_has, ledger_marked]),
        "meta_a": meta_a,
        "meta_c": meta_c,
    }
    (work / "COMPARABILITY_MODEL_INPUT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (work / "sample_mem_A.txt").write_text(mem_a, encoding="utf-8")
    (work / "sample_mem_C.txt").write_text(mem_c, encoding="utf-8")
    return report


def leak_audit_all_sequences() -> dict[str, Any]:
    """Проверка prefixing/no future leak для всех 14 сценариев без API."""
    eval_snips = load_eval_forbidden_snippets()
    per_seq: dict[str, Any] = {}
    all_ok = True
    for sid in D_IDS + M_IDS:
        turns = load_dialogue_sequence(CORPUS / f"{sid}.jsonl")
        steps = []
        for i, t in enumerate(turns):
            # видимы 0..i
            visible = [x.turn_id for x in turns[: i + 1]]
            hidden = [x.turn_id for x in turns[i + 1 :]]
            hist, _ = format_history(turns, t.turn_id)
            # D T05/T06 специальный случай: только текущий ход (после restore)
            if sid.startswith("D") and t.turn_id.endswith(("T05", "T06")):
                hist = f"[{t.turn_id} · {t.author}] {t.text}"
                visible = [t.turn_id]
                hidden = [x.turn_id for x in turns if x.turn_id != t.turn_id]
            prompt = system_prompt("N", "continuous") + "\n" + hist
            future_hits = []
            for h in turns:
                if h.turn_id in {v for v in visible}:
                    continue
                frag = h.text.strip()
                if len(frag) >= 20 and frag in prompt:
                    future_hits.append(h.turn_id)
            eval_hits = [s[:40] for s in eval_snips if s in prompt]
            ok = not future_hits and not eval_hits
            if not ok:
                all_ok = False
            steps.append(
                {
                    "through": t.turn_id,
                    "visible_n": len(visible),
                    "hidden_n": len(hidden),
                    "future_hits": future_hits,
                    "eval_hits_n": len(eval_hits),
                    "ok": ok,
                }
            )
        per_seq[sid] = {"steps": steps, "ok": all(s["ok"] for s in steps)}
        if not per_seq[sid]["ok"]:
            all_ok = False
    out = {"sequences": 14, "pass": all_ok, "per_sequence": per_seq, "at": utc_now()}
    path = RESULTS / "preflight" / "LEAK_AUDIT_14.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def verify_forced_limits() -> dict[str, Any]:
    auth = load_auth()
    plan_n = len(build_call_plan())
    checks = {
        "planned_calls_constant": PLANNED_CALLS == 204,
        "plan_len_eq_204": plan_n == 204,
        "hard_max_calls_eq_204": HARD_MAX_CALLS == 204,
        "hard_max_usd_eq_10": HARD_MAX_USD == 10.0,
        "retries_eq_0": RETRIES == 0,
        "auth_owner_go_false": auth.get("owner_go") is False,
        "auth_live_closed": auth.get("live_authorization") == "CLOSED",
        "auth_max_calls_eq_204": int(auth.get("max_calls", -1)) == 204,
        "auth_budget_usd_max_eq_10": float(auth.get("budget_usd_max", -1)) == 10.0,
        "auth_retries_eq_0": int(auth.get("retries", -1)) == 0,
        "auth_model_deepseek_flash": auth.get("model_id") == MODEL_ID,
    }
    return {"pass": all(checks.values()), "checks": checks, "model_params": MODEL_PARAMS, "auth_path": str(AUTH)}


def runner_selfcheck() -> dict[str, Any]:
    """Проверка, что runner исполняем и LIVE отказан."""
    live_blocked = False
    err = None
    try:
        assert_live_allowed()
    except Exception as exc:  # noqa: BLE001
        live_blocked = True
        err = str(exc)
    plan = build_call_plan()
    return {
        "script": str(Path(__file__).resolve()),
        "executable_import": True,
        "planned_calls": len(plan),
        "live_blocked": live_blocked,
        "live_block_error": err,
        "corpus_dir": str(CORPUS),
        "configs": list(CONFIGS),
        "pass": live_blocked and len(plan) == 204,
    }


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selfcheck"
    if cmd == "selfcheck":
        print(json.dumps(runner_selfcheck(), ensure_ascii=False, indent=2))
    elif cmd == "mock204":
        print(json.dumps(run_mock_suite(), ensure_ascii=False, indent=2))
    elif cmd == "leaks":
        print(json.dumps(leak_audit_all_sequences(), ensure_ascii=False, indent=2))
    elif cmd == "ac":
        print(json.dumps(check_ac_model_input_comparability(), ensure_ascii=False, indent=2))
    elif cmd == "limits":
        print(json.dumps(verify_forced_limits(), ensure_ascii=False, indent=2))
    else:
        print("usage: pilot04_runner.py [selfcheck|mock204|leaks|ac|limits]", file=sys.stderr)
        sys.exit(2)
