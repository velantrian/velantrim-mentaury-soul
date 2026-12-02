#!/usr/bin/env python3
"""LIVE authorization fail-closed gates for LP05 (template verification only)."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

ALLOWED_STATUS = frozenset({"OPEN", "AUTHORIZED"})
SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MODEL_ALLOW = frozenset({"deepseek-flash", "deepseek-v4-pro"})


class AuthError(RuntimeError):
    pass


def validate_live_auth(
    auth: dict[str, Any],
    *,
    actual_head: str,
    transport_fixture: bool,
    next_call_token_reserve: int = 0,
    next_call_usd_reserve: float = 0.0,
    tokens_used: int = 0,
    usd_used: float = 0.0,
    calls_used: int = 0,
) -> str:
    """Return authorization_class. FIXTURE may pass for fixture transport only."""
    auth_class = auth.get("authorization_class")
    if transport_fixture:
        if auth_class not in {"FIXTURE", "REAL_LIVE"}:
            # fixture runner may omit LIVE auth entirely
            return "FIXTURE"
        if auth_class == "REAL_LIVE" and auth.get("fixture_credentials_for_live") is True:
            raise AuthError("FIXTURE credentials must never authorize LIVE")
        return "FIXTURE"

    if auth_class != "REAL_LIVE":
        raise AuthError("LIVE refused: authorization_class must be REAL_LIVE")
    if auth.get("owner_go") is not True:
        raise AuthError("LIVE refused: owner_go != true")
    if auth.get("live_authorization") not in ALLOWED_STATUS:
        raise AuthError("LIVE refused: live_authorization not OPEN/AUTHORIZED")
    if auth.get("experiment_id") != "LIVE-PILOT-05":
        raise AuthError("LIVE refused: experiment_id mismatch")
    if auth.get("expected_commit") != actual_head:
        raise AuthError("LIVE refused: exact HEAD mismatch")
    run_id = auth.get("run_id")
    if not isinstance(run_id, str) or not SAFE_RUN_ID.fullmatch(run_id):
        raise AuthError("LIVE refused: invalid run_id")
    exp = auth.get("expires_at")
    if not exp:
        raise AuthError("LIVE refused: missing expires_at")
    # accept Zulu
    exp_dt = datetime.fromisoformat(str(exp).replace("Z", "+00:00"))
    if exp_dt <= datetime.now(timezone.utc):
        raise AuthError("LIVE refused: authorization expired")
    models = set(auth.get("authorized_models") or [])
    if not models or not models.issubset(MODEL_ALLOW):
        raise AuthError("LIVE refused: authorized model allow-list invalid")
    if auth.get("application_baseline") != "a8c41f83697fb281c051012260319b921cf2bde8":
        raise AuthError("LIVE refused: application baseline mismatch")
    if auth.get("corpus_sha256") != "138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c":
        raise AuthError("LIVE refused: corpus SHA mismatch")
    if auth.get("evaluation_criteria_frozen") is not True:
        raise AuthError("LIVE refused: evaluation criteria not frozen")
    if auth.get("synthetic_data_only") is not True:
        raise AuthError("LIVE refused: synthetic_data_only required")
    budget = float(auth.get("budget_usd_max") or 0)
    max_tokens = int(auth.get("max_total_tokens") or 0)
    max_calls = int(auth.get("max_calls") or 0)
    if budget <= 0 or max_tokens <= 0 or max_calls <= 0:
        raise AuthError("LIVE refused: ceilings must be finite positive")
    if int(auth.get("retries") or -1) != 0:
        raise AuthError("LIVE refused: retries must be 0")
    # proposed upper limits from EI-02 (not authorization by themselves)
    if max_calls > 408 or max_tokens > 5_000_000 or budget > 15.0:
        raise AuthError("LIVE refused: ceilings exceed proposed LP05 upper limits")
    # pre-transport reserve
    if calls_used + 1 > max_calls:
        raise AuthError("LIVE refused: call ceiling would be exceeded")
    if tokens_used + next_call_token_reserve > max_tokens:
        raise AuthError("LIVE refused: token ceiling would be exceeded")
    if usd_used + next_call_usd_reserve > budget:
        raise AuthError("LIVE refused: budget would be exceeded")
    if auth.get("fixture_credentials_for_live") is True:
        raise AuthError("FIXTURE credentials must never authorize LIVE")
    return "REAL_LIVE"
