#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAUSAL-01 — experimental LIVE activation point (REM-04). NOT a universal authorization mechanism and NOT part of the core.

A network-capable transport may be used by the experiment runner ONLY through this module:
  * `activate(owner_go_path, run_pin=…)` — validates a filled Owner GO against the PINNED run and returns an `AuthorizedTransport`;
  * `offline_provider_stand(http_stub)` — provider-shaped transport for local tests: it REQUIRES an injected HTTP callable and can
    never reach the network.
`StageBRunner` refuses any other network-class transport (a bare `NetworkLiveTransport(allow_network=True)` is NOT an authorization).

Known limit (declared): `owner_signature` is checked for presence/shape only — cryptographic verification of the Owner's identity is
outside this experimental layer; the file is bound to the pinned run (application baseline, rubric/criteria/corpus hashes, run id,
model, limits, validity window) so that a GO for another run, a stale GO or a tampered GO is refused BEFORE any send.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCRIPTS = Path(__file__).resolve().parent
PKG = SCRIPTS.parent
REPO = PKG.parents[2]
sys.path.insert(0, str(REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"))

from transport import NetworkLiveTransport, TransportRequest, TransportResult  # noqa: E402
from budget import estimate_prompt_tokens  # noqa: E402

REQUIRED_FIELDS = ("owner_go_id", "owner_signature", "issued_at", "expires_at", "application_baseline", "corpus_archive_sha256",
                   "scoring_rubric_sha256", "evaluation_criteria_sha256", "run_id", "model_id", "max_calls", "max_tokens", "max_usd",
                   "retries", "allow_network", "authorization_status")
# What the hashes in an Owner GO are BOUND to (explicit definitions for this experimental activation point)
PIN_FILES = {"scoring_rubric_sha256": "FROZEN_SCORING_RUBRIC.md", "evaluation_criteria_sha256": "CAUSAL_CONTRASTS.md"}


class AuthorizationRefused(RuntimeError):
    def __init__(self, codes: list[str]) -> None:
        super().__init__(",".join(codes))
        self.codes = codes


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def corpus_sha256() -> str:
    h = hashlib.sha256()
    for p in sorted((PKG / "histories").glob("*.json")):
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def compute_run_pin(*, run_id: str, model_id: str = "deepseek-flash", application_baseline: str = "a8c41f83697fb281c051012260319b921cf2bde8") -> dict[str, Any]:
    pin = {"run_id": run_id, "model_id": model_id, "application_baseline": application_baseline, "corpus_archive_sha256": corpus_sha256()}
    for k, f in PIN_FILES.items():
        pin[k] = _sha_file(PKG / f)
    return pin


def _parse_ts(v: Any) -> datetime | None:
    try:
        return datetime.strptime(str(v), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def validate_owner_go(go: Any, run_pin: dict[str, Any], now: datetime | None = None) -> list[str]:
    now = now or datetime.now(timezone.utc)
    if not isinstance(go, dict) or not go:
        return ["OWNER_GO_MISSING_OR_NOT_AN_OBJECT"]
    codes: list[str] = []
    for f in REQUIRED_FIELDS:
        if go.get(f) in (None, ""):
            codes.append(f"OWNER_GO_FIELD_MISSING:{f}")
    if codes:
        return codes
    if go["authorization_status"] != "OPEN":
        codes.append("OWNER_GO_NOT_OPEN")
    if go["allow_network"] is not True:
        codes.append("OWNER_GO_ALLOW_NETWORK_NOT_TRUE")
    sig = str(go["owner_signature"])
    if len(sig) < 16 or re.search(r"TEMPLATE|TEST|PLACEHOLDER|FIXTURE", sig, re.I):
        codes.append("OWNER_SIGNATURE_PLACEHOLDER_OR_TOO_SHORT")
    for k in ("run_id", "model_id", "application_baseline", "corpus_archive_sha256", "scoring_rubric_sha256", "evaluation_criteria_sha256"):
        if go.get(k) != run_pin.get(k):
            codes.append(f"OWNER_GO_PIN_MISMATCH:{k}")
    for k in ("max_calls", "max_tokens"):
        if isinstance(go[k], bool) or not isinstance(go[k], int) or go[k] <= 0:
            codes.append(f"OWNER_GO_LIMIT_INVALID:{k}")
    if isinstance(go["max_usd"], bool) or not isinstance(go["max_usd"], (int, float)) or go["max_usd"] <= 0:
        codes.append("OWNER_GO_LIMIT_INVALID:max_usd")
    if go["retries"] != 0:
        codes.append("OWNER_GO_RETRIES_NOT_ZERO")
    issued, expires = _parse_ts(go["issued_at"]), _parse_ts(go["expires_at"])
    if not issued or not expires:
        codes.append("OWNER_GO_TIMESTAMP_UNPARSEABLE")
    else:
        if now < issued:
            codes.append("OWNER_GO_NOT_YET_VALID")
        if now >= expires:
            codes.append("OWNER_GO_EXPIRED")
    return codes


class AuthorizedTransport:
    """Network-class transport that can only be obtained through `activate` / `offline_provider_stand`.

    P0-02: the validated Owner GO is bound to what is ACTUALLY executed. (1) `bind_run` (called by the runner at construction) refuses a
    runner whose run_id / model differ from the GO and derives the effective limits as min(GO, explicitly passed) — omitted limits never
    weaken the GO and a softer explicit limit is refused; (2) `complete` re-validates the GO and enforces run_id, model, call count and the
    token reserve of EVERY request itself (defence in depth, independent of the runner's own guard)."""

    name = "authorized_network_live"
    network = True

    def __init__(self, inner: NetworkLiveTransport, *, go: dict[str, Any] | None, run_pin: dict[str, Any], stand: bool, now_fn: Callable[[], datetime]) -> None:
        self._inner, self.go, self.run_pin, self.stand, self._now = inner, go, run_pin, stand, now_fn
        self.sent = inner.sent
        self.authorized = True
        self.calls_made = 0
        self.tokens_used = 0

    def bind_run(self, *, run_id: str, model_id: str, limits: dict[str, Any] | None) -> dict[str, Any]:
        if self.stand:
            return dict(limits or {})
        go, codes = self.go, []
        if run_id != go["run_id"]:
            codes.append("OWNER_GO_RUN_ID_MISMATCH_WITH_RUNNER")
        if model_id != go["model_id"]:
            codes.append("OWNER_GO_MODEL_MISMATCH_WITH_RUNNER")
        eff: dict[str, Any] = {"max_calls": go["max_calls"], "max_tokens": go["max_tokens"], "max_usd": float(go["max_usd"]), "retries": 0}
        lim = dict(limits or {})
        for k in ("max_calls", "max_tokens", "max_usd"):
            if k in lim:
                v = lim[k]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
                    codes.append(f"LIMIT_INVALID:{k}")
                elif v > eff[k]:
                    codes.append(f"LIMIT_SOFTER_THAN_OWNER_GO:{k}")  # a softer limit than the GO is never allowed
                else:
                    eff[k] = v  # a STRICTER limit is allowed
        if lim.get("retries", 0) != 0:
            codes.append("LIMIT_SOFTER_THAN_OWNER_GO:retries")
        if lim.get("fail_closed_on_length") is False:
            codes.append("LIMIT_SOFTER_THAN_OWNER_GO:fail_closed_on_length")
        for k, v in lim.items():
            if k not in eff:
                eff[k] = v
        if codes:
            raise AuthorizationRefused(codes)
        return eff

    def complete(self, request: TransportRequest) -> TransportResult:
        if not self.stand:
            go = self.go
            codes = validate_owner_go(go, self.run_pin, self._now())
            if request.model_id != go["model_id"]:
                codes.append("OWNER_GO_MODEL_MISMATCH_REQUEST")
            if (request.meta or {}).get("run_id") != go["run_id"]:
                codes.append("OWNER_GO_RUN_ID_MISMATCH_REQUEST")
            if self.calls_made + 1 > go["max_calls"]:
                codes.append("OWNER_GO_MAX_CALLS_EXHAUSTED")
            if self.tokens_used + estimate_prompt_tokens(request.messages) + int(request.max_tokens) > go["max_tokens"]:
                codes.append("OWNER_GO_TOKEN_RESERVE_INSUFFICIENT")
            if codes:
                raise AuthorizationRefused(codes)
            self.calls_made += 1  # counted at send time: a failing call still consumes the allowance
        res = self._inner.complete(request)
        if not self.stand and isinstance(getattr(res, "usage", None), dict):
            self.tokens_used += int(res.usage.get("total_tokens") or 0)
        return res


def activate(owner_go_path: Path | str | None, *, run_pin: dict[str, Any], api_key: str | None = None,
             http_transport: Callable | None = None, now: datetime | None = None, timeout: float = 60.0) -> tuple[AuthorizedTransport, dict[str, Any]]:
    """The ONLY entry to a real-network transport. Refuses (before anything is built or sent) unless the Owner GO is present,
    intact, OPEN and bound to the pinned run. Returns (transport, SpendGuard limits taken from the Owner GO)."""
    if not owner_go_path or not Path(owner_go_path).is_file():
        raise AuthorizationRefused(["OWNER_GO_ABSENT"])
    try:
        go = json.loads(Path(owner_go_path).read_text(encoding="utf-8"))
    except (ValueError, OSError):
        raise AuthorizationRefused(["OWNER_GO_UNREADABLE_OR_CORRUPT"])
    codes = validate_owner_go(go, run_pin, now)
    if codes:
        raise AuthorizationRefused(codes)
    inner = NetworkLiveTransport(allow_network=True, api_key=api_key, http_transport=http_transport, timeout=timeout,
                                 allow_synthetic_offline_key=http_transport is not None)
    limits = {"max_calls": go["max_calls"], "max_tokens": go["max_tokens"], "max_usd": float(go["max_usd"]), "retries": 0}
    return AuthorizedTransport(inner, go=go, run_pin=run_pin, stand=False, now_fn=lambda: datetime.now(timezone.utc)), limits


def offline_provider_stand(http_stub: Callable) -> AuthorizedTransport:
    """Provider-shaped transport for LOCAL tests. An injected HTTP callable is mandatory; this path can never open a socket."""
    if not callable(http_stub):
        raise AuthorizationRefused(["OFFLINE_STAND_REQUIRES_INJECTED_HTTP"])
    inner = NetworkLiveTransport(allow_network=False, api_key="sk-offline-synthetic-0000000000000000", http_transport=http_stub,
                                 allow_synthetic_offline_key=True)
    return AuthorizedTransport(inner, go=None, run_pin={}, stand=True, now_fn=lambda: datetime.now(timezone.utc))


# ------------------------------------------------------------------------------------------------------------ self-test
def _good_go(pin: dict[str, Any], now: datetime) -> dict[str, Any]:
    return {"owner_go_id": "GO-LOCAL-SPY-1", "owner_signature": "sig-0123456789abcdef0123456789", "issued_at": (now.replace(microsecond=0)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": "2099-01-01T00:00:00Z", "authorization_status": "OPEN", "allow_network": True, "retries": 0,
            "max_calls": 10, "max_tokens": 100000, "max_usd": 1.0, **pin}


def selftest() -> dict[str, Any]:
    """Local transport spy (NO network): every refusal must happen with 0 HTTP calls; the valid case reaches the SPY only."""
    import tempfile
    now = datetime.now(timezone.utc)
    pin = compute_run_pin(run_id="SELFTEST-RUN")
    spy = {"calls": 0}

    def http(url, headers, body, timeout):
        spy["calls"] += 1
        return 200, json.dumps({"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}).encode()

    def attempt(label: str, path: Path | None, run_pin: dict[str, Any] = pin) -> dict[str, Any]:
        before = spy["calls"]
        try:
            t, _ = activate(path, run_pin=run_pin, api_key="sk-offline-synthetic-0000000000000000", http_transport=http, now=now)
            t.complete(TransportRequest(model_id="deepseek-flash", messages=[{"role": "user", "content": "x"}], call_index=1, max_tokens=8, meta={"run_id": "SELFTEST-RUN"}))
            return {"label": label, "refused": False, "http_calls": spy["calls"] - before}
        except AuthorizationRefused as exc:
            return {"label": label, "refused": True, "codes": exc.codes[:3], "http_calls": spy["calls"] - before}

    d = Path(tempfile.mkdtemp(prefix="go-"))

    def write(name: str, obj: Any, raw: str | None = None) -> Path:
        p = d / name
        p.write_text(raw if raw is not None else json.dumps(obj))
        return p
    good = _good_go(pin, now)
    cases = [
        attempt("absent", None),
        attempt("path_does_not_exist", d / "nope.json"),
        attempt("corrupt_json", write("c.json", None, raw="{not json")),
        attempt("template_closed", write("t.json", {**good, "authorization_status": "CLOSED"})),
        attempt("signature_placeholder", write("s.json", {**good, "owner_signature": "TEMPLATE"})),
        attempt("other_run_id", write("r.json", {**good, "run_id": "OTHER-RUN"})),
        attempt("rubric_hash_mismatch", write("h.json", {**good, "scoring_rubric_sha256": "0" * 64})),
        attempt("corpus_hash_mismatch", write("k.json", {**good, "corpus_archive_sha256": "0" * 64})),
        attempt("other_app_baseline", write("a.json", {**good, "application_baseline": "0" * 40})),
        attempt("expired", write("e.json", {**good, "expires_at": "2000-01-01T00:00:00Z"})),
        attempt("retries_nonzero", write("n.json", {**good, "retries": 1})),
        attempt("missing_field", write("m.json", {k: v for k, v in good.items() if k != "max_usd"})),
    ]
    ok = attempt("valid_go_reaches_spy_only", write("ok.json", good))
    # P0-02: the GO is bound to the ACTUAL request (run_id, model, call allowance, token reserve) — refusals leave the spy untouched
    before = spy["calls"]
    t2, lim2 = activate(write("b.json", {**good, "max_calls": 1, "max_tokens": 50000}), run_pin=pin, api_key="sk-offline-synthetic-0000000000000000", http_transport=http, now=now)
    msgs = [{"role": "user", "content": "x"}]
    binding = {}
    for name, kw in (("foreign_run_in_request", dict(model_id="deepseek-flash", meta={"run_id": "OTHER"})), ("foreign_model_in_request", dict(model_id="other-model", meta={"run_id": "SELFTEST-RUN"})),
                     ("token_reserve_too_small", dict(model_id="deepseek-flash", meta={"run_id": "SELFTEST-RUN"}, max_tokens=60000))):
        try:
            t2.complete(TransportRequest(messages=msgs, call_index=1, **{"max_tokens": 8, **kw}))
            binding[name] = "SENT"
        except RuntimeError as exc:
            binding[name] = "REFUSED:" + ",".join(getattr(exc, "codes", [])[:1])
    t2.complete(TransportRequest(model_id="deepseek-flash", messages=msgs, call_index=1, max_tokens=8, meta={"run_id": "SELFTEST-RUN"}))
    try:
        t2.complete(TransportRequest(model_id="deepseek-flash", messages=msgs, call_index=2, max_tokens=8, meta={"run_id": "SELFTEST-RUN"}))
        binding["second_call_beyond_max_calls_1"] = "SENT"
    except RuntimeError as exc:
        binding["second_call_beyond_max_calls_1"] = "REFUSED:" + ",".join(getattr(exc, "codes", [])[:1])
    binding["http_calls"] = spy["calls"] - before
    binding_ok = all(v.startswith("REFUSED") for k, v in binding.items() if k != "http_calls") and binding["http_calls"] == 1
    # the bare flag is not an authorization: the experiment runner refuses a raw network-class transport
    flag = {"label": "bare_allow_network_flag_in_runner"}
    try:
        import stage_b_runner as SB
        SB.StageBRunner(Path(tempfile.mkdtemp(prefix="go-r-")), transport=NetworkLiveTransport(allow_network=True, api_key="sk-offline-synthetic-0000000000000000",
                                                                                               http_transport=http, allow_synthetic_offline_key=True))
        flag["refused"] = False
    except RuntimeError as exc:  # AuthorizationRefused (class identity differs when this file runs as __main__)
        flag.update({"refused": hasattr(exc, "codes"), "codes": list(getattr(exc, "codes", [str(exc)]))[:2]})
    flag["http_calls"] = spy["calls"] - sum(c["http_calls"] for c in cases) - ok["http_calls"] - binding["http_calls"]
    all_pass = binding_ok and all(c["refused"] and c["http_calls"] == 0 for c in cases) and (not ok["refused"]) and ok["http_calls"] == 1 and flag["refused"] and flag["http_calls"] == 0
    return {"all_pass": all_pass, "refusal_cases": cases, "valid_case": ok, "run_binding": binding, "bare_flag": flag, "total_spy_calls": spy["calls"],
            "declared_limit": "owner_signature is checked for presence/shape only (no cryptographic identity verification in this layer)"}


if __name__ == "__main__":
    r = selftest()
    print(json.dumps(r, ensure_ascii=False, indent=2))
    sys.exit(0 if r["all_pass"] else 1)
