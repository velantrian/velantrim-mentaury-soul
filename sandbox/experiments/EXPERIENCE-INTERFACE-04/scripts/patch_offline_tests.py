#!/usr/bin/env python3
"""Targeted offline tests for LP05 final patch (UTF-8 bytes + reasoning + spend)."""
from __future__ import annotations

import json
import traceback
from pathlib import Path

from budget import (
    LP05_REASONING_EFFORT,
    LP05_THINKING,
    actual_call_cost_usd,
    adaptive_max_tokens,
    conservative_next_call_reserve,
    estimate_prompt_tokens,
    validate_spend_within_limits,
    validate_usage,
)
from paths import offline_dir, pkg_root
from transport import LIVE_BODY_DEFAULTS, NetworkLiveTransport, TransportRequest


def _rec(tid: str, fn):
    try:
        return {"id": tid, "status": "PASS", "observed": fn()}
    except Exception as exc:  # noqa: BLE001
        return {"id": tid, "status": "FAIL", "observed": {"error": str(exc), "trace": traceback.format_exc()[-1500:]}}


def main() -> int:
    results = []

    def t_utf8():
        ascii_msgs = [{"role": "user", "content": "hello"}]
        cyr_msgs = [{"role": "user", "content": "привет"}]
        a = estimate_prompt_tokens(ascii_msgs)
        c = estimate_prompt_tokens(cyr_msgs)
        # Cyrillic UTF-8 is multi-byte → estimate must be ≥ ascii for same char count path
        assert c >= a
        # bytes-based: "привет" = 12 bytes + role overhead
        assert c > 12
        return {"ascii": a, "cyrillic": c}

    results.append(_rec("P_utf8_bytes_estimate", t_utf8))

    def t_thinking_body():
        assert LIVE_BODY_DEFAULTS["thinking"] == LP05_THINKING == {"type": "enabled"}
        assert LIVE_BODY_DEFAULTS["reasoning_effort"] == LP05_REASONING_EFFORT
        captured = {}

        def fake(url, headers, body, timeout):
            captured["body"] = json.loads(body.decode("utf-8"))
            payload = {
                "id": "x",
                "model": "deepseek-flash",
                "choices": [{"message": {"content": "ok", "reasoning_content": "r"}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                    "prompt_tokens_details": {"cached_tokens": 2},
                    "completion_tokens_details": {"reasoning_tokens": 3},
                },
            }
            return 200, json.dumps(payload).encode()

        t = NetworkLiveTransport(
            allow_network=False,
            http_transport=fake,
            api_key="sk-offline-synthetic-patch-abcdefghijklmnopqrst",
        )
        res = t.complete(
            TransportRequest(model_id="deepseek-flash", messages=[{"role": "user", "content": "x"}], call_index=1, max_tokens=8192)
        )
        assert captured["body"]["thinking"] == {"type": "enabled"}
        assert captured["body"]["reasoning_effort"] == LP05_REASONING_EFFORT
        assert res.usage.get("reasoning_tokens") == 3
        assert res.usage.get("cached_prompt_tokens") == 2
        assert res.finish_reason == "stop"
        return {"body_keys": sorted(captured["body"].keys()), "usage": res.usage}

    results.append(_rec("P_thinking_enabled_body_and_usage", t_thinking_body))

    def t_spend():
        usage = {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150, "cached_prompt_tokens": 20, "reasoning_tokens": 10}
        assert validate_usage(usage)["ok"]
        cost = actual_call_cost_usd("deepseek-flash", usage)
        assert cost["usd"] > 0
        assert cost["cache_miss_tokens"] == 80
        ok = validate_spend_within_limits(calls_used=1, tokens_used=150, usd_used=cost["usd"], max_calls=24, max_tokens=1_000_000, max_usd=5.0)
        assert ok["ok"]
        bad = validate_spend_within_limits(calls_used=25, tokens_used=0, usd_used=0, max_calls=24, max_tokens=1_000_000, max_usd=5.0)
        assert not bad["ok"]
        r = conservative_next_call_reserve(
            model_id="deepseek-v4-pro",
            messages=[{"role": "user", "content": "x" * 100}],
            max_tokens=8192,
        )
        # reasoning not double-counted beyond max_tokens
        assert r["reasoning_tokens_reserved"] == 0
        assert r["completion_tokens_reserved"] == 8192
        assert r["thinking"] == {"type": "enabled"}
        assert adaptive_max_tokens([{"role": "user", "content": "short"}]) >= 8192
        return {"cost": cost, "reserve_method": r["method"]}

    results.append(_rec("P_spend_and_no_double_count", t_spend))

    def t_model_finish_gate():
        assert validate_usage({"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 1})["ok"] is False
        assert validate_usage(None)["ok"] is False
        return {"gates": True}

    results.append(_rec("P_usage_model_gates", t_model_finish_gate))

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    out = {"passed": passed, "failed": failed, "total": len(results), "results": results, "external_api_calls": 0}
    offline_dir().mkdir(parents=True, exist_ok=True)
    (offline_dir() / "PATCH_OFFLINE_TESTS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    (pkg_root() / "PATCH_OFFLINE_TESTS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"passed": passed, "failed": failed}, indent=2))
    for r in results:
        print(r["status"], r["id"])
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
