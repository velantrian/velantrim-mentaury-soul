#!/usr/bin/env python3
"""Атомарная уникальность run_id и одноразовое потребление authorization nonce."""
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
    fd = os.open(str(marker), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return run_dir


def consume_authorization_nonce(auth: dict[str, Any], registry_dir: Path) -> Path:
    """Атомарное одноразовое потребление nonce до первого внешнего вызова.

    Создаёт exclusive файл registry_dir / nonce — без read-modify-write гонки.
    """
    registry_dir.mkdir(parents=True, exist_ok=True)
    go_id = auth.get("authorization_nonce") or auth.get("owner_go_token")
    if not go_id:
        raise RunIdentityError("LIVE refused: missing authorization_nonce/owner_go_token for single-use")
    # безопасное имя файла
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in str(go_id))[:128]
    path = registry_dir / f"consumed-{safe}.json"
    payload = {
        "authorization_nonce": str(go_id),
        "run_id": auth.get("run_id"),
        "consumed_at": _utc(),
    }
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError as exc:
        raise RunIdentityError(
            f"LIVE refused: authorization nonce already consumed: {go_id}"
        ) from exc
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return path


def assert_owner_go_single_use(auth: dict[str, Any], registry: Path) -> None:
    """Совместимость: directory-based nonce consume рядом с legacy registry path."""
    # Если registry — файл, используем sibling directory
    if registry.suffix == ".json":
        reg_dir = registry.parent / (registry.stem + "_atoms")
    else:
        reg_dir = registry
    consume_authorization_nonce(auth, reg_dir)
