#!/usr/bin/env python3
"""Conservative next-call budget from actual request + max completion + published tariffs."""
from __future__ import annotations

import math
from typing import Any

# Public-docs peak tariffs (USD per 1M tokens) — reconfirm before Owner GO.
# Source pattern: LP04 MODEL_PARAMS / DeepSeek published pricing (docs only).
PRICING_USD_PER_1M = {
    "deepseek-flash": {"input": 0.30, "output": 1.20},
    "deepseek-v4-pro": {"input": 1.00, "output": 4.00},
}

# Conservative chars→tokens: 1 token ≈ 2 chars worst-case for Cyrillic-heavy text.
CHARS_PER_TOKEN_WORST = 2


def estimate_prompt_tokens(messages: list[dict[str, str]]) -> int:
    chars = sum(len(m.get("content") or "") for m in messages)
    # +64 overhead for roles/format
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
    # reserve full authorized completion ceiling for this call
    completion_tokens = max(1, int(max_tokens))
    total_tokens = prompt_tokens + completion_tokens
    price = PRICING_USD_PER_1M[model_id]
    usd = (prompt_tokens / 1_000_000.0) * float(price["input"]) + (
        completion_tokens / 1_000_000.0
    ) * float(price["output"])
    return {
        "prompt_tokens_est": prompt_tokens,
        "completion_tokens_reserved": completion_tokens,
        "total_tokens_reserved": total_tokens,
        "usd_reserved": usd,
        "pricing": price,
        "method": "conservative_chars/2 + full max_tokens + peak tariff",
    }
