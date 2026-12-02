#!/usr/bin/env python3
"""Атомарная уникальность run_id — без shutil.rmtree существующего запуска."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class RunIdentityError(RuntimeError):
    pass


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def reserve_run_dir(root: Path, *, run_id: str, meta: dict[str, Any]) -> Path:
    """Создаёт каталог запуска атомарно. Если уже есть — reject (не чистить)."""
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / run_id
    marker = run_dir / "RUN_RESERVED.json"
    try:
        os.mkdir(run_dir)
    except FileExistsError as exc:
        raise RunIdentityError(
            f"LIVE refused: run_id already reserved/exists: {run_id} (no rmtree, no reuse)"
        ) from exc
    payload = {
        "run_id": run_id,
        "reserved_at": _utc(),
        "owner_go_consumed_for_this_run": bool(meta.get("owner_go")),
        "authorization_class": meta.get("authorization_class"),
        "expected_commit": meta.get("expected_commit"),
        **{k: meta[k] for k in ("transport", "mode") if k in meta},
    }
    # exclusive create
    fd = os.open(str(marker), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return run_dir


def assert_owner_go_single_use(auth: dict[str, Any], registry: Path) -> None:
    """Повторное использование того же Owner GO token/run authorization — reject."""
    registry.parent.mkdir(parents=True, exist_ok=True)
    go_id = auth.get("owner_go_token") or auth.get("authorization_nonce") or auth.get("run_id")
    if not go_id:
        raise RunIdentityError("LIVE refused: missing owner_go_token/authorization_nonce/run_id for single-use")
    key = str(go_id)
    used: dict[str, Any] = {}
    if registry.exists():
        used = json.loads(registry.read_text(encoding="utf-8"))
    if key in used:
        raise RunIdentityError(f"LIVE refused: Owner GO / authorization already consumed for {key}")
    # atomic-ish append via rewrite with exclusive check
    used[key] = {"consumed_at": _utc(), "run_id": auth.get("run_id")}
    tmp = registry.with_suffix(".tmp")
    tmp.write_text(json.dumps(used, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, registry)
