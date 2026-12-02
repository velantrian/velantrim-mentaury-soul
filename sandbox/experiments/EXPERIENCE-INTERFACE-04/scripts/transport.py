#!/usr/bin/env python3
"""Общий transport interface для LP05: injected vs REAL_LIVE.

Offline: только InjectedTransport. NetworkLiveTransport требует allow_network
и никогда не вызывается в EI-04 acceptance.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol


LIVE_ENDPOINT = "https://api.deepseek.com/chat/completions"
TransportFn = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]


@dataclass
class TransportRequest:
    model_id: str
    messages: list[dict[str, str]]
    call_index: int
    max_tokens: int = 512
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class TransportResult:
    text: str
    raw: dict[str, Any]
    http_status: int
    usage: dict[str, int]
    network: bool


class Transport(Protocol):
    name: str
    network: bool

    def complete(self, request: TransportRequest) -> TransportResult: ...


class InjectedTransport:
    """Исполняет тот же Chat Completions body, что LIVE, без сети."""

    name = "injected"
    network = False

    def __init__(self, script_by_call: dict[int, str] | None = None) -> None:
        self.script_by_call = script_by_call or {}
        self.sent: list[dict[str, Any]] = []
        self._n = 0

    def complete(self, request: TransportRequest) -> TransportResult:
        self._n += 1
        body = {
            "model": request.model_id,
            "messages": request.messages,
            "max_tokens": request.max_tokens,
            "stream": False,
        }
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer FIXTURE_TRANSPORT_NO_LIVE_KEY",
        }
        # capture before reply
        last_user = next(
            (m.get("content") or "" for m in reversed(request.messages) if m.get("role") == "user"),
            "",
        )
        system = next((m.get("content") or "" for m in request.messages if m.get("role") == "system"), "")
        call_index = request.call_index
        m = re.search(r"SIM_CALL_INDEX=(\d+)", last_user)
        if m:
            call_index = int(m.group(1))
        reply = self.script_by_call.get(call_index)
        if reply is None:
            reply = "SIMULATED_DEFAULT_OK"
        self.sent.append(
            {
                "url": LIVE_ENDPOINT,
                "model": request.model_id,
                "call_index": call_index,
                "global_meta": request.meta,
                "system_chars": len(system),
                "user_chars": len(last_user),
                "user_preview": last_user[:400],
                "system_preview": system[:200],
                "has_memory_marker": "СОХРАНЁННЫЙ ОПЫТ" in last_user
                or "SOUL CONTEXT" in last_user
                or "LAB EVIDENCE CONTENT" in last_user,
                "has_dialog_marker": "ДИАЛОГ:" in last_user,
                "messages": request.messages,  # full capture for acceptance
                "network": False,
            }
        )
        usage = {
            "prompt_tokens": max(50, len(raw_body) // 8),
            "completion_tokens": max(40, len(reply) // 4),
            "total_tokens": max(90, len(raw_body) // 8 + len(reply) // 4),
        }
        raw = {
            "id": f"inj-{call_index}",
            "model": request.model_id,
            "choices": [{"message": {"content": reply}, "finish_reason": "stop"}],
            "usage": usage,
        }
        # optional: still invoke low-level fn for parity with LP04
        _ = headers
        return TransportResult(text=reply, raw=raw, http_status=200, usage=usage, network=False)


class NetworkLiveTransport:
    """REAL network transport — blocked in EI-04 offline package."""

    name = "network_live"
    network = True

    def __init__(self, *, allow_network: bool = False, api_key: str | None = None) -> None:
        self.allow_network = allow_network
        self.api_key = api_key
        self.sent: list[dict[str, Any]] = []

    def complete(self, request: TransportRequest) -> TransportResult:
        if not self.allow_network:
            raise RuntimeError("NETWORK_BLOCKED: REAL_LIVE network disabled in EXPERIENCE-INTERFACE-04")
        raise RuntimeError("NETWORK_BLOCKED: external LLM API calls forbidden in this stage")
