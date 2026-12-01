#!/usr/bin/env python3
"""Общая runtime-обвязка LIVE-PILOT-04: пути, журналы, CLI LIVE, fixture transport.

Не открывает LIVE без Owner GO. simulation_only auth запрещён для команды live.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

RESULTS_ROOT = Path(
    os.environ.get(
        "LP04_RESULTS",
        "/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-04",
    )
)
REPO = Path("/agent/repos/velantrim-mentaury-soul")
AUTH_PROD = Path(
    os.environ.get(
        "LP04_AUTH",
        "/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit/LIVE_AUTHORIZATION_LIVE-PILOT-04.json",
    )
)
MODEL_ID = "deepseek-flash"
HARD_MAX_CALLS = 204
HARD_MAX_TOKENS = 5_000_000
HARD_MAX_USD = 10.0
RETRIES = 0
LIVE_SCOPE = "OBSERVATION_LAB_01_SYNTHETIC_ONLY"
LIVE_ENDPOINT = "https://api.deepseek.com/chat/completions"
# Явный allow-list статусов авторизации (не «всё кроме CLOSED»).
ALLOWED_LIVE_AUTH_STATUS = frozenset({"OPEN", "AUTHORIZED"})
# Разделение тестового и реального LIVE auth.
ALLOWED_AUTH_CLASS = frozenset({"FIXTURE", "REAL_LIVE"})
SAFE_RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


TransportFn = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]


class AuthError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_head(repo: Path = REPO) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo), text=True).strip()


def validate_safe_run_id(run_id: str) -> None:
    if not isinstance(run_id, str) or not SAFE_RUN_ID_RE.fullmatch(run_id):
        raise AuthError(
            "LIVE refused: run_id must match "
            r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"
        )


def layout_has_evidence(root: Path) -> bool:
    """Есть ли уже исполнительные артефакты под run layout."""
    if not root.exists():
        return False
    journals = root / "journals"
    if journals.is_dir():
        for p in journals.glob("*.jsonl"):
            if p.stat().st_size > 0:
                return True
    state = root / "state"
    if state.is_dir() and any(state.rglob("*")):
        return True
    usage = root / "budget" / "usage.json"
    if usage.is_file():
        try:
            u = json.loads(usage.read_text(encoding="utf-8"))
            if int(u.get("calls") or 0) > 0:
                return True
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return True
    return False


@dataclass
class RunLayout:
    """Изоляция state/snapshots/journals/usage по mode/run_id."""

    mode: str
    run_id: str
    root: Path

    @classmethod
    def create(
        cls,
        mode: str,
        run_id: str,
        *,
        clean: bool = False,
        forbid_existing_evidence: bool = False,
    ) -> "RunLayout":
        validate_safe_run_id(run_id)
        root = RESULTS_ROOT / "runs" / mode / run_id
        if forbid_existing_evidence and root.exists():
            # Для LIVE: запрет reuse и accidental deletion существующего evidence.
            raise AuthError(
                f"LIVE refused: run_id layout already exists under {mode}/{run_id}; "
                "reuse or deletion of existing LIVE evidence is forbidden"
            )
        if clean and root.exists():
            if mode == "LIVE":
                raise AuthError(
                    "LIVE refused: clean wipe of LIVE evidence is forbidden; "
                    "choose a new run_id"
                )
            if layout_has_evidence(root) and mode.startswith("LIVE"):
                raise AuthError("LIVE refused: refusing to delete existing LIVE evidence")
            shutil.rmtree(root)
        for sub in ("state", "snapshots", "journals", "budget"):
            (root / sub).mkdir(parents=True, exist_ok=True)
        return cls(mode=mode, run_id=run_id, root=root)

    def state_dir(self, seq_id: str, config: str) -> Path:
        return self.root / "state" / f"{seq_id}_{config}"

    def snapshot_dir(self, seq_id: str, config: str) -> Path:
        return self.root / "snapshots" / f"{seq_id}_{config}"

    def usage_file(self) -> Path:
        return self.root / "budget" / "usage.json"

    def journal(self, name: str) -> Path:
        return self.root / "journals" / name


def load_usage(layout: RunLayout) -> dict[str, Any]:
    p = layout.usage_file()
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "calls": 0,
        "total_tokens": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "retries_attempted": 0,
        "mode": layout.mode,
        "run_id": layout.run_id,
    }


def save_usage(layout: RunLayout, u: dict[str, Any]) -> None:
    u = dict(u)
    u["mode"] = layout.mode
    u["run_id"] = layout.run_id
    layout.usage_file().write_text(json.dumps(u, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def redact_for_retention(text: str | None) -> str | None:
    if text is None:
        return None
    from experience_adapter_02 import find_forbidden, redact_forbidden

    if find_forbidden(text):
        return redact_forbidden(text)
    return text


def redact_tree(obj: Any) -> Any:
    """Retention redact по всем вложенным строковым полям журнала."""
    if isinstance(obj, str):
        return redact_for_retention(obj)
    if isinstance(obj, dict):
        return {k: redact_tree(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_tree(x) for x in obj]
    if isinstance(obj, tuple):
        return [redact_tree(x) for x in obj]
    return obj


def append_journal(layout: RunLayout, name: str, row: dict[str, Any]) -> None:
    path = layout.journal(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    safe = redact_tree(row)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(safe, ensure_ascii=False, sort_keys=True) + "\n")


def load_auth(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AuthError(f"authorization file missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_authorization_class(auth: dict[str, Any]) -> str:
    """Нормализует класс auth: FIXTURE | REAL_LIVE."""
    raw = auth.get("authorization_class")
    if raw is None and auth.get("fixture_transport_only") is True:
        return "FIXTURE"
    if raw is None:
        raise AuthError(
            "LIVE refused: authorization_class required "
            f"(allowed: {sorted(ALLOWED_AUTH_CLASS)})"
        )
    cls = str(raw).strip().upper()
    if cls not in ALLOWED_AUTH_CLASS:
        raise AuthError(
            f"LIVE refused: authorization_class must be one of {sorted(ALLOWED_AUTH_CLASS)} "
            f"(got {raw!r})"
        )
    if cls == "FIXTURE" and auth.get("fixture_transport_only") is False:
        raise AuthError("LIVE refused: FIXTURE class requires fixture_transport_only=true")
    if cls == "REAL_LIVE" and auth.get("fixture_transport_only") is True:
        raise AuthError("LIVE refused: REAL_LIVE class cannot set fixture_transport_only=true")
    return cls


def authorize_live(
    auth: dict[str, Any],
    *,
    run_id: str,
    actual_head: str,
    transport_fixture: bool = False,
) -> str:
    """Fail-closed для команды LIVE. simulation_only запрещён.

    Возвращает authorization_class. FIXTURE без --transport-fixture → отказ ДО сети.
    """
    if auth.get("simulation_only") is True:
        raise AuthError("LIVE refused: simulation_only authorization is forbidden for LIVE CLI")
    if auth.get("not_production_authorization") is True:
        raise AuthError("LIVE refused: non-production authorization cannot open LIVE")
    if auth.get("owner_go") is not True:
        raise AuthError("LIVE refused: owner_go is not true")
    status = auth.get("live_authorization")
    if status not in ALLOWED_LIVE_AUTH_STATUS:
        raise AuthError(
            "LIVE refused: live_authorization must be explicit allowed status "
            f"in {sorted(ALLOWED_LIVE_AUTH_STATUS)} (got {status!r})"
        )

    auth_class = resolve_authorization_class(auth)
    # Разделение FIXTURE / REAL_LIVE — до любых provider/network вызовов.
    if auth_class == "FIXTURE" and not transport_fixture:
        raise AuthError(
            "LIVE refused: FIXTURE authorization cannot open REAL LIVE; "
            "use --transport-fixture or provide REAL_LIVE authorization"
        )
    if auth_class == "REAL_LIVE" and transport_fixture:
        raise AuthError(
            "LIVE refused: REAL_LIVE authorization cannot run under --transport-fixture"
        )

    if auth.get("scope") != LIVE_SCOPE:
        raise AuthError(f"LIVE refused: scope must be {LIVE_SCOPE}")
    if auth.get("synthetic_data_only") is not True:
        raise AuthError("LIVE refused: synthetic_data_only must be true")
    if auth.get("model_id") != MODEL_ID:
        raise AuthError(f"LIVE refused: model_id must be exactly {MODEL_ID}")
    if int(auth.get("retries", -1)) != 0:
        raise AuthError("LIVE refused: retries must be 0")
    if int(auth.get("max_calls", -1)) != HARD_MAX_CALLS:
        raise AuthError(f"LIVE refused: max_calls must be {HARD_MAX_CALLS}")

    # Конечный положительный денежный бюджет ≤ hard max.
    try:
        budget = float(auth.get("budget_usd_max"))
    except (TypeError, ValueError) as exc:
        raise AuthError("LIVE refused: budget_usd_max must be a finite positive number") from exc
    if not math.isfinite(budget) or budget <= 0:
        raise AuthError("LIVE refused: budget_usd_max must be a finite positive number")
    if budget > HARD_MAX_USD:
        raise AuthError("LIVE refused: budget_usd_max exceeds hard max")

    # Жёсткие потолки токенов.
    for key, hard in (
        ("max_total_tokens", HARD_MAX_TOKENS),
        ("max_completion_tokens_per_call", 131072),
        ("max_prompt_chars_per_call", 100000),
    ):
        val = auth.get(key)
        if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
            raise AuthError(f"LIVE refused: {key} must be positive int")
        if val > hard:
            raise AuthError(f"LIVE refused: {key} exceeds hard ceiling {hard}")

    exp = auth.get("expected_commit")
    if not exp:
        raise AuthError("LIVE refused: expected_commit required")
    if exp != actual_head:
        raise AuthError(f"LIVE refused: expected_commit {exp} != actual HEAD {actual_head}")

    validate_safe_run_id(run_id)
    rid = auth.get("run_id")
    if not rid:
        raise AuthError("LIVE refused: run_id required in authorization")
    validate_safe_run_id(str(rid))
    if rid != run_id:
        raise AuthError(f"LIVE refused: run_id mismatch auth={rid} cli={run_id}")

    if auth.get("crystal", "DISABLED") != "DISABLED" or auth.get("titan", "DISABLED") != "DISABLED":
        raise AuthError("LIVE refused: Crystal/Titan must remain DISABLED")

    try:
        expires = datetime.strptime(str(auth.get("expires_at")), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception as exc:  # noqa: BLE001
        raise AuthError("LIVE refused: expires_at must be YYYY-MM-DDTHH:MM:SSZ") from exc
    if expires <= datetime.now(timezone.utc):
        raise AuthError("LIVE refused: authorization expired")
    return auth_class


class FixtureTransportProvider:
    """Исполнительный маршрут transport без LIVE authorization / без simulation_only.

    Собирает тот же Chat Completions body, что LiveProvider, и вызывает injected transport.
    Это НЕ LIVE и не заявляет Owner GO.
    """

    mode = "FIXTURE_TRANSPORT"
    name = "fixture_transport"

    def __init__(self, layout: RunLayout, transport: TransportFn) -> None:
        self.layout = layout
        self.transport = transport
        self.model_id = MODEL_ID

    def complete(self, request: Any) -> Any:
        from obslab.llm import LLMResponse

        u = load_usage(self.layout)
        if int(u.get("retries_attempted", 0)) > RETRIES:
            raise RuntimeError("retries_forbidden")
        if int(u.get("calls", 0)) >= HARD_MAX_CALLS:
            raise RuntimeError("hard_max_calls")
        prompt_chars = sum(len(m["content"]) for m in request.messages)
        if prompt_chars > 100000:
            raise RuntimeError("prompt_too_large")
        if request.model_id != MODEL_ID:
            raise RuntimeError("model_id mismatch for fixture transport")

        max_tokens = min(int(request.params.get("max_tokens", 256)), 131072)
        body = {
            "model": self.model_id,
            "messages": request.messages,
            **{**request.params, "max_tokens": max_tokens},
        }
        headers = {"Content-Type": "application/json", "Authorization": "Bearer FIXTURE_TRANSPORT_NO_LIVE_KEY"}
        # reserve before transport
        u["calls"] = int(u.get("calls", 0)) + 1
        save_usage(self.layout, u)
        status, data = self.transport(LIVE_ENDPOINT, headers, json.dumps(body).encode("utf-8"), 60.0)
        raw = json.loads(data.decode("utf-8"))
        text = raw["choices"][0]["message"]["content"]
        usage = raw.get("usage") or {}
        if isinstance(usage.get("total_tokens"), int):
            u = load_usage(self.layout)
            u["total_tokens"] = int(u.get("total_tokens", 0)) + int(usage["total_tokens"])
            u["prompt_tokens"] = int(u.get("prompt_tokens", 0)) + int(usage.get("prompt_tokens") or 0)
            u["completion_tokens"] = int(u.get("completion_tokens", 0)) + int(usage.get("completion_tokens") or 0)
            save_usage(self.layout, u)
        return LLMResponse(
            "FIXTURE_TRANSPORT",
            self.name,
            self.model_id,
            text,
            raw,
            model_id_returned=raw.get("model"),
            finish_reason=raw["choices"][0].get("finish_reason"),
            usage=usage,
            http_status=status,
            latency_ms=1,
            notes=["FIXTURE_TRANSPORT: injected transport; NOT LIVE; no Owner GO"],
        )


def subprocess_state_probe(state_dir: Path, belief_id: str, app: Path) -> dict[str, Any]:
    """Фактическая граница процесса: новый Python-процесс открывает Soul sqlite после restore."""
    code = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from obslab.runner import make_config
app=Path(sys.argv[2]); state=Path(sys.argv[3]); bid=sys.argv[4]
cfg=make_config('C', state/'labcfg', app)
try:
    snap=cfg.snapshot(); v=cfg.verify()
    b=next((x for x in snap.get('beliefs') or [] if x.get('belief_id')==bid), None)
    print(json.dumps({
        'ok': bool(v.get('all_ok')) and b is not None,
        'belief_id': None if not b else b.get('belief_id'),
        'status': None if not b else b.get('status'),
        'evidence_against_n': 0 if not b else len(b.get('evidence_against') or []),
        'pid': __import__('os').getpid(),
        'all_ok': v.get('all_ok'),
    }, ensure_ascii=False))
finally:
    cfg.close()
"""
    lab = os.environ.get(
        "OBSLAB_ROOT",
        "/home/ubuntu/mentaury-portable-sandbox-01/restores/LIVE-PILOT-03-LAB/OBSERVATION-LAB-01",
    )
    proc = subprocess.run(
        [sys.executable, "-c", code, lab, str(app), str(state_dir), belief_id],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {"ok": False, "error": proc.stderr[-2000:], "returncode": proc.returncode}
    return json.loads(proc.stdout.strip().splitlines()[-1])
