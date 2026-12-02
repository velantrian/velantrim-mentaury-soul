#!/usr/bin/env python3
"""Conservative budget — peak DeepSeek tariffs (docs 2026-09+) + chars/1 upper bound."""
from __future__ import annotations

import math
from typing import Any

# Official peak USD / 1M tokens (api-docs.deepseek.com/quick_start/pricing) — reconfirm before Owner GO.
PRICING_USD_PER_1M = {
    "deepseek-flash": {"input": 0.30, "output": 1.20, "source": "DeepSeek peak cache-miss / peak output"},
    "deepseek-v4-pro": {"input": 1.32, "output": 3.96, "source": "DeepSeek peak cache-miss / peak output"},
}

# Доказуемо консервативно: ≤1 token на символ (хуже UTF-8/кириллицы, чем chars/2).
CHARS_PER_TOKEN_WORST = 1

# LP05 contract: thinking disabled offline/synthetic; LIVE body фиксирует это явно.
LP05_THINKING = {"type": "disabled"}
LP05_TEMPERATURE = 0
# Headroom for EXPERIENCE_PROPOSAL_JSON / EXPERIENCE_REVISION_JSON (structured fences).
LP05_MAX_TOKENS = 2048


def estimate_prompt_tokens(messages: list[dict[str, str]]) -> int:
    chars = sum(len(m.get("content") or "") for m in messages)
    return max(1, math.ceil(chars / CHARS_PER_TOKEN_WORST) + 64)


def conservative_next_call_reserve(
    *,
    model_id: str,
    messages: list[dict[str, str]],
    max_tokens: int,
) -> dict[str, Any]:
    if model_id not in PRICING_USD_PER_1M:
        raise ValueError(f"no pricing for model {model_id}")
    prompt_tokens = estimate_prompt_tokens(messages)
    completion_tokens = max(1, int(max_tokens))
    # thinking disabled → no separate reasoning reserve; if thinking enabled later, add full max as reasoning ceiling
    reasoning_reserved = 0
    total_tokens = prompt_tokens + completion_tokens + reasoning_reserved
    price = PRICING_USD_PER_1M[model_id]
    usd = (prompt_tokens / 1_000_000.0) * float(price["input"]) + (
        (completion_tokens + reasoning_reserved) / 1_000_000.0
    ) * float(price["output"])
    return {
        "prompt_tokens_est": prompt_tokens,
        "completion_tokens_reserved": completion_tokens,
        "reasoning_tokens_reserved": reasoning_reserved,
        "total_tokens_reserved": total_tokens,
        "usd_reserved": usd,
        "pricing": price,
        "method": "conservative_chars/1 + full max_tokens + peak tariff; thinking=disabled → no double-count",
        "thinking": LP05_THINKING,
        "temperature": LP05_TEMPERATURE,
        "max_tokens_contract": LP05_MAX_TOKENS,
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
    # reasoning tokens if present — не двойной счёт: total должен покрывать сумму
    rt = int(usage.get("reasoning_tokens") or 0)
    if rt < 0:
        return {"ok": False, "code": "USAGE_INVALID", "field": "reasoning_tokens", "usage": usage}
    if tt < pt + ct:
        return {"ok": False, "code": "USAGE_INCONSISTENT", "usage": usage}
    return {"ok": True, "usage": usage, "reasoning_tokens": rt}
