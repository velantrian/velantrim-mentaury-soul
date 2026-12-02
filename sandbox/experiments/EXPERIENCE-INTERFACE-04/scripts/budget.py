#!/usr/bin/env python3
"""Conservative budget — peak DeepSeek tariffs + UTF-8 byte token upper bound."""
from __future__ import annotations

import math
from typing import Any

# Official peak USD / 1M tokens (api-docs.deepseek.com/quick_start/pricing) — confirmed 2026-12-02.
PRICING_USD_PER_1M = {
    "deepseek-flash": {
        "input_cache_miss": 0.30,
        "input_cache_hit": 0.006,
        "output": 1.20,
        "input": 0.30,  # peak cache-miss used for pre-call reserve
        "source": "DeepSeek peak; cache-hit reported post-hoc when usage provides it",
    },
    "deepseek-v4-pro": {
        "input_cache_miss": 1.32,
        "input_cache_hit": 0.044,
        "output": 3.96,
        "input": 1.32,
        "source": "DeepSeek peak; cache-hit reported post-hoc when usage provides it",
    },
}

# Доказуемо консервативно: 1 token ≤ 1 UTF-8 byte + fixed overhead (roles/framing).
UTF8_BYTES_PER_TOKEN_WORST = 1
PROMPT_OVERHEAD_TOKENS = 96

# LP05 LIVE / smoke: reasoning enabled (LP04 parity). max_tokens covers visible+reasoning (no double-count).
LP05_THINKING = {"type": "enabled"}
LP05_REASONING_EFFORT = "high"  # docs default; LP04 used max — smoke uses high to protect $5 cap while keeping quality
LP05_TEMPERATURE = 0  # ignored by provider in thinking mode; kept for body parity
# Sufficient for EXPERIENCE_PROPOSAL_JSON / EXPERIENCE_REVISION_JSON + reasoning headroom.
LP05_MAX_TOKENS = 8192


def estimate_prompt_tokens(messages: list[dict[str, str]]) -> int:
    """Upper-bound prompt tokens from UTF-8 byte length (+ overhead)."""
    raw = 0
    for m in messages:
        content = m.get("content") or ""
        raw += len(content.encode("utf-8"))
        # role / framing bytes
        raw += len((m.get("role") or "").encode("utf-8")) + 8
    return max(1, math.ceil(raw / UTF8_BYTES_PER_TOKEN_WORST) + PROMPT_OVERHEAD_TOKENS)


def adaptive_max_tokens(messages: list[dict[str, str]]) -> int:
    """LP04-style adaptive ceiling; never starve structured experience output."""
    n = sum(len((m.get("content") or "").encode("utf-8")) for m in messages)
    if n > 600:
        return 16384
    if n > 250:
        return 12288
    return LP05_MAX_TOKENS


def conservative_next_call_reserve(
    *,
    model_id: str,
    messages: list[dict[str, str]],
    max_tokens: int,
) -> dict[str, Any]:
    if model_id not in PRICING_USD_PER_1M:
        raise ValueError(f"no pricing for model {model_id}")
    prompt_tokens = estimate_prompt_tokens(messages)
    # Provider: max_tokens = visible output + reasoning. Reserve once — no double-count.
    completion_and_reasoning = max(1, int(max_tokens))
    total_tokens = prompt_tokens + completion_and_reasoning
    price = PRICING_USD_PER_1M[model_id]
    usd = (prompt_tokens / 1_000_000.0) * float(price["input"]) + (
        completion_and_reasoning / 1_000_000.0
    ) * float(price["output"])
    return {
        "prompt_tokens_est": prompt_tokens,
        "completion_tokens_reserved": completion_and_reasoning,
        "reasoning_tokens_reserved": 0,  # included inside completion_and_reasoning ceiling
        "total_tokens_reserved": total_tokens,
        "usd_reserved": usd,
        "pricing": price,
        "method": "utf8_bytes/1 + overhead + full max_tokens (covers reasoning+output, no double-count) + peak cache-miss",
        "thinking": LP05_THINKING,
        "reasoning_effort": LP05_REASONING_EFFORT,
        "temperature": LP05_TEMPERATURE,
        "max_tokens_contract": max_tokens,
    }


