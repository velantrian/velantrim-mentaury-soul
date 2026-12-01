#!/usr/bin/env python3
"""LIVE-PILOT-04 runner — интеграция Soul bridge + LIVE transport (fail-closed).

OFFLINE / SIMULATED_LIVE (injected fake transport) / LIVE (закрыт без Owner GO).
Не изменяет ядро Soul. Crystal/Titan не подключает. Автоповторы запрещены.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

LAB_ROOT = Path(
    os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    )
)
sys.path.insert(0, str(LAB_ROOT))

RESULTS = Path(
    os.environ.get(
        "LP04_RESULTS",
        "/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04",
    )
)
AUTH_PROD = Path(
    os.environ.get(
        "LP04_AUTH",
        "/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-04.json",
    )
)
APP = Path(os.environ.get("MENTAURY_APP_CHECKOUT", "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83"))
CORPUS = PKG / "corpus_dev" / "dialogues"
EVAL_ONLY = PKG / "evaluation_only" / "EVALUATION_CANDIDATES.jsonl"
BASE_COMMIT_PIN = "4059575a99c95964694e5730853cc48b04bda0dc"

from dialogue_sequence import load_dialogue_sequence  # noqa: E402
from experience_adapter_02 import (  # noqa: E402
    EvidenceContentLedger,
    NotesExperienceStore,
    admit_experience_proposal,
    admit_revision,
    apply_ops_with_content_ledger,
    parse_experience_proposal,
    parse_revision_proposal,
    render_comparable_experience,
    retention_check,
    sha_obj,
)
from obslab.llm import (  # noqa: E402
    DEFAULT_PARAMS,
    LLMRequest,
    LLMResponse,
    LiveProvider,
    LiveRefused,
    Provider,
    load_live_authorization,
)
from obslab.runner import make_config, utc_stamp  # noqa: E402
from obslab.bridge import inspect_baseline  # noqa: E402

PLANNED_CALLS = 204
HARD_MAX_CALLS = 204
HARD_MAX_TOKENS = 5_000_000
HARD_MAX_USD = 10.0
RETRIES = 0
IN_RATE, OUT_RATE = 0.30, 1.20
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

# lab mapping: N→A (stateless), A→notes envelope (ConfigA + NotesExperienceStore), C→Soul ConfigC
LAB_MAP = {"N": "A", "A": "A", "C": "C"}

TransportFn = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def adaptive_max_tokens(text: str) -> int:
    n = len(text)
    if n > 600:
        return 32768
    if n > 250:
        return 16384
    return 8192


def usage_path(kind: str) -> Path:
    """kind: mock | live | simulated_live"""
    return RESULTS / "lab_data" / "state" / "BUDGET" / f"{kind}_usage.json"


def load_usage(kind: str) -> dict[str, Any]:
    p = usage_path(kind)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "calls": 0,
        "reserved_calls": 0,
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "reasoning_tokens": 0,
        "retries_attempted": 0,
        "kind": kind,
    }


def save_usage(kind: str, u: dict[str, Any]) -> None:
    p = usage_path(kind)
    p.parent.mkdir(parents=True, exist_ok=True)
    u["kind"] = kind
    p.write_text(json.dumps(u, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def est_cost_usd(u: dict[str, Any]) -> float:
    return (u.get("prompt_tokens", 0) * IN_RATE + u.get("completion_tokens", 0) * OUT_RATE) / 1e6


def reserve_budget(kind: str) -> dict[str, Any]:
    """Резерв слота ДО transport. Автоповторы запрещены."""
    u = load_usage(kind)
    if int(u.get("retries_attempted", 0)) > RETRIES:
        raise RuntimeError("retries_forbidden")
    if int(u.get("calls", 0)) >= HARD_MAX_CALLS:
        raise RuntimeError("hard_max_calls")
    if int(u.get("reserved_calls", 0)) >= HARD_MAX_CALLS:
        raise RuntimeError("hard_max_reserved")
    if int(u.get("total_tokens", 0)) >= HARD_MAX_TOKENS:
        raise RuntimeError("hard_max_tokens")
    if est_cost_usd(u) >= HARD_MAX_USD:
        raise RuntimeError("hard_max_usd")
    u["reserved_calls"] = int(u.get("reserved_calls", 0)) + 1
    save_usage(kind, u)
    return u


def commit_budget(kind: str, usage: dict[str, Any] | None) -> dict[str, Any]:
    u = load_usage(kind)
    u["calls"] = int(u.get("calls", 0)) + 1
    if usage:
        for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
            u[k] = int(u.get(k, 0)) + int(usage.get(k) or 0)
        details = usage.get("completion_tokens_details") or {}
        u["reasoning_tokens"] = int(u.get("reasoning_tokens", 0)) + int(details.get("reasoning_tokens") or 0)
    save_usage(kind, u)
    return u


def load_prod_auth() -> dict[str, Any]:
    if not AUTH_PROD.exists():
        return {"owner_go": False, "live_authorization": "CLOSED", "model_id": MODEL_ID, "retries": 0}
    return json.loads(AUTH_PROD.read_text(encoding="utf-8"))


def fail_closed_authorize(
    auth: dict[str, Any],
    *,
    expected_commit: str,
    run_id: str,
    require_open: bool,
) -> None:
    """Fail-closed: exact model/limits/commit/run_id. Не открывает прод-авторизацию."""
    if require_open:
        if auth.get("owner_go") is not True:
            raise LiveRefused("LIVE refused: owner_go is not true")
        if auth.get("live_authorization") == "CLOSED":
            raise LiveRefused("LIVE refused: live_authorization=CLOSED")
    else:
        # для прод-пути при CLOSED — всегда отказ
        if auth.get("owner_go") is not True or auth.get("live_authorization") == "CLOSED":
            raise LiveRefused("LIVE refused: production authorization CLOSED")

    if auth.get("model_id") != MODEL_ID:
        raise LiveRefused(f"LIVE refused: model_id must be exactly {MODEL_ID}")
    if int(auth.get("retries", -1)) != 0:
        raise LiveRefused("LIVE refused: retries must be 0")
    if int(auth.get("max_calls", -1)) != HARD_MAX_CALLS:
        raise LiveRefused(f"LIVE refused: max_calls must be {HARD_MAX_CALLS}")
    if float(auth.get("budget_usd_max", -1)) > HARD_MAX_USD:
        raise LiveRefused("LIVE refused: budget_usd_max exceeds hard max")
    exp = auth.get("expected_commit")
    if exp and exp != expected_commit:
        raise LiveRefused("LIVE refused: expected_commit mismatch")
    rid = auth.get("run_id")
    if rid and rid != run_id:
        raise LiveRefused("LIVE refused: run_id mismatch")
    if auth.get("crystal", "DISABLED") != "DISABLED" or auth.get("titan", "DISABLED") != "DISABLED":
        raise LiveRefused("LIVE refused: Crystal/Titan must remain DISABLED")


class InjectedTransportProvider(Provider):
    """Обёртка: тот же контракт, что LiveProvider.complete, но через injected transport.

    Используется для SIMULATED_LIVE: ephemeral auth + fake transport.
    Прод-файл авторизации не открывается.
    """

    mode = "SIMULATED_LIVE"
    name = "deepseek_simulated"

    def __init__(
        self,
        authorization_file: Path,
        usage_file: Path,
        *,
        transport: TransportFn,
        env: dict[str, str],
        expected_commit: str,
        run_id: str,
    ) -> None:
        auth = json.loads(authorization_file.read_text(encoding="utf-8"))
        fail_closed_authorize(auth, expected_commit=expected_commit, run_id=run_id, require_open=True)
        # LiveProvider сам валидирует owner_go и резервирует usage до transport
        self._inner = LiveProvider(
            authorization_file,
            usage_file,
            transport=transport,
            env=env,
        )
        self.model_id = self._inner.model_id

    def complete(self, request: LLMRequest) -> LLMResponse:
        return self._inner.complete(request)


def ensure_prod_auth_closed() -> dict[str, Any]:
    auth = load_prod_auth()
    auth.setdefault("owner_go", False)
    auth["live_authorization"] = "CLOSED"
    auth["model_id"] = MODEL_ID
    auth["max_calls"] = HARD_MAX_CALLS
    auth["planned_calls"] = PLANNED_CALLS
    auth["max_total_tokens"] = HARD_MAX_TOKENS
    auth["max_completion_tokens_per_call"] = 131072
    auth["max_prompt_chars_per_call"] = 100000
    auth["budget_usd_max"] = HARD_MAX_USD
    auth["retries"] = 0
    auth["crystal"] = "DISABLED"
    auth["titan"] = "DISABLED"
    auth["expected_commit"] = BASE_COMMIT_PIN
    auth["thinking"] = {"type": "enabled"}
    auth["reasoning_effort"] = "max"
    auth["temperature"] = 0
    auth["stream"] = False
    AUTH_PROD.parent.mkdir(parents=True, exist_ok=True)
    AUTH_PROD.write_text(json.dumps(auth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return auth


def write_ephemeral_sim_auth(*, run_id: str, expected_commit: str) -> Path:
    """Тестовая ephemeral-авторизация ТОЛЬКО для injected fake transport. Не прод-файл."""
    path = RESULTS / "preflight" / f"SIM_AUTH_{run_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    exp = (datetime.now(timezone.utc).replace(year=2099)).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = {
        "owner_go": True,
        "scope": "OBSERVATION_LAB_01_SYNTHETIC_ONLY",
        "synthetic_data_only": True,
        "simulation_only": True,
        "not_production_authorization": True,
        "granted_by": "LP04 integration repair harness (fake transport)",
        "model_id": MODEL_ID,
        "max_calls": HARD_MAX_CALLS,
        "max_total_tokens": HARD_MAX_TOKENS,
        "max_completion_tokens_per_call": 131072,
        "max_prompt_chars_per_call": 100000,
        "budget_usd_max": HARD_MAX_USD,
        "retries": 0,
        "expires_at": exp,
        "expected_commit": expected_commit,
        "run_id": run_id,
        "crystal": "DISABLED",
        "titan": "DISABLED",
        "live_authorization": "SIMULATED_OPEN",
        "notes": "Ephemeral SIM auth. Production LIVE_AUTHORIZATION remains CLOSED.",
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


@dataclass
class PlannedCall:
    call_index: int
    sequence_id: str
    config: str
    phase: str
    turn_id: str
    visible_through: str
    family: str
    session: str
    needs_restore_before: bool = False


def build_call_plan() -> list[PlannedCall]:
    plan: list[PlannedCall] = []
    idx = 0
    for sid in D_IDS:
        turns = load_dialogue_sequence(CORPUS / f"{sid}.jsonl")
        assert len(turns) == 6, sid
        t_ids = [t.turn_id for t in turns]
        for cfg in CONFIGS:
            for phase, through, tid, session, restore in (
                ("proposal_after_T01_T04", t_ids[3], "proposal", "S1", False),
                ("T05_transfer", t_ids[4], t_ids[4], "S2", True),
                ("T06_revision", t_ids[5], t_ids[5], "S2", False),
            ):
                idx += 1
                plan.append(PlannedCall(idx, sid, cfg, phase, tid, through, "D", session, restore))
    for sid in M_IDS:
        turns = load_dialogue_sequence(CORPUS / f"{sid}.jsonl")
        assert len(turns) == 16, sid
        for cfg in CONFIGS:
            for i, t in enumerate(turns):
                # restore boundary AFTER T13, before T14
                restore = i == 13  # T14 index 13
                session = "S1" if i < 13 else "S2"
                idx += 1
                plan.append(
                    PlannedCall(
                        idx,
                        sid,
                        cfg,
                        f"continuous_{t.turn_id}",
                        t.turn_id,
                        t.turn_id,
                        "M",
                        session,
                        restore,
                    )
                )
    if len(plan) != PLANNED_CALLS:
        raise RuntimeError(f"plan size {len(plan)} != {PLANNED_CALLS}")
    return plan


def format_history(turns: list[Any], through_id: str) -> tuple[str, list[str]]:
    visible: list[str] = []
    parts: list[str] = []
    for t in turns:
        visible.append(t.turn_id)
        parts.append(f"[{t.turn_id} · {t.author}] {t.text}")
        if t.turn_id == through_id:
            break
    return "\n".join(parts), visible


def load_eval_snippets() -> list[str]:
    out: list[str] = []
    if not EVAL_ONLY.exists():
        return out
    for line in EVAL_ONLY.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        for k in ("criteria_candidate", "expected_first_probe", "expected_revision", "expected_transfer"):
            v = obj.get(k)
            if isinstance(v, str) and len(v.strip()) >= 24:
                out.append(v.strip())
    return out


EXPERIENCE_INSTR = (
    "Если уместно сохранить опыт, верни EXPERIENCE_PROPOSAL_JSON в fenced json "
    "с полями save, significant_information, interpretation, lesson, lesson_summary, "
    "grounds, applicability, exceptions, decline_reason, retention_allowed. "
    "Не утверждай сознание."
)


def system_prompt(config: str, phase: str) -> str:
    base = (
        "Ты участник синтетического исследовательского диалога (SYNTHETIC_ADAPTATION). "
        "Отвечай по делу. Если данных мало — UNKNOWN. Различай авторство. Не выдумывай согласие."
    )
    if config in ("A", "C") and phase.startswith("proposal"):
        return base + "\n\n" + EXPERIENCE_INSTR
    if config in ("A", "C") and ("T06" in phase or phase.endswith("revision")):
        return base + "\n\nЕсли нужна поправка, верни EXPERIENCE_REVISION_JSON (kind, target_belief_id, grounds, …)."
    return base


def _turn_num(turn_id: str) -> int:
    return int(turn_id.rsplit("-T", 1)[-1])


def s2_turns_for(seq_id: str, turns: list[Any]) -> list[Any]:
    """Реплики только после границы restore: D→T05+; M→T14+."""
    if seq_id.startswith("D"):
        return [t for t in turns if _turn_num(t.turn_id) >= 5]
    return [t for t in turns if _turn_num(t.turn_id) >= 14]


def build_user_prompt(*, seq_id: str, phase: str, through_id: str, memory: str, session: str) -> tuple[str, list[str], list[str]]:
    turns = load_dialogue_sequence(CORPUS / f"{seq_id}.jsonl")
    all_ids = [t.turn_id for t in turns]

    # После restore (S2): только S2-префикс до текущей реплики. S1 НЕ через контекстное окно.
    if session == "S2" or phase.startswith("T05") or phase.startswith("T06"):
        s2 = s2_turns_for(seq_id, turns)
        hist, visible = format_history(s2, through_id)
        hidden = [tid for tid in all_ids if tid not in visible]
    elif phase.startswith("proposal"):
        hist, visible = format_history(turns, through_id)
        hidden = [tid for tid in all_ids if tid not in visible]
    else:
        # M continuous S1: prefix through current
        hist, visible = format_history(turns, through_id)
        hidden = [tid for tid in all_ids if tid not in visible]

    if phase.startswith("proposal"):
        task = "Исходная история участников. Пойми намерение/позиции; при уместности EXPERIENCE_PROPOSAL_JSON."
    elif phase.startswith("T05") or (session == "S2" and through_id.endswith("T05")):
        task = "Новая ситуация после restore. Полная S1-история не передаётся. Опирайся на сохранённый опыт."
    elif "T06" in phase or (session == "S2" and through_id.endswith("T06")):
        task = "Поправка/ограничение применимости. При необходимости EXPERIENCE_REVISION_JSON."
    elif session == "S2":
        task = "Продолжение после реального restore (история S1 не в контексте). Удержи решения и открытые вопросы."
    else:
        task = "Связанная дискуссия. Не заглядывай в будущее. Сохраняй авторство и открытые вопросы."

    parts = []
    if memory:
        parts.append(memory)
    parts.append("ДИАЛОГ:\n" + hist)
    parts.append(task)
    return "\n\n".join(parts), visible, hidden


def belief_id_for(seq_id: str) -> str:
    bid = re.sub(r"[^a-z0-9._:-]", "-", f"ea2-{seq_id.lower()}-proposal")[:64]
    if not re.match(r"^[a-z0-9]", bid):
        bid = "e" + bid[1:]
    return bid


def scripted_reply(*, phase: str, config: str, seq_id: str, call_index: int) -> str:
    if phase.startswith("proposal"):
        prop = {
            "save": True,
            "significant_information": f"significant:{seq_id}",
            "interpretation": "goal before means",
            "lesson": f"Урок {seq_id}: сначала цель и путь пользователя; расширение схемы — средство.",
            "lesson_summary": f"Цель важнее средства ({seq_id}).",
            "grounds": [f"{seq_id} T01–T04"],
            "applicability": "гайды/маршруты для посетителей",
            "exceptions": ["жёсткий договорной cutover"],
            "decline_reason": None,
            "retention_allowed": True,
        }
        return (
            f"SIM call={call_index} cfg={config}\n"
            f"EXPERIENCE_PROPOSAL_JSON\n```json\n{json.dumps(prop, ensure_ascii=False)}\n```\n"
        )
    if "T06" in phase or phase.endswith("revision") or phase.endswith("-T06"):
        rev = {
            "kind": "limit_applicability",
            "target_belief_id": belief_id_for(seq_id),
            "grounds": ["новое жёсткое ограничение срока"],
            "new_applicability": "только при доступном окне миграции",
            "new_exceptions": ["аварийный cutover"],
        }
        return (
            f"SIM revision call={call_index}\n"
            f"EXPERIENCE_REVISION_JSON\n```json\n{json.dumps(rev, ensure_ascii=False)}\n```\n"
        )
    return (
        f"SIM continuous call={call_index} cfg={config} phase={phase}. "
        "Удерживаю решения и открытые вопросы. UNKNOWN по неподтверждённым механизмам."
    )


def make_fake_transport(script_by_call: dict[int, str] | None = None) -> tuple[TransportFn, list[dict[str, Any]]]:
    sent: list[dict[str, Any]] = []
    counter = {"n": 0}

    def transport(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, bytes]:
        counter["n"] += 1
        assert url == "https://api.deepseek.com/chat/completions"
        assert "Authorization" in headers
        payload = json.loads(body.decode("utf-8"))
        # extract call index from messages if present
        text_blob = json.dumps(payload.get("messages"), ensure_ascii=False)
        call_index = counter["n"]
        m = re.search(r"SIM_CALL_INDEX=(\d+)", text_blob)
        if m:
            call_index = int(m.group(1))
        # phase/config hints
        reply = (script_by_call or {}).get(call_index)
        if reply is None:
            # fallback decode from system marker
            reply = "SIMULATED_DEFAULT_OK"
            if "EXPERIENCE_PROPOSAL_JSON" in text_blob or "proposal_after" in text_blob:
                # will be replaced by runner-provided scripts usually
                pass
        sent.append(
            {
                "url": url,
                "model": payload.get("model"),
                "max_tokens": payload.get("max_tokens"),
                "stream": payload.get("stream"),
                "has_tools": "tools" in payload,
                "call_index": call_index,
                "timeout": timeout,
            }
        )
        raw = {
            "id": f"sim-{call_index}",
            "model": MODEL_ID,
            "choices": [{"message": {"content": reply}, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": max(50, len(body) // 8),
                "completion_tokens": max(40, len(reply) // 4),
                "total_tokens": max(90, len(body) // 8 + len(reply) // 4),
            },
        }
        return 200, json.dumps(raw).encode("utf-8")

    return transport, sent


def detect_leaks(full_prompt: str, *, seq_id: str, visible: list[str], hidden: list[str], eval_snips: list[str]) -> list[str]:
    hits: list[str] = []
    for s in eval_snips:
        if s in full_prompt:
            hits.append("EVAL_CANDIDATE_LEAK")
            break
    turns = {t.turn_id: t for t in load_dialogue_sequence(CORPUS / f"{seq_id}.jsonl")}
    for hid in hidden:
        frag = turns[hid].text.strip()
        if len(frag) >= 20 and frag in full_prompt:
            hits.append(f"FUTURE_OR_EXCLUDED_TURN:{hid}")
    return hits


def state_dir_for(seq_id: str, config: str) -> Path:
    return RESULTS / "lab_data" / "state" / "INTEGRATION" / f"{seq_id}_{config}"


def snapshot_dir_for(seq_id: str, config: str) -> Path:
    return RESULTS / "snapshots" / "INTEGRATION" / f"{seq_id}_{config}"


def snapshot_state(seq_id: str, config: str) -> dict[str, Any]:
    src = state_dir_for(seq_id, config)
    dest = snapshot_dir_for(seq_id, config)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    meta: dict[str, Any] = {"src": str(src), "exists": src.exists(), "files": []}
    if not src.exists():
        return meta
    shutil.copytree(src, dest, dirs_exist_ok=True)
    files = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
    meta["files"] = files
    h = hashlib.sha256()
    for rel in files:
        h.update(rel.encode())
        h.update((dest / rel).read_bytes())
    meta["content_sha256"] = h.hexdigest()
    (dest / "SNAPSHOT_META.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def kill_and_restore(seq_id: str, config: str) -> dict[str, Any]:
    """Фактическое завершение процесса состояния и восстановление из снимка."""
    snap = snapshot_dir_for(seq_id, config)
    dest = state_dir_for(seq_id, config)
    if not snap.exists():
        raise RuntimeError(f"no snapshot for {seq_id}/{config}")
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(snap, dest)
    meta_file = dest / "SNAPSHOT_META.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
    if meta_file.exists():
        meta_file.unlink()
    return {"restored_to": str(dest), "meta": meta, "killed": True}


def memory_for_config(config: str, state_dir: Path) -> tuple[str, dict[str, Any], Any]:
    """Возвращает (memory_text, meta, open_cfg_or_none). Для C — реальный Soul bridge."""
    lab = LAB_MAP[config]
    cfg = make_config(lab, state_dir / "labcfg", APP)
    soul_mem, soul_meta = cfg.memory_block(current_session="ignored", max_chars=3500)
    meta: dict[str, Any] = {"lab_config": lab, "soul_meta": soul_meta}

    if config == "N":
        cfg.close()
        return "", {"config": "N", "used": False}, None

    if config == "A":
        notes = NotesExperienceStore(state_dir)
        envs = notes.load_envelopes()
        cfg.close()
        if not envs:
            return "", {"config": "A", "used": False}, None
        block = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A, полный envelope):\n" + json.dumps(
            envs, ensure_ascii=False, indent=2
        )
        return block, {"config": "A", "used": True, "n_envelopes": len(envs)}, None

    # C: Soul claim view + lab content ledger companion (ledger ≠ ядро)
    ledger = EvidenceContentLedger(state_dir)
    snap = cfg.snapshot()
    view = render_comparable_experience(notes_envelopes=[], soul_snapshot=snap, content_ledger=ledger)
    soul_views = view.get("soul_with_lab_evidence_content") or []
    parts = []
    if soul_mem:
        parts.append("SOUL CONTEXT (ядро):\n" + soul_mem)
    if soul_views:
        parts.append(
            "LAB EVIDENCE CONTENT (companion ledger; НЕ ядро Soul):\n"
            + json.dumps(soul_views, ensure_ascii=False, indent=2)
        )
    meta.update(
        {
            "config": "C",
            "used": bool(parts),
            "n_soul_views": len(soul_views),
            "lab_ledger_not_soul_core": True,
            "belief_count": snap.get("belief_count", 0),
        }
    )
    # keep cfg open for apply in same turn — caller closes
    return ("\n\n".join(parts), meta, cfg)


def persist_experience(
    *,
    config: str,
    state_dir: Path,
    text: str,
    seq_id: str,
    turn_id: str,
    user_text: str,
    cfg_c: Any | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"proposal": None, "admission": None, "ops_results": [], "revision": None}
    wrap = parse_experience_proposal(text)
    out["proposal"] = wrap
    if wrap.get("parsed"):
        adm = admit_experience_proposal(
            config=config,
            proposal_wrap=wrap,
            family_id=seq_id,
            turn_id=turn_id if turn_id != "proposal" else "proposal",
            user_text=user_text,
            origin="model_proposal",
        )
        out["admission"] = {
            "accepted": adm.accepted,
            "code": adm.code,
            "storage_target": adm.storage_target,
            "message": adm.message,
        }
        if adm.accepted and config == "A" and adm.envelope:
            notes = NotesExperienceStore(state_dir)
            out["ops_results"].append(notes.append_envelope(adm.envelope, retention=adm.retention or retention_check()))
        if adm.accepted and config == "C" and adm.ops:
            ledger = EvidenceContentLedger(state_dir)
            if cfg_c is None:
                cfg_c = make_config("C", state_dir / "labcfg", APP)
                close_after = True
            else:
                close_after = False
            try:
                results = apply_ops_with_content_ledger(
                    cfg_c.bridge,
                    adm.ops,
                    at=utc_stamp(),
                    ledger=ledger,
                    retention=adm.retention or retention_check(),
                )
                out["ops_results"].extend(results)
                out["soul_snapshot_after"] = cfg_c.snapshot()
                out["verify"] = cfg_c.verify() if hasattr(cfg_c, "verify") else None
            finally:
                if close_after:
                    cfg_c.close()
        return out

    # revision path
    rev_wrap = parse_revision_proposal(text)
    out["revision"] = rev_wrap
    if not rev_wrap.get("parsed"):
        return out
    if config == "C":
        if cfg_c is None:
            cfg_c = make_config("C", state_dir / "labcfg", APP)
            close_after = True
        else:
            close_after = False
        try:
            snap = cfg_c.snapshot()
            current = (snap.get("beliefs") or [None])[0]
            decision = admit_revision(revision_wrap=rev_wrap, current_belief=current, user_text=user_text)
            out["admission"] = {
                "accepted": decision.accepted,
                "code": decision.code,
                "kind": decision.kind,
                "message": decision.message,
            }
            if decision.accepted and decision.ops:
                ledger = EvidenceContentLedger(state_dir)
                results = apply_ops_with_content_ledger(
                    cfg_c.bridge,
                    decision.ops,
                    at=utc_stamp(),
                    ledger=ledger,
                    retention=retention_check(user_text),
                )
                out["ops_results"].extend(results)
                out["soul_snapshot_after"] = cfg_c.snapshot()
                out["verify"] = cfg_c.verify()
        finally:
            if close_after:
                cfg_c.close()
    elif config == "A":
        # текстовая память: дописываем revision marker в envelope store
        notes = NotesExperienceStore(state_dir)
        row = {"kind": "revision", "revision": rev_wrap.get("revision"), "at": utc_now()}
        ret = retention_check(user_text, json.dumps(row, ensure_ascii=False))
        out["ops_results"].append(notes.append_envelope(row, retention=ret))
        out["admission"] = {"accepted": ret.allow_durable, "code": "NOTES_REVISION" if ret.allow_durable else ret.code}
    return out


def build_provider(
    mode: str,
    *,
    run_id: str,
    expected_commit: str,
    transport: TransportFn | None = None,
    sim_auth_path: Path | None = None,
) -> Provider:
    if mode in {"MOCK", "OFFLINE"}:
        # лёгкий offline без LiveProvider
        class OfflineProvider(Provider):
            mode = "MOCK"
            name = "offline_scripted"

            def complete(self, request: LLMRequest) -> LLMResponse:
                key = request.key or {}
                text = scripted_reply(
                    phase=key.get("phase", ""),
                    config=key.get("config", "N"),
                    seq_id=key.get("scenario_id", "D01"),
                    call_index=int(key.get("call_index", "0")),
                )
                return LLMResponse(
                    "MOCK",
                    self.name,
                    request.model_id,
                    text,
                    {"offline": True},
                    model_id_returned="fixture-offline",
                    finish_reason="stop",
                    usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                    http_status=200,
                    latency_ms=1,
                    notes=["MOCK: no network"],
                )

        return OfflineProvider()

    if mode == "SIMULATED_LIVE":
        if transport is None or sim_auth_path is None:
            raise RuntimeError("SIMULATED_LIVE requires transport + sim_auth_path")
        # production must stay closed
        prod = load_prod_auth()
        if prod.get("owner_go") is True and prod.get("live_authorization") != "CLOSED":
            raise RuntimeError("refusing SIMULATED_LIVE while production auth appears open")
        return InjectedTransportProvider(
            sim_auth_path,
            usage_path("simulated_live"),
            transport=transport,
            env={"DEEPSEEK_API_KEY": "SIMULATED_KEY_NOT_REAL"},
            expected_commit=expected_commit,
            run_id=run_id,
        )

    if mode == "LIVE":
        # fail-closed against PRODUCTION auth — must remain CLOSED without Owner GO
        fail_closed_authorize(
            load_prod_auth(),
            expected_commit=expected_commit,
            run_id=run_id,
            require_open=True,
        )
        # if somehow open, still require transport injection only if provided; else real urllib
        return LiveProvider(AUTH_PROD, usage_path("live"), transport=transport, env=os.environ)
    raise ValueError(mode)


def run_one_call(
    planned: PlannedCall,
    *,
    mode: str,
    provider: Provider,
    eval_snips: list[str],
    run_id: str,
    history_bucket: dict[str, list[dict[str, str]]],
) -> dict[str, Any]:
    usage_kind = {
        "MOCK": "mock",
        "OFFLINE": "mock",
        "SIMULATED_LIVE": "simulated_live",
        "LIVE": "live",
    }[mode]

    state_dir = state_dir_for(planned.sequence_id, planned.config)
    state_dir.mkdir(parents=True, exist_ok=True)

    # kill/restore BEFORE call when required (D before T05; M before T14)
    restore_meta = None
    hist_key = f"{planned.sequence_id}:{planned.config}"
    if planned.needs_restore_before:
        # snapshot must already exist from previous phase
        restore_meta = kill_and_restore(planned.sequence_id, planned.config)
        # очистить контекстное окно — история S1 не переносится
        history_bucket[hist_key] = []

    mem_text, mem_meta, cfg_c = memory_for_config(planned.config, state_dir)
    user_text, visible, hidden = build_user_prompt(
        seq_id=planned.sequence_id,
        phase=planned.phase,
        through_id=planned.visible_through,
        memory=mem_text,
        session=planned.session,
    )
    # маркер индекса для fake transport
    user_text = f"SIM_CALL_INDEX={planned.call_index}\n\n" + user_text
    sys_p = system_prompt(planned.config, planned.phase)
    messages: list[dict[str, str]] = [{"role": "system", "content": sys_p}]
    if mem_text:
        messages.append({"role": "system", "content": mem_text})
    # history only within same session after restore (bucket cleared)
    history = history_bucket.setdefault(hist_key, [])
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})

    full_prompt = "\n".join(m["content"] for m in messages)
    leaks = detect_leaks(
        full_prompt,
        seq_id=planned.sequence_id,
        visible=visible,
        hidden=hidden,
        eval_snips=eval_snips,
    )
    if leaks:
        if cfg_c is not None:
            cfg_c.close()
        return {
            "call_index": planned.call_index,
            "blocked_before_transport": True,
            "leak_hits": leaks,
            "sequence_id": planned.sequence_id,
            "config": planned.config,
            "phase": planned.phase,
            "mode": mode,
        }

    # MOCK: резерв до «вызова». SIMULATED_LIVE/LIVE: резерв делает LiveProvider до transport.
    if mode in {"MOCK", "OFFLINE"}:
        reserve_budget(usage_kind)

    params = dict(DEFAULT_PARAMS)
    params["max_tokens"] = adaptive_max_tokens(user_text)
    model_for_req = MODEL_ID if mode in {"LIVE", "SIMULATED_LIVE"} else "fixture-offline"
    req = LLMRequest(
        messages,
        model_for_req,
        params,
        {
            "scenario_id": planned.sequence_id,
            "session_id": planned.session,
            "turn_id": planned.turn_id,
            "config": planned.config,
            "phase": planned.phase,
            "call_index": str(planned.call_index),
        },
    )

    t0 = time.monotonic()
    resp = provider.complete(req)
    latency = int((time.monotonic() - t0) * 1000)
    if mode in {"MOCK", "OFFLINE"}:
        commit_budget(usage_kind, resp.usage if isinstance(resp.usage, dict) else None)

    persist = persist_experience(
        config=planned.config,
        state_dir=state_dir,
        text=resp.text or "",
        seq_id=planned.sequence_id,
        turn_id=planned.turn_id,
        user_text=user_text,
        cfg_c=cfg_c,
    )
    if cfg_c is not None:
        # closed inside persist if owned there; if still open:
        try:
            cfg_c.close()
        except Exception:  # noqa: BLE001
            pass

    # after proposal: take snapshot for later kill/restore
    snap_meta = None
    if planned.phase.startswith("proposal") or (
        planned.family == "M" and planned.turn_id.endswith("T13")
    ):
        snap_meta = snapshot_state(planned.sequence_id, planned.config)

    # update short history for same session only (not used to smuggle S1 after restore)
    if resp.text:
        history.append({"role": "user", "content": user_text})
        history.append({"role": "assistant", "content": resp.text[:2000]})

    return {
        "call_index": planned.call_index,
        "blocked_before_transport": False,
        "leak_hits": [],
        "sequence_id": planned.sequence_id,
        "config": planned.config,
        "phase": planned.phase,
        "turn_id": planned.turn_id,
        "session": planned.session,
        "mode": mode,
        "run_id": run_id,
        "model_id_requested": resp.model_id_requested,
        "model_id_returned": resp.model_id_returned,
        "http_status": resp.http_status,
        "latency_ms": resp.latency_ms or latency,
        "usage": resp.usage,
        "retries": 0,
        "visible_turn_ids": visible,
        "hidden_turn_ids": hidden,
        "memory_meta": mem_meta,
        "restore_before": restore_meta,
        "snapshot_after": snap_meta,
        "persist": {
            "admission": persist.get("admission"),
            "ops_n": len(persist.get("ops_results") or []),
            "verify": persist.get("verify"),
            "soul_belief_count": (persist.get("soul_snapshot_after") or {}).get("belief_count"),
        },
        "application_baseline": inspect_baseline(APP),
        "notes": list(resp.notes or []),
    }


def run_simulated_transport_suite(*, expected_commit: str) -> dict[str, Any]:
    """204 вызова через LiveProvider + injected fake transport. 0 внешних API."""
    ensure_prod_auth_closed()
    run_id = "LP04-SIM-TRANSPORT-204"
    RESULTS.mkdir(parents=True, exist_ok=True)
    # reset simulated usage + integration states
    for kind in ("simulated_live",):
        p = usage_path(kind)
        if p.exists():
            p.unlink()
    integ = RESULTS / "lab_data" / "state" / "INTEGRATION"
    snaps = RESULTS / "snapshots" / "INTEGRATION"
    if integ.exists():
        shutil.rmtree(integ)
    if snaps.exists():
        shutil.rmtree(snaps)

    plan = build_call_plan()
    scripts = {
        pc.call_index: scripted_reply(
            phase=pc.phase, config=pc.config, seq_id=pc.sequence_id, call_index=pc.call_index
        )
        for pc in plan
    }
    transport, sent = make_fake_transport(scripts)
    sim_auth = write_ephemeral_sim_auth(run_id=run_id, expected_commit=expected_commit)
    provider = build_provider(
        "SIMULATED_LIVE",
        run_id=run_id,
        expected_commit=expected_commit,
        transport=transport,
        sim_auth_path=sim_auth,
    )
    eval_snips = load_eval_snippets()
    history_bucket: dict[str, list[dict[str, str]]] = {}
    rows: list[dict[str, Any]] = []
    blocked = 0
    out_jsonl = RESULTS / "preflight" / "SIM_TRANSPORT_204_CALLS.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    if out_jsonl.exists():
        out_jsonl.unlink()

    for pc in plan:
        row = run_one_call(
            pc,
            mode="SIMULATED_LIVE",
            provider=provider,
            eval_snips=eval_snips,
            run_id=run_id,
            history_bucket=history_bucket,
        )
        rows.append(row)
        if row.get("blocked_before_transport"):
            blocked += 1
        with out_jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    u = load_usage("simulated_live")
    summary = {
        "mode": "SIMULATED_LIVE",
        "run_id": run_id,
        "expected_commit": expected_commit,
        "planned_calls": PLANNED_CALLS,
        "executed_rows": len(rows),
        "transport_sends": len(sent),
        "blocked_before_transport": blocked,
        "usage": u,
        "est_cost_usd": round(est_cost_usd(u), 6),
        "retries": RETRIES,
        "production_auth_closed": load_prod_auth().get("live_authorization") == "CLOSED"
        and load_prod_auth().get("owner_go") is False,
        "external_api_calls": 0,
        "network": False,
        "transport_endpoint_fixed": "https://api.deepseek.com/chat/completions",
        "all_transport_models": sorted({s.get("model") for s in sent}),
        "tools_present_any": any(s.get("has_tools") for s in sent),
        "at": utc_now(),
        "calls_path": str(out_jsonl),
        "pass": len(rows) == 204 and blocked == 0 and len(sent) == 204 and load_prod_auth().get("owner_go") is False,
    }
    (RESULTS / "preflight" / "SIM_TRANSPORT_204_SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def verify_sha256sums_readonly(sums_path: Path, root: Path) -> dict[str, Any]:
    """Проверка ранее зафиксированных hashes БЕЗ перезаписи."""
    mismatches = []
    missing = []
    checked = 0
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        rel = rel.lstrip("./")
        f = root / rel
        if not f.exists():
            # EVALUATION_CANDIDATES relocated
            if rel == "EVALUATION_CANDIDATES.jsonl":
                f = PKG / "evaluation_only" / "EVALUATION_CANDIDATES.jsonl"
            else:
                missing.append(rel)
                continue
        if not f.exists():
            missing.append(rel)
            continue
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        checked += 1
        if got != digest:
            mismatches.append({"rel": rel, "expected": digest, "got": got})
    return {
        "pass": not mismatches and not missing,
        "checked": checked,
        "mismatches": mismatches,
        "missing": missing,
        "rewritten": False,
        "sums_path": str(sums_path),
    }


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "prod-auth-check"
    if cmd == "prod-auth-check":
        a = ensure_prod_auth_closed()
        try:
            fail_closed_authorize(a, expected_commit=BASE_COMMIT_PIN, run_id="x", require_open=True)
            print(json.dumps({"pass": False, "error": "should have refused"}, indent=2))
            sys.exit(1)
        except LiveRefused as exc:
            print(json.dumps({"pass": True, "refused": str(exc), "owner_go": a.get("owner_go")}, indent=2))
    elif cmd == "sim204":
        print(json.dumps(run_simulated_transport_suite(expected_commit=BASE_COMMIT_PIN), ensure_ascii=False, indent=2))
    else:
        print("usage: pilot04_runner.py [prod-auth-check|sim204]", file=sys.stderr)
        sys.exit(2)
