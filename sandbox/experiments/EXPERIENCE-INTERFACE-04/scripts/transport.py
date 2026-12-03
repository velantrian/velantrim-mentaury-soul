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

from budget import LP05_REASONING_EFFORT, LP05_TEMPERATURE, LP05_THINKING

LIVE_ENDPOINT = "https://api.deepseek.com/chat/completions"
TransportFn = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]

# LP05 contract (DeepSeek docs): deepseek-flash / deepseek-v4-pro;
# thinking enabled (LP04 parity); temperature ignored by provider in thinking mode.
LIVE_BODY_DEFAULTS = {
    "temperature": LP05_TEMPERATURE,
    "stream": False,
    "thinking": LP05_THINKING,
    "reasoning_effort": LP05_REASONING_EFFORT,
}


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
    finish_reason: str | None = None
    error: dict[str, Any] | None = None
    latency_ms: int = 0
    started_at: str = ""
    finished_at: str = ""
    # True если Authorization содержал переданный ключ (без раскрытия значения)
    api_key_present: bool = False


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
                "response_content": reply,
                "response_preview": (reply or "")[:200],
                "finish_reason": "stop",
                "usage": usage,
                "http_status": 200,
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
            finish_reason="stop",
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
        allow_synthetic_offline_key: bool = False,
    ) -> None:
        from api_key import resolve_api_key

        self.allow_network = allow_network
        # Без fallback на TEST_ONLY — отсутствие/placeholder блокирует до HTTP
        self.api_key = resolve_api_key(
            explicit=api_key, allow_synthetic_offline=allow_synthetic_offline_key or (http_transport is not None)
        )
        self.timeout = timeout
        self.sent: list[dict[str, Any]] = []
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
        key_present = bool(self.api_key) and not self.api_key.upper().startswith("TEST_ONLY")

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
            "api_key_present": key_present,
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
                api_key_present=key_present,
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
                api_key_present=key_present,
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
                api_key_present=key_present,
            )

        try:
            choice = raw["choices"][0]
            text = choice["message"]["content"]
            finish_reason = choice.get("finish_reason")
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
                api_key_present=key_present,
            )

        usage = raw.get("usage") if isinstance(raw, dict) else {}
        if not isinstance(usage, dict):
            usage = {}
        usage_norm: dict[str, int] = {}
        for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if k in usage and usage[k] is not None:
                usage_norm[k] = int(usage[k])
        # reasoning / cache from nested details when present
        ctd = usage.get("completion_tokens_details") if isinstance(usage.get("completion_tokens_details"), dict) else {}
        ptd = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
        if "reasoning_tokens" in usage:
            usage_norm["reasoning_tokens"] = int(usage["reasoning_tokens"])
        elif ctd.get("reasoning_tokens") is not None:
            usage_norm["reasoning_tokens"] = int(ctd["reasoning_tokens"])
        if ptd.get("cached_tokens") is not None:
            usage_norm["cached_prompt_tokens"] = int(ptd["cached_tokens"])
        elif usage.get("prompt_cache_hit_tokens") is not None:
            usage_norm["cached_prompt_tokens"] = int(usage["prompt_cache_hit_tokens"])

        # reasoning_content for evidence (not billed twice)
        reasoning_content = None
        try:
            reasoning_content = (choice.get("message") or {}).get("reasoning_content")
        except Exception:  # noqa: BLE001
            reasoning_content = None
        # B3 / MEI-22: полный ответ — обязательное научное свидетельство; preview — доп. поле, не замена.
        capture["response_content"] = text or ""
        capture["response_preview"] = (text or "")[:200]
        capture["reasoning_content"] = reasoning_content
        capture["reasoning_preview"] = (reasoning_content or "")[:200] if reasoning_content else None
        capture["finish_reason"] = finish_reason
        capture["usage"] = usage_norm
        err = None
        if finish_reason and finish_reason != "stop":
            err = {"class": f"FINISH_{str(finish_reason).upper()}", "message": "truncated/non-stop finish — not full success"}
        return TransportResult(
            text=text,
            raw=raw,
            http_status=status,
            usage=usage_norm,
            network=uses_real_network,
            model_id_requested=request.model_id,
            model_id_returned=raw.get("model"),
            finish_reason=finish_reason,
            error=err,
            latency_ms=int((time.monotonic() - t0) * 1000),
            started_at=started,
            finished_at=finished,
            api_key_present=key_present,
        )
