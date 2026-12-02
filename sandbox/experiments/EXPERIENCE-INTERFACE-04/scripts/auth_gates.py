#!/usr/bin/env python3
"""Fail-closed LIVE authorization for LP05 / EI-04.

Исправление P0: retries=0 больше не отвергается через `x or -1`.
Проверки baseline/corpus/scoring — по фактическим хешам, не только строкам.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from paths import (
    EXPECTED_APP_BASELINE,
    EXPECTED_CORPUS_ARCHIVE_SHA,
    app_checkout,
    pkg_root,
    repo_root,
)

ALLOWED_STATUS = frozenset({"OPEN", "AUTHORIZED"})
SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MODEL_ALLOW = frozenset({"deepseek-flash", "deepseek-v4-pro"})
PROPOSED_MAX_CALLS = 408
PROPOSED_MAX_TOKENS = 5_000_000
PROPOSED_MAX_USD = 15.0


class AuthError(RuntimeError):
    """Отказ авторизации с точной причиной в str(self)."""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _require_exact_int(auth: dict[str, Any], key: str, *, expected: int | None = None) -> int:
    if key not in auth:
        raise AuthError(f"LIVE refused: missing {key}")
    val = auth[key]
    if isinstance(val, bool) or not isinstance(val, int):
        raise AuthError(f"LIVE refused: {key} must be int (not bool/str)")
    if expected is not None and val != expected:
        raise AuthError(f"LIVE refused: {key} must be {expected}")
    return val


def _require_finite_positive_number(auth: dict[str, Any], key: str) -> float:
    if key not in auth:
        raise AuthError(f"LIVE refused: missing {key}")
    val = auth[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise AuthError(f"LIVE refused: {key} must be number")
    f = float(val)
    if not math.isfinite(f) or f <= 0:
        raise AuthError(f"LIVE refused: {key} must be finite positive (no NaN/Inf/≤0)")
    return f


def verify_application_baseline(declared: str) -> str:
    if declared != EXPECTED_APP_BASELINE:
        raise AuthError("LIVE refused: application baseline mismatch (declared)")
    checkout = app_checkout()
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(checkout), text=True).strip()
    if actual != EXPECTED_APP_BASELINE:
        raise AuthError(f"LIVE refused: application checkout HEAD {actual} != pinned baseline")
    return actual


def verify_corpus_archive_sha(declared: str) -> str:
    if declared != EXPECTED_CORPUS_ARCHIVE_SHA:
        raise AuthError("LIVE refused: corpus SHA mismatch (declared)")
    manifest = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "CORPUS_MANIFEST.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    recorded = data.get("archive_sha256")
    if recorded != EXPECTED_CORPUS_ARCHIVE_SHA:
        raise AuthError("LIVE refused: CORPUS_MANIFEST archive_sha256 mismatch")
    return recorded


def verify_scoring_hashes(auth: dict[str, Any]) -> dict[str, str]:
    rubric = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "SCORING_RUBRIC.json"
    criteria = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "EVALUATION_CRITERIA.md"
    actual = {
        "scoring_rubric_sha256": _sha256_file(rubric),
        "evaluation_criteria_sha256": _sha256_file(criteria),
    }
    for key, dig in actual.items():
        declared = auth.get(key)
        if declared is None:
            raise AuthError(f"LIVE refused: missing {key}")
        if declared != dig:
            raise AuthError(f"LIVE refused: {key} mismatch vs file on disk")
    return actual


def parse_expiry(exp: Any) -> datetime:
    if not isinstance(exp, str) or not exp.strip():
        raise AuthError("LIVE refused: missing or malformed expires_at")
    try:
        if exp.endswith("Z") and "T" in exp:
            return datetime.strptime(exp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(exp.replace("Z", "+00:00"))
    except Exception as exc:  # noqa: BLE001
        raise AuthError("LIVE refused: malformed expires_at") from exc


def validate_live_auth(
    auth: dict[str, Any],
    *,
    actual_head: str,
    transport_fixture: bool,
    cli_run_id: str | None = None,
    requested_model: str | None = None,
    next_call_token_reserve: int = 0,
    next_call_usd_reserve: float = 0.0,
    tokens_used: int = 0,
    usd_used: float = 0.0,
    calls_used: int = 0,
    allow_network: bool = False,
    existing_live_run_ids: set[str] | None = None,
    skip_disk_hash_verify: bool = False,
) -> str:
    """Возвращает authorization_class.

    transport_fixture=True: FIXTURE или TEST_ONLY_INJECTED.
    allow_network=True разрешён только REAL_LIVE без fixture credentials.
    """
    if next_call_token_reserve < 0 or next_call_usd_reserve < 0 or tokens_used < 0 or usd_used < 0 or calls_used < 0:
        raise AuthError("LIVE refused: negative usage/reserve")

    auth_class = str(auth.get("authorization_class") or "").strip().upper()

    # --- fixture / test-only injected path (no network) ---
    if transport_fixture:
        if auth_class in {"", "CLOSED"}:
            return "FIXTURE"
        if auth_class == "FIXTURE":
            if auth.get("fixture_credentials_for_live") is True and allow_network:
                raise AuthError("FIXTURE credentials must never authorize network")
            return "FIXTURE"
        if auth_class == "TEST_ONLY_INJECTED":
            if allow_network or auth.get("allow_network") is True:
                raise AuthError("TEST_ONLY_INJECTED must never permit network")
            if auth.get("test_only_injected_transport") is not True:
                raise AuthError("TEST_ONLY_INJECTED requires test_only_injected_transport=true")
            # still validate retries / ceilings for live-entry parity
            _validate_shared_ceilings(auth, actual_head=actual_head, cli_run_id=cli_run_id, requested_model=requested_model)
            if not skip_disk_hash_verify:
                verify_application_baseline(str(auth.get("application_baseline") or ""))
                verify_corpus_archive_sha(str(auth.get("corpus_sha256") or ""))
                verify_scoring_hashes(auth)
            _budget_gate(
                auth,
                calls_used=calls_used,
                tokens_used=tokens_used,
                usd_used=usd_used,
                next_call_token_reserve=next_call_token_reserve,
                next_call_usd_reserve=next_call_usd_reserve,
            )
            return "TEST_ONLY_INJECTED"
        if auth_class == "REAL_LIVE":
            # REAL_LIVE + fixture flag without test_only → refuse
            if auth.get("test_only_injected_transport") is True:
                if allow_network:
                    raise AuthError("test-only injected must never permit network")
                _validate_shared_ceilings(auth, actual_head=actual_head, cli_run_id=cli_run_id, requested_model=requested_model)
                if not skip_disk_hash_verify:
                    verify_application_baseline(str(auth.get("application_baseline") or ""))
                    verify_corpus_archive_sha(str(auth.get("corpus_sha256") or ""))
                    verify_scoring_hashes(auth)
                _budget_gate(
                    auth,
                    calls_used=calls_used,
                    tokens_used=tokens_used,
                    usd_used=usd_used,
                    next_call_token_reserve=next_call_token_reserve,
                    next_call_usd_reserve=next_call_usd_reserve,
                )
                return "TEST_ONLY_INJECTED"
            raise AuthError("LIVE refused: REAL_LIVE cannot run under fixture transport without test_only_injected_transport")
        raise AuthError(f"LIVE refused: unknown authorization_class {auth_class}")

    # --- real LIVE path ---
    if auth_class != "REAL_LIVE":
        raise AuthError("LIVE refused: authorization_class must be REAL_LIVE")
    if auth.get("owner_go") is not True:
        raise AuthError("LIVE refused: owner_go != true")
    if auth.get("live_authorization") not in ALLOWED_STATUS:
        raise AuthError("LIVE refused: live_authorization not OPEN/AUTHORIZED")
    if auth.get("fixture_credentials_for_live") is True:
        raise AuthError("FIXTURE credentials must never authorize LIVE")
    if auth.get("test_only_injected_transport") is True:
        raise AuthError("LIVE refused: test_only_injected_transport cannot open real network LIVE")
    if not allow_network:
        raise AuthError("LIVE refused: network not enabled in this offline package")

    _validate_shared_ceilings(auth, actual_head=actual_head, cli_run_id=cli_run_id, requested_model=requested_model)
    if not skip_disk_hash_verify:
        verify_application_baseline(str(auth.get("application_baseline") or ""))
        verify_corpus_archive_sha(str(auth.get("corpus_sha256") or ""))
        verify_scoring_hashes(auth)

    run_id = str(auth.get("run_id"))
    if existing_live_run_ids and run_id in existing_live_run_ids:
        raise AuthError("LIVE refused: existing LIVE run_id cannot be reused")

    _budget_gate(
        auth,
        calls_used=calls_used,
        tokens_used=tokens_used,
        usd_used=usd_used,
        next_call_token_reserve=next_call_token_reserve,
        next_call_usd_reserve=next_call_usd_reserve,
    )
    return "REAL_LIVE"


def _validate_shared_ceilings(
    auth: dict[str, Any],
    *,
    actual_head: str,
    cli_run_id: str | None,
    requested_model: str | None,
) -> None:
    if auth.get("experiment_id") != "LIVE-PILOT-05":
        raise AuthError("LIVE refused: experiment_id mismatch")
    if auth.get("expected_commit") != actual_head:
        raise AuthError("LIVE refused: exact HEAD mismatch")

    run_id = auth.get("run_id")
    if not isinstance(run_id, str) or not SAFE_RUN_ID.fullmatch(run_id):
        raise AuthError("LIVE refused: invalid run_id")
    if cli_run_id is not None and cli_run_id != run_id:
        raise AuthError("LIVE refused: CLI run_id must equal authorized run_id")

    exp_dt = parse_expiry(auth.get("expires_at"))
    if exp_dt <= datetime.now(timezone.utc):
        raise AuthError("LIVE refused: authorization expired")

    models = auth.get("authorized_models")
    if not isinstance(models, list) or not models or not set(models).issubset(MODEL_ALLOW):
        raise AuthError("LIVE refused: authorized model allow-list invalid")
    if requested_model is not None and requested_model not in set(models):
        raise AuthError("LIVE refused: requested model not authorized")

    if auth.get("evaluation_criteria_frozen") is not True:
        raise AuthError("LIVE refused: evaluation criteria not frozen")
    if auth.get("synthetic_data_only") is not True:
        raise AuthError("LIVE refused: synthetic_data_only required")

    # retries: explicit int 0 only
    _require_exact_int(auth, "retries", expected=0)

    budget = _require_finite_positive_number(auth, "budget_usd_max")
    max_tokens = _require_exact_int(auth, "max_total_tokens")
    max_calls = _require_exact_int(auth, "max_calls")
    if max_tokens <= 0 or max_calls <= 0:
        raise AuthError("LIVE refused: ceilings must be finite positive")
    if max_calls > PROPOSED_MAX_CALLS or max_tokens > PROPOSED_MAX_TOKENS or budget > PROPOSED_MAX_USD:
        raise AuthError("LIVE refused: ceilings exceed proposed LP05 upper limits")


def _budget_gate(
    auth: dict[str, Any],
    *,
    calls_used: int,
    tokens_used: int,
    usd_used: float,
    next_call_token_reserve: int,
    next_call_usd_reserve: float,
) -> None:
    max_calls = int(auth["max_calls"])
    max_tokens = int(auth["max_total_tokens"])
    budget = float(auth["budget_usd_max"])
    if calls_used + 1 > max_calls:
        raise AuthError("LIVE refused: call ceiling would be exceeded")
    if tokens_used + next_call_token_reserve > max_tokens:
        raise AuthError("LIVE refused: token ceiling would be exceeded")
    if usd_used + next_call_usd_reserve > budget:
        raise AuthError("LIVE refused: budget would be exceeded")


def compute_scoring_hashes() -> dict[str, str]:
    rubric = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "SCORING_RUBRIC.json"
    criteria = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "EVALUATION_CRITERIA.md"
    return {
        "scoring_rubric_sha256": _sha256_file(rubric),
        "evaluation_criteria_sha256": _sha256_file(criteria),
    }


def write_hashes_sidecar() -> Path:
    out = pkg_root() / "offline" / "VERIFIED_HASHES.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "application_baseline_checkout": verify_application_baseline(EXPECTED_APP_BASELINE),
        "corpus_archive_sha256": verify_corpus_archive_sha(EXPECTED_CORPUS_ARCHIVE_SHA),
        **compute_scoring_hashes(),
    }
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out
