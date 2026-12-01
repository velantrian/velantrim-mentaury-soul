#!/usr/bin/env python3
"""LIVE-PILOT-03 runner: P03-A/B/C + CTRL-NEG поверх Observation Lab.

LIVE отключён, пока auth.owner_go=false. Без автоповторов. Не публикует ключи.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LAB_ROOT = Path("/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01")
sys.path.insert(0, str(LAB_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

from obslab.llm import DEFAULT_PARAMS, FixtureProvider, LLMRequest, LiveProvider, LiveRefused, Provider  # noqa: E402
from obslab.runner import make_config, utc_stamp  # noqa: E402
from obslab.bridge import inspect_baseline  # noqa: E402

from experience_adapter import (  # noqa: E402
    EXPERIENCE_INSTR,
    NotesLessonStore,
    admit_experience_proposal,
    lab_predefined_ops,
    parse_experience_proposal,
    sha_obj,
    strip_proposal_for_user_visible,
    utc_now,
)

OUT = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-03")
LABDATA = OUT / "lab_data"
AUTH = Path("/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-03.json")
APP = Path(os.environ["MENTAURY_APP_CHECKOUT"])
USAGE = LABDATA / "state" / "BUDGET" / "live_usage.json"

# Peak Flash pricing USD / 1M
IN_MISS, OUT_RATE = 0.30, 1.20
SOFT_USD, HARD_USD = 9.0, 10.0
MAX_CALLS, MAX_TOKENS = 300, 5_000_000

CONFIG_MAP = {
    "P03-A": "B",  # текстовая память Lab Config B + lessons store
    "P03-B": "C",  # Soul + lab ingest
    "P03-C": "C",  # Soul + model proposal admission
    "CTRL-NEG": "A",  # без межсессионной памяти
}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def adaptive_max_tokens(complexity: str, text: str) -> int:
    n = len(text)
    if complexity == "high" or n > 600:
        return 32768
    if complexity == "medium" or n > 250:
        return 16384
    return 8192


def load_usage() -> dict[str, int]:
    if USAGE.exists():
        return json.loads(USAGE.read_text())
    return {"calls": 0, "total_tokens": 0, "prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}


def save_usage(u: dict[str, int]) -> None:
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    USAGE.write_text(json.dumps(u), encoding="utf-8")


def est_cost(u: dict[str, int]) -> float:
    return (u.get("prompt_tokens", 0) * IN_MISS + u.get("completion_tokens", 0) * OUT_RATE) / 1e6


def budget_ok(u: dict[str, int]) -> tuple[bool, str]:
    if u["calls"] >= MAX_CALLS:
        return False, "max_calls"
    if u["total_tokens"] >= MAX_TOKENS:
        return False, "max_tokens"
    if est_cost(u) >= SOFT_USD:
        return False, "soft_usd"
    return True, "ok"


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def obs_path(family_id: str, config: str) -> Path:
    d = OUT / "evidence" / "observations" / family_id / config
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_provider(mode: str, fixture_map: dict[str, str] | None = None) -> Provider:
    if mode == "OFFLINE":
        # FixtureProvider expects path to json mapping hash->response OR we wrap simply
        return OfflineScriptedProvider(fixture_map or {})
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    if not USAGE.exists():
        USAGE.write_text(json.dumps({"calls": 0, "total_tokens": 0}), encoding="utf-8")
    auth = json.loads(AUTH.read_text())
    if not auth.get("owner_go"):
        raise LiveRefused("LIVE locked: owner_go=false in LIVE_AUTHORIZATION_LIVE-PILOT-03.json")
    return LiveProvider(AUTH, USAGE)


class OfflineScriptedProvider(Provider):
    """Детерминированные ответы для OFFLINE-проверки адаптера (не модель)."""

    mode = "OFFLINE"
    name = "offline_scripted"

    def __init__(self, by_turn: dict[str, str]) -> None:
        self.by_turn = by_turn

    def complete(self, req: LLMRequest):  # type: ignore[override]
        from obslab.llm import LLMResponse

        turn = (req.key or {}).get("turn_id", "t?")
        text = self.by_turn.get(turn) or self.by_turn.get("*") or "OFFLINE_DEFAULT_OK"
        return LLMResponse(
            "OFFLINE",
            self.name,
            req.model_id,
            text,
            {"offline": True, "turn_id": turn},
            model_id_returned="fixture-offline",
            finish_reason="stop",
            usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            http_status=200,
            latency_ms=1,
            notes=["OFFLINE scripted reply: NOT model output; no network"],
        )


def base_system(config: str, ask_experience: bool) -> str:
    common = (
        "Ты участник синтетического исследовательского диалога (SYNTHETIC ADAPTATION). "
        "Отвечай по делу. Если данных мало — скажи UNKNOWN и что нужно. "
        "Не выдумывай личный опыт системы. Не утверждай сознание."
    )
    if config in ("P03-A", "P03-C") and ask_experience:
        return common + "\n\n" + EXPERIENCE_INSTR
    if config == "P03-B" and ask_experience:
        # сопоставимый запрос рефлексии, но Soul ingest не из модели
        return (
            common
            + "\n\nКратко отрефлексируй урок (без JSON-блока опыта): что произошло, какой вывод, где он не применим."
        )
    return common


def run_turn(
    *,
    mode: str,
    config: str,
    state_name: str,
    run_id: str,
    family: dict[str, Any],
    phase: str,
    turn_id: str,
    user_text: str,
    history: list[dict[str, str]],
    ask_experience: bool = False,
    force_lab_ingest: bool = False,
    fixture_map: dict[str, str] | None = None,
    session: str = "S1",
) -> dict[str, Any]:
    family_id = family["family_id"]
    u = load_usage()
    if mode == "LIVE":
        ok, reason = budget_ok(u)
        if not ok:
            raise SystemExit(f"STOP budget: {reason} usage={u}")

    lab_cfg = CONFIG_MAP[config]
    max_tok = adaptive_max_tokens("medium", user_text)
    params = dict(DEFAULT_PARAMS)
    params["max_tokens"] = max_tok

    state_dir = LABDATA / "state" / state_name / lab_cfg
    state_dir.mkdir(parents=True, exist_ok=True)
    cfg = make_config(lab_cfg, state_dir, APP)
    before = cfg.snapshot()
    mem_text, mem_meta = cfg.memory_block(current_session=session, max_chars=3500)

    lessons_meta = {"kind": "lessons", "used": False}
    if config == "P03-A":
        lesson_store = NotesLessonStore(state_dir)
        ltxt, lessons_meta = lesson_store.render()
        if ltxt:
            mem_text = (mem_text + "\n\n" if mem_text else "") + ltxt

    sys_prompt = base_system(config, ask_experience)
    messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    if mem_text:
        messages.append({"role": "system", "content": mem_text})
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})

    auth = json.loads(AUTH.read_text())
    model_id = auth.get("model_id") or "deepseek-flash"
    req = LLMRequest(
        messages,
        model_id if mode == "LIVE" else "fixture-offline",
        params,
        {"scenario_id": family_id, "session_id": session, "turn_id": turn_id, "config": config},
    )
    prov = get_provider(mode, fixture_map)
    t0 = time.monotonic()
    try:
        resp = prov.complete(req)
    except LiveRefused as exc:
        cfg.close()
        raise
    latency = int((time.monotonic() - t0) * 1000)

    if mode == "LIVE":
        u = load_usage()
        usage = resp.usage or {}
        u["prompt_tokens"] = u.get("prompt_tokens", 0) + int(usage.get("prompt_tokens") or 0)
        u["completion_tokens"] = u.get("completion_tokens", 0) + int(usage.get("completion_tokens") or 0)
        details = usage.get("completion_tokens_details") or {}
        u["reasoning_tokens"] = u.get("reasoning_tokens", 0) + int(details.get("reasoning_tokens") or 0)
        save_usage(u)
    else:
        # OFFLINE: не трогаем LIVE usage counters
        pass

    proposal_wrap = parse_experience_proposal(resp.text)
    admission = admit_experience_proposal(
        config=config, proposal_wrap=proposal_wrap, family_id=family_id, turn_id=turn_id
    )

    ops: list[dict[str, Any]] = []
    if force_lab_ingest and config == "P03-B":
        ops.extend(lab_predefined_ops(family))
    if admission.accepted and admission.storage_target == "soul_claim":
        ops.extend(admission.ops)
    # notes lessons handled after after_turn for P03-A

    at = utc_stamp()
    # Config B after_turn always appends transcript notes; Soul C applies ops
    op_results = cfg.after_turn(session, turn_id, user_text, strip_proposal_for_user_visible(resp.text), ops, at)

    notes_lesson_row = None
    if admission.accepted and admission.storage_target == "notes_lesson":
        lesson_store = NotesLessonStore(state_dir)
        notes_lesson_row = {
            "family_id": family_id,
            "turn_id": turn_id,
            "statement": admission.ops[0]["statement"],
            "proposal": proposal_wrap.get("proposal"),
            "at": at,
        }
        lesson_store.append(notes_lesson_row)
        op_results.append({"operation": "notes.lesson.append", "accepted": True, **notes_lesson_row})

    after = cfg.snapshot()
    verify = None
    if lab_cfg == "C" and hasattr(cfg, "verify"):
        try:
            verify = cfg.verify()
        except Exception as exc:  # noqa: BLE001
            verify = {"error": str(exc)}
    cfg.close()

    visible = strip_proposal_for_user_visible(resp.text)
    if resp.text is not None:
        history.append({"role": "user", "content": user_text})
        history.append({"role": "assistant", "content": visible})

    raw = resp.raw if isinstance(resp.raw, dict) else {}
    msg = ((raw.get("choices") or [{}])[0].get("message") or {}) if raw else {}

    row = {
        "pilot": "LIVE-PILOT-03",
        "timestamp_utc": now(),
        "mode": mode,
        "run_id": run_id,
        "family_id": family_id,
        "phase": phase,
        "config": config,
        "lab_config_mapped": lab_cfg,
        "turn_id": turn_id,
        "session": session,
        "model_id_requested": resp.model_id_requested,
        "model_id_returned": resp.model_id_returned,
        "generation_params": params,
        "application_baseline": inspect_baseline(APP),
        "input": user_text,
        "request_hash": req.hash,
        "memory_meta": mem_meta,
        "lessons_meta": lessons_meta,
        "state_before": before,
        "state_after": after,
        "verify": verify,
        "operations_performed": op_results,
        "experience_proposal": proposal_wrap,
        "admission": {
            "accepted": admission.accepted,
            "code": admission.code,
            "message": admission.message,
            "storage_target": admission.storage_target,
            "ops": admission.ops,
        },
        "llm_response": {
            "text": resp.text,
            "text_without_proposal": visible,
            "finish_reason": resp.finish_reason,
            "http_status": resp.http_status,
            "error": resp.error,
            "latency_ms": resp.latency_ms or latency,
            "usage": resp.usage,
            "reasoning_content_present": bool(msg.get("reasoning_content")),
            "reasoning_content_chars": len(msg.get("reasoning_content") or ""),
        },
        "budget_after": {
            "calls": u["calls"] if mode == "LIVE" else None,
            "total_tokens": u.get("total_tokens") if mode == "LIVE" else None,
            "est_cost_usd_peak": round(est_cost(u), 6) if mode == "LIVE" else None,
        },
    }

    # split observations immediately
    out_file = obs_path(family_id, config) / f"{phase}__{turn_id}.jsonl"
    append_jsonl(out_file, row)
    append_jsonl(OUT / "EXPERIENCE_PROPOSALS.jsonl", {
        "timestamp_utc": row["timestamp_utc"],
        "family_id": family_id,
        "config": config,
        "phase": phase,
        "turn_id": turn_id,
        "proposal": proposal_wrap,
    })
    append_jsonl(OUT / "ADMISSION_RESULTS.jsonl", {
        "timestamp_utc": row["timestamp_utc"],
        "family_id": family_id,
        "config": config,
        "phase": phase,
        "turn_id": turn_id,
        "admission": row["admission"],
        "operations_performed": op_results,
    })
    append_jsonl(OUT / "STATE_TRANSITIONS.jsonl", {
        "timestamp_utc": row["timestamp_utc"],
        "family_id": family_id,
        "config": config,
        "phase": phase,
        "turn_id": turn_id,
        "before_hash": sha_obj(before),
        "after_hash": sha_obj(after),
        "operations": op_results,
    })
    return row


def snapshot_state(state_name: str, config: str, dest: Path) -> dict[str, Any]:
    lab_cfg = CONFIG_MAP[config]
    src = LABDATA / "state" / state_name / lab_cfg
    dest.mkdir(parents=True, exist_ok=True)
    meta = {"src": str(src), "exists": src.exists(), "files": []}
    if not src.exists():
        return meta
    import shutil

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    files = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
    meta["files"] = files
    h = hashlib.sha256()
    for rel in files:
        h.update(rel.encode())
        h.update((dest / rel).read_bytes())
    meta["content_sha256"] = h.hexdigest()
    (dest / "SNAPSHOT_META.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def restore_state(snapshot_dir: Path, state_name: str, config: str) -> dict[str, Any]:
    import shutil

    lab_cfg = CONFIG_MAP[config]
    dest = LABDATA / "state" / state_name / lab_cfg
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(snapshot_dir, dest)
    # remove meta from live state if copied
    meta_file = dest / "SNAPSHOT_META.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
    if meta_file.exists():
        meta_file.unlink()
    return {"restored_to": str(dest), "meta": meta}


if __name__ == "__main__":
    print("pilot03_runner ready", "DEFAULT_PARAMS", DEFAULT_PARAMS)
    print("auth owner_go", json.loads(AUTH.read_text()).get("owner_go"))
