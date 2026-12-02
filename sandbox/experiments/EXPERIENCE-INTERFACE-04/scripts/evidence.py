#!/usr/bin/env python3
"""Append-only evidence journal с fsync — REQUEST_STARTED до HTTP, RESPONSE/ERROR после."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class EvidenceJournal:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.close(fd)

    def append(self, record: dict[str, Any], *, fsync: bool = True) -> None:
        # Никогда не писать сырой Authorization / api_key
        safe = {k: v for k, v in record.items() if k.lower() not in {"api_key", "authorization", "bearer"}}
        row = {"recorded_at": _utc(), **safe}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            if fsync:
                os.fsync(f.fileno())

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def call_counters(self) -> dict[str, int]:
        """Раздельный учёт из журнала (не из памяти процесса)."""
        rows = self.read_all()
        started = [r for r in rows if r.get("event") == "REQUEST_STARTED"]
        received = [r for r in rows if r.get("event") == "RESPONSE_RECEIVED"]
        errors = [r for r in rows if r.get("event") == "TRANSPORT_ERROR"]
        blocked = [r for r in rows if r.get("event") == "blocked_before_transport"]
        # ambiguous: started without terminal response/error
        terminals = {(r.get("global_index"), r.get("call_index")) for r in received + errors}
        ambiguous = 0
        for r in started:
            key = (r.get("global_index"), r.get("call_index"))
            if key not in terminals:
                ambiguous += 1
        return {
            "attempted": len(started),
            "completed": len(received),
            "failed": len(errors),
            "blocked": len(blocked),
            "ambiguous": ambiguous,
            "external_api_attempted": sum(1 for r in started if r.get("network")),
            "external_api_completed": sum(1 for r in received if r.get("network")),
            "external_api_failed": sum(1 for r in errors if r.get("network")),
        }