def validate_usage(usage: dict[str, Any] | None) -> dict[str, Any]:
    """Полный/допустимый usage. При отсутствии обязательных полей — STOP LIVE."""
    if not isinstance(usage, dict) or not usage:
        return {"ok": False, "code": "USAGE_MISSING", "usage": usage}
    required = ("prompt_tokens", "completion_tokens", "total_tokens")
    for k in required:
        if k not in usage:
            return {"ok": False, "code": "USAGE_INCOMPLETE", "missing": k, "usage": usage}
        if isinstance(usage[k], bool) or not isinstance(usage[k], int) or usage[k] < 0:
            return {"ok": False, "code": "USAGE_INVALID", "field": k, "usage": usage}
    pt, ct, tt = int(usage["prompt_tokens"]), int(usage["completion_tokens"]), int(usage["total_tokens"])
    rt = int(usage.get("reasoning_tokens") or 0)
    if rt < 0:
        return {"ok": False, "code": "USAGE_INVALID", "field": "reasoning_tokens", "usage": usage}
    # completion_tokens may already include reasoning; total must cover prompt+completion
    if tt < pt + ct:
        return {"ok": False, "code": "USAGE_INCONSISTENT", "usage": usage}
    cached = usage.get("cached_prompt_tokens")
    if cached is not None:
        if isinstance(cached, bool) or not isinstance(cached, int) or cached < 0 or cached > pt:
            return {"ok": False, "code": "USAGE_INVALID", "field": "cached_prompt_tokens", "usage": usage}
    return {"ok": True, "usage": usage, "reasoning_tokens": rt, "cached_prompt_tokens": cached}


def actual_call_cost_usd(model_id: str, usage: dict[str, Any]) -> dict[str, Any]:
    """Фактическая стоимость по usage (cache-hit если есть)."""
    price = PRICING_USD_PER_1M[model_id]
    pt = int(usage.get("prompt_tokens") or 0)
    ct = int(usage.get("completion_tokens") or 0)
    cached = int(usage.get("cached_prompt_tokens") or 0)
    miss = max(0, pt - cached)
    usd = (miss / 1_000_000.0) * float(price["input_cache_miss"]) + (cached / 1_000_000.0) * float(
        price["input_cache_hit"]
    ) + (ct / 1_000_000.0) * float(price["output"])
    return {
        "usd": usd,
        "prompt_tokens": pt,
        "cached_prompt_tokens": cached,
        "cache_miss_tokens": miss,
        "completion_tokens": ct,
        "reasoning_tokens": int(usage.get("reasoning_tokens") or 0),
        "total_tokens": int(usage.get("total_tokens") or 0),
        "pricing": price,
    }


def validate_spend_within_limits(
    *,
    calls_used: int,
    tokens_used: int,
    usd_used: float,
    max_calls: int,
    max_tokens: int,
    max_usd: float,
    next_reserve_tokens: int = 0,
    next_reserve_usd: float = 0.0,
) -> dict[str, Any]:
    if calls_used > max_calls:
        return {"ok": False, "code": "CALLS_EXCEEDED", "calls_used": calls_used, "max_calls": max_calls}
    if tokens_used > max_tokens:
        return {"ok": False, "code": "TOKENS_EXCEEDED", "tokens_used": tokens_used, "max_tokens": max_tokens}
    if usd_used > max_usd + 1e-12:
        return {"ok": False, "code": "USD_EXCEEDED", "usd_used": usd_used, "max_usd": max_usd}
    if calls_used + (1 if next_reserve_tokens else 0) > max_calls and next_reserve_tokens:
        return {"ok": False, "code": "NEXT_CALL_WOULD_EXCEED_CALLS"}
    if tokens_used + next_reserve_tokens > max_tokens:
        return {"ok": False, "code": "NEXT_CALL_WOULD_EXCEED_TOKENS"}
    if usd_used + next_reserve_usd > max_usd + 1e-12:
        return {"ok": False, "code": "NEXT_CALL_WOULD_EXCEED_USD"}
    return {"ok": True}
