#!/usr/bin/env python3
"""Общий transport: InjectedTransport + NetworkLiveTransport (LP04 LiveProvider shape).

NetworkLiveTransport:
- сериализует Chat Completions body как LiveProvider;
- низкоуровневый HTTP подменяем через `http_transport` (offline);
- реальная сеть только если allow_network=True AND http_transport is default;
- без Owner GO / allow_network реальный default_transport не вызывается.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Protocol


LIVE_ENDPOINT = "https://api.deepseek.com/chat/completions"
TransportFn = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]

# Параметры тела как у LiveProvider DEFAULT_PARAMS (без thinking — LP05 synthetic ceiling).
LIVE_BODY_DEFAULTS = {"temperature": 0, "stream": False}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_http_transport(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, bytes]:
    """Fallback-копия obslab.llm.default_transport (байтовый POST)."""
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def resolve_verified_http_transport() -> TransportFn:
    """Подключает проверенный LP04/obslab default_transport, иначе локальный twin."""
    import os
    import sys

    lab = os.environ.get("OBSLAB_ROOT")
    if lab:
        sys.path.insert(0, lab)
        try:
            from obslab.llm import default_transport  # type: ignore

            return default_transport
        except Exception:  # noqa: BLE001
            pass
    return default_http_transport


@dataclass
class TransportRequest:
    model_id: str
    messages: list[dict[str, str]]
    call_index: int
    max_tokens: int = 512
    meta: dict[str, Any] = field(default_factory=dict)
    # LIVE requests must not carry fixture markers
    forbid_fixture_markers: bool = False


@dataclass
class TransportResult:
    text: str | None
    raw: dict[str, Any] | None
    http_status: int | None
    usage: dict[str, int]
    network: bool
    model_id_requested: str
    model_id_returned: str | None = None
    error: dict[str, Any] | None = None
    latency_ms: int = 0
    started_at: str = ""
    finished_at: str = ""


class Transport(Protocol):
    name: str
    network: bool
    sent: list[dict[str, Any]]

    def complete(self, request: TransportRequest) -> TransportResult: ...


def _check_no_fixture_markers(messages: list[dict[str, str]]) -> None:
    blob = "\n".join(m.get("content") or "" for m in messages)
    banned = ("SIM_CALL_INDEX=", "SIM_OUT ", "FIXTURE_TRANSPORT", "Bearer FIXTURE")
    for b in banned:
        if b in blob:
            raise RuntimeError(f"LIVE_REQUEST_CONTAINS_FIXTURE_MARKER: {b}")


class InjectedTransport:
    """Offline injected replies — тот же JSON body shape."""

    name = "injected"
    network = False

    def __init__(self, script_by_call: dict[int, str] | None = None) -> None:
        self.script_by_call = script_by_call or {}
        self.sent: list[dict[str, Any]] = []
        self._n = 0

    def complete(self, request: TransportRequest) -> TransportResult:
        self._n += 1
        started = utc_now()
        t0 = time.monotonic()
        body = {
            "model": request.model_id,
            "messages": request.messages,
            "max_tokens": request.max_tokens,
            "stream": False,
        }
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        last_user = next(
            (m.get("content") or "" for m in reversed(request.messages) if m.get("role") == "user"),
            "",
        )
        system = next((m.get("content") or "" for m in request.messages if m.get("role") == "system"), "")
        call_index = request.call_index
        m = re.search(r"SIM_CALL_INDEX=(\d+)", last_user)
        if m:
            call_index = int(m.group(1))
        reply = self.script_by_call.get(call_index) or "SIMULATED_DEFAULT_OK"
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
        finished = utc_now()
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
                "messages": request.messages,
                "request_body": body,
                "network": False,
                "started_at": started,
                "finished_at": finished,
            }
        )
        return TransportResult(
            text=reply,
            raw=raw,
            http_status=200,
            usage=usage,
            network=False,
            model_id_requested=request.model_id,
            model_id_returned=raw.get("model"),
            latency_ms=int((time.monotonic() - t0) * 1000),
            started_at=started,
            finished_at=finished,
        )


class NetworkLiveTransport:
    """REAL_LIVE path: LP04 LiveProvider serialization + pluggable low-level HTTP."""

    name = "network_live"
    network = True

    def __init__(
        self,
        *,
        allow_network: bool = False,
        api_key: str | None = None,
        http_transport: TransportFn | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.allow_network = allow_network
        self.api_key = api_key or "TEST_ONLY_NO_LIVE_KEY"
        self.timeout = timeout
        self.sent: list[dict[str, Any]] = []
        # If caller supplies http_transport, we use it even when allow_network=False
        # (offline serialization test). Real default_http_transport requires allow_network.
        self._http = http_transport
        self._using_default = http_transport is None

    def complete(self, request: TransportRequest) -> TransportResult:
        started = utc_now()
        t0 = time.monotonic()
        if request.forbid_fixture_markers:
            _check_no_fixture_markers(request.messages)

        body = {
            "model": request.model_id,
            "messages": request.messages,
            **LIVE_BODY_DEFAULTS,
            "max_tokens": int(request.max_tokens),
        }
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        http = self._http
        uses_real_network = False
        if http is None:
            if not self.allow_network:
                raise RuntimeError(
                    "LIVE refused: real network transport requires Owner GO + allow_network=true "
                    "(serialization path remains open when http_transport is injected)"
                )
            http = resolve_verified_http_transport()
            uses_real_network = True

        capture = {
            "url": LIVE_ENDPOINT,
            "model": request.model_id,
            "call_index": request.call_index,
            "global_meta": request.meta,
            "messages": request.messages,
            "request_body": body,
            "headers_redacted": {"Content-Type": headers["Content-Type"], "Authorization": "Bearer ***"},
            "network": uses_real_network,
            "http_transport": "default" if uses_real_network else "injected_http",
            "started_at": started,
        }
        self.sent.append(capture)

        try:
            status, data = http(LIVE_ENDPOINT, headers, raw_body, self.timeout)
        except Exception as exc:  # noqa: BLE001
            finished = utc_now()
            capture["finished_at"] = finished
            capture["error"] = type(exc).__name__
            return TransportResult(
                text=None,
                raw=None,
                http_status=None,
                usage={},
                network=uses_real_network,
                model_id_requested=request.model_id,
                error={"class": "TRANSPORT_ERROR", "message": type(exc).__name__},
                latency_ms=int((time.monotonic() - t0) * 1000),
                started_at=started,
                finished_at=finished,
            )

        finished = utc_now()
        capture["finished_at"] = finished
        capture["http_status"] = status
        try:
            raw = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return TransportResult(
                text=None,
                raw={"undecodable_bytes": len(data)},
                http_status=status,
                usage={},
                network=uses_real_network,
                model_id_requested=request.model_id,
                error={"class": "MALFORMED_ENVELOPE", "message": "response is not JSON"},
                latency_ms=int((time.monotonic() - t0) * 1000),
                started_at=started,
                finished_at=finished,
            )

        if status != 200:
            return TransportResult(
                text=None,
                raw=raw,
                http_status=status,
                usage={},
                network=uses_real_network,
                model_id_requested=request.model_id,
                model_id_returned=raw.get("model") if isinstance(raw, dict) else None,
                error={"class": f"HTTP_{status}", "message": "provider returned non-200"},
                latency_ms=int((time.monotonic() - t0) * 1000),
                started_at=started,
                finished_at=finished,
            )

        try:
            text = raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return TransportResult(
                text=None,
                raw=raw,
                http_status=status,
                usage={},
                network=uses_real_network,
                model_id_requested=request.model_id,
                model_id_returned=raw.get("model") if isinstance(raw, dict) else None,
                error={"class": "MALFORMED_ENVELOPE", "message": "no choices[0].message.content"},
                latency_ms=int((time.monotonic() - t0) * 1000),
                started_at=started,
                finished_at=finished,
            )

        usage = raw.get("usage") if isinstance(raw, dict) else {}
        if not isinstance(usage, dict):
            usage = {}
        capture["response_preview"] = (text or "")[:200]
        return TransportResult(
            text=text,
            raw=raw,
            http_status=status,
            usage={
                "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                "completion_tokens": int(usage.get("completion_tokens") or 0),
                "total_tokens": int(usage.get("total_tokens") or 0),
            },
            network=uses_real_network,
            model_id_requested=request.model_id,
            model_id_returned=raw.get("model"),
            latency_ms=int((time.monotonic() - t0) * 1000),
            started_at=started,
            finished_at=finished,
        )
