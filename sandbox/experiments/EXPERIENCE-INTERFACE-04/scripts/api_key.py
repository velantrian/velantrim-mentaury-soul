#!/usr/bin/env python3
"""Безопасное разрешение API-ключа для LIVE — без записи секрета в журналы."""
from __future__ import annotations

import os

KEY_ENV_VARS = ("DEEPSEEK_API_KEY", "OBSLAB_DEEPSEEK_API_KEY")
BANNED_PREFIXES = (
    "TEST_ONLY",
    "FIXTURE",
    "PLACEHOLDER",
    "CHANGE_ME",
)
BANNED_EXACT = frozenset(
    {
        "TEST_ONLY_NO_LIVE_KEY",
        "FIXTURE_TRANSPORT_NO_LIVE_KEY",
        "",
    }
)


class ApiKeyError(RuntimeError):
    """Ключ отсутствует или тестовый — HTTP запрещён."""


def resolve_api_key(*, explicit: str | None = None, allow_synthetic_offline: bool = False) -> str:
    """Возвращает ключ из explicit или окружения.

    allow_synthetic_offline=True разрешает только для offline injected-HTTP тестов
    ключи вида sk-offline-synthetic-… (не TEST_ONLY_*).
    """
    candidates: list[str] = []
    if explicit is not None:
        candidates.append(explicit)
    for name in KEY_ENV_VARS:
        val = os.environ.get(name)
        if val is not None:
            candidates.append(val)
    if not candidates:
        raise ApiKeyError("LIVE refused: DEEPSEEK_API_KEY / OBSLAB_DEEPSEEK_API_KEY missing")

    key = candidates[0].strip()
    if key in BANNED_EXACT:
        raise ApiKeyError("LIVE refused: API key is missing or test-only placeholder")
    upper = key.upper()
    for pref in BANNED_PREFIXES:
        if upper.startswith(pref):
            raise ApiKeyError("LIVE refused: API key looks like test/fixture placeholder")
    if allow_synthetic_offline and key.startswith("sk-offline-synthetic-"):
        return key
    if len(key) < 20:
        raise ApiKeyError("LIVE refused: API key too short / malformed")
    return key


def redact_authorization_header(value: str) -> str:
    if not value:
        return ""
    if value.lower().startswith("bearer "):
        return "Bearer ***"
    return "***"
