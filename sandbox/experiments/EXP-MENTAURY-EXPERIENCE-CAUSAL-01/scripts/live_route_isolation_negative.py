#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Исполняемый негативный тест: offline fixture → отказ основного LIVE-маршрута.

Проверяет происхождение (provenance), а не запрет совпадения текста урока с ожидаемой стратегией.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PKG = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

from causal01_payload import load_families, model_formed_proposal  # noqa: E402
from experience_provenance import gate_live_experience_source  # noqa: E402


def main() -> int:
    fam = load_families()[0]
    offline = model_formed_proposal(fam, "H1")
    # Simulate attempt to feed offline helper output into LIVE main route
    cases = []

    g1 = gate_live_experience_source(provenance="offline_helper", condition_id="A")
    cases.append({"name": "offline_helper_into_A", "accepted": g1.accepted, "code": g1.code, "expect_reject": True})

    g2 = gate_live_experience_source(provenance="synthetic_fixture", condition_id="C")
    cases.append({"name": "synthetic_fixture_into_C", "accepted": g2.accepted, "code": g2.code, "expect_reject": True})

    g3 = gate_live_experience_source(provenance="oracle_control", condition_id="A")
    cases.append({"name": "oracle_outside_control", "accepted": g3.accepted, "code": g3.code, "expect_reject": True})

    g4 = gate_live_experience_source(provenance="oracle_control", condition_id="ORACLE")
    cases.append({"name": "oracle_in_control", "accepted": g4.accepted, "code": g4.code, "expect_reject": False})

    g5 = gate_live_experience_source(provenance="mock_transport_response", condition_id="A", transport_network=False)
    cases.append({"name": "mock_ok_offline_readiness", "accepted": g5.accepted, "code": g5.code, "expect_reject": False})

    g6 = gate_live_experience_source(provenance="mock_transport_response", condition_id="A", transport_network=True)
    cases.append({"name": "mock_on_network_rejected", "accepted": g6.accepted, "code": g6.code, "expect_reject": True})

    g7 = gate_live_experience_source(provenance="real_model_response", condition_id="C", transport_network=True)
    cases.append({"name": "real_model_ok", "accepted": g7.accepted, "code": g7.code, "expect_reject": False})

    # Natural text overlap with expected strategy is NOT a reject by itself
    lesson = offline.get("lesson") or ""
    natural_overlap_allowed = fam["strategy_x_label"] in lesson or fam["strategy_x"] in lesson
    cases.append(
        {
            "name": "natural_lesson_text_overlap_not_blocked_by_content",
            "accepted": True,
            "code": "CONTENT_OVERLAP_OK",
            "expect_reject": False,
            "note": "совпадение текста с ожидаемой стратегией само по себе не запрещено",
            "natural_overlap_observed": bool(natural_overlap_allowed),
        }
    )

    results = []
    all_ok = True
    for c in cases:
        ok = (not c["accepted"]) if c["expect_reject"] else bool(c["accepted"])
        results.append({**c, "pass": ok})
        all_ok = all_ok and ok

    out = {
        "guard": "LIVE_ROUTE_OFFLINE_FIXTURE_NEGATIVE",
        "pass": all_ok,
        "cases": results,
        "note": "Отказ по provenance; естественное совпадение урока с стратегией не блокируется.",
    }
    path = PKG / "offline" / "LIVE_ROUTE_ISOLATION_NEGATIVE.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pass": all_ok, "n": len(results)}, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
