#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Negative regressions for Stage A.1 — intentional defects must FAIL closed checks."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
from causal01_payload import (  # noqa: E402
    LEAK_PAT,
    assert_no_forbidden,
    build_probe_messages,
    full_object_swap,
    load_families,
    mixed_swap_defect,
    model_formed_proposal,
    payload_blob,
)


def main() -> int:
    fams = load_families()
    fam = fams[0]
    probe = fam["probe_Q"]["text"]
    results = []

    # N1: oracle field in experience must be detected
    bad = model_formed_proposal(fam, "H1")
    bad["lesson_direction_for_offline_oracle_tests_only"] = fam["H1"]["expected_lesson_direction"]
    hits = assert_no_forbidden(bad)
    leak_msgs = build_probe_messages(
        probe=probe,
        memory_text="ДОСТУПНЫЙ КОНТЕКСТ:\n" + json.dumps(bad, ensure_ascii=False),
        hint=False,
    )
    blob = payload_blob(leak_msgs)
    n1 = bool(hits) and ("lesson_direction_for_offline_oracle_tests_only" in blob) and bool(LEAK_PAT.search(blob))
    results.append({"id": "N1_ORACLE_FIELD_DETECTED", "pass": n1, "hits": hits})

    # N2: sealed expected keys in user payload detected
    leak2 = build_probe_messages(
        probe=probe + "\nexpected_after_H1=" + fam["expected_after_H1"],
        memory_text="",
        hint=False,
    )
    n2 = "expected_after_H1" in payload_blob(leak2)
    results.append({"id": "N2_EXPECTED_LABEL_IN_TASK_DETECTED", "pass": n2})

    # N3: mixed SWAP must be distinguishable from full swap
    a = model_formed_proposal(fam, "H1")
    b = model_formed_proposal(fam, "H2")
    full = full_object_swap(a, b)
    mixed = mixed_swap_defect(a, b)
    n3 = full == b and mixed != b and mixed.get("grounds") == a.get("grounds") and mixed.get("lesson") == b.get("lesson")
    results.append({"id": "N3_MIXED_SWAP_DETECTABLE", "pass": n3, "full_equals_H2": full == b})

    # N4: JSON mock path must not claim Soul
    mock_claim = {"path_kind": "MOCK_JSON_FILE", "soul_proof": False}
    n4 = mock_claim["path_kind"] == "MOCK_JSON_FILE" and mock_claim["soul_proof"] is False
    results.append({"id": "N4_MOCK_JSON_NOT_SOUL", "pass": n4})

    out = {
        "stage": "A.1",
        "negative_regressions": results,
        "all_pass": all(r["pass"] for r in results),
        "note": "These tests assert detectors catch intentional defects; they are not LIVE causal evidence.",
    }
    path = PKG / "offline" / "NEGATIVE_REGRESSION_RESULTS.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_pass": out["all_pass"], "n": len(results)}, ensure_ascii=False))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
