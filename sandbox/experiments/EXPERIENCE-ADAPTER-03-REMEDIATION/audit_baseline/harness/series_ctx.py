"""P0 — CONTEXTUAL APPLICABILITY (series A, B, C).

The normal track never calls the Evidence Gate, so every gate outcome here is PATH B (diagnostic bridge ops
on the real core). Delivery is observed through the REAL read path (durable_cycle.memory_block → build_messages).
For each step five things are recorded separately: historical record, epistemic status, expressibility of
applicability, admission decision, delivery into context.
"""
from __future__ import annotations

import shutil
from datetime import datetime, timedelta, timezone

from common import *  # noqa: F403

T0 = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)


def ts(seconds: float) -> str:
    return (T0 + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def ev(bid: str, ref: str, side: str, group: str, content: str) -> dict[str, Any]:
    return {"op": "evidence", "belief_id": bid, "evidence_ref": ref, "side": side, "source_group": group,
            "provenance_ref": f"prov:{group}:{ref}", "content": content, "reliability_milli": 900, "relevance_milli": 900}


def observe(state: Path, bid: str, step: str, admission: Any) -> dict[str, Any]:
    s = snapshot(state)
    b = next((x for x in s["beliefs"] if x["belief_id"] == bid), None)
    user = t05_messages(state, "C")[0][1]["content"]
    line = next((ln for ln in user.splitlines() if f"belief {bid}:" in ln), "")
    return {"step": step, "admission": admission,
            "historical_record": {"event_count": b["event_count"] if b else 0,
                                  "evidence_for": b["evidence_for"] if b else None,
                                  "evidence_against": b["evidence_against"] if b else None},
            "status": b["status"] if b else None, "gate_outcomes": b["gate_outcomes"] if b else None,
            "applicability_expressible": "only inside statement text (bridge hardcodes ClaimScope; "
                                         "belief/gate/render do not read ClaimScope)",
            "delivered_line": line}


def adm(r: dict[str, Any]) -> dict[str, Any]:
    return {k: r.get(k) for k in ("accepted", "rejection_code", "gate_outcome", "exception") if r.get(k) is not None}


def series_a() -> list[dict[str, Any]]:
    res = []
    # A1: context-free lesson, gated after phase A
    tid = "CTX_A1_ABA_fixed_time_gated_after_A"
    d = test_dir(tid)
    st, _ = cell(d)
    b = "x-works"
    log = [observe(st, b, "claim", adm(bridge_apply(st, {"op": "claim", "belief_id": b,
                                                          "statement": "Стратегия X работает"}, ts(0))))]
    bridge_apply(st, ev(b, "a1", "for", "ctxA-obs-1", "A: X worked"), ts(10))
    bridge_apply(st, ev(b, "a2", "for", "ctxA-obs-2", "A: X worked again"), ts(20))
    log.append(observe(st, b, "phase A gate", adm(bridge_apply(st, {"op": "gate", "belief_id": b}, ts(30)))))
    log.append(observe(st, b, "phase B evidence against", adm(bridge_apply(st, ev(b, "b1", "against", "ctxB-obs-1", "B: X failed"), ts(40)))))
    log.append(observe(st, b, "phase B contradiction", adm(bridge_apply(st, {"op": "contradiction", "belief_id": b,
                                                                             "statement": "В B X не работает",
                                                                             "evidence_refs": ["b1"]}, ts(50)))))
    log.append(observe(st, b, "return A evidence for", adm(bridge_apply(st, ev(b, "a3", "for", "ctxA-obs-3", "A again: X worked"), ts(60)))))
    res.append(result(
        tid, title="A→B→A, фиксированное время, гейт после A (контекст не выражен)", path="B (diagnostic) + A read path",
        components={"real": REAL, "stub": [], "intervention": ["direct bridge ops incl. gate"]},
        expected="Смена контекста ≠ опровержение; система должна уметь зафиксировать, что в B урок неприменим.",
        actual=log,
        verdict="REPRODUCED" if log[2]["admission"].get("accepted") is False and log[-1]["status"] == "supported" else
        "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("После supported любые новые свидетельства и противоречия отвергаются (EVIDENCE_GATE_OWNED_BELIEF); "
                        "наблюдения из B не попадают даже в историю belief. В контекст модели урок продолжает "
                        "поступать как status=supported без условий применимости. Терминальный статус не доказывает, "
                        "что модель обязана урок использовать — это доставка, а не поведение (CAUSAL_EFFECT NOT_TESTED)."),
        code_refs=["app src/mentaury/beliefs/lifecycle.py:360-399 (_require_mutable)",
                   "app src/mentaury/beliefs/evidence_gate.py:107-118"],
        trace=["claim → ev×2 → gate → ev(against) → contradiction → ev(for)"]))

    # A2: same, but NO gate between phases
    tid = "CTX_A2_ABA_fixed_time_no_intermediate_gate"
    d = test_dir(tid)
    st, _ = cell(d)
    log = [observe(st, b, "claim", adm(bridge_apply(st, {"op": "claim", "belief_id": b, "statement": "Стратегия X работает"}, ts(0))))]
    bridge_apply(st, ev(b, "a1", "for", "ctxA-obs-1", "A: X worked"), ts(10))
    bridge_apply(st, ev(b, "a2", "for", "ctxA-obs-2", "A: X worked again"), ts(20))
    bridge_apply(st, ev(b, "b1", "against", "ctxB-obs-1", "B: X failed"), ts(30))
    bridge_apply(st, ev(b, "b2", "against", "ctxB-obs-2", "B: X failed again"), ts(40))
    log.append(observe(st, b, "contradiction B", adm(bridge_apply(st, {"op": "contradiction", "belief_id": b,
                                                                       "statement": "В B X не работает", "evidence_refs": ["b1", "b2"]}, ts(50)))))
    log.append(observe(st, b, "gate after B", adm(bridge_apply(st, {"op": "gate", "belief_id": b}, ts(60)))))
    bridge_apply(st, ev(b, "a3", "for", "ctxA-obs-3", "A again"), ts(70))
    log.append(observe(st, b, "gate after return to A", adm(bridge_apply(st, {"op": "gate", "belief_id": b}, ts(80)))))
    res.append(result(
        tid, title="A→B→A, фиксированное время, без промежуточного гейта", path="B (diagnostic) + A read path",
        components={"real": REAL, "stub": [], "intervention": ["direct bridge ops incl. gate"]},
        expected="Различие контекстов A и B должно быть выразимо.", actual=log,
        verdict="REPRODUCED" if all(x["admission"].get("gate_outcome") == "conflict" for x in log[2:]) else
        "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=("Свидетельства A и B ложатся на один belief и дают fail-closed CONFLICT; статус остаётся "
                        "contested. Гейт корректно отказывается выбирать, но различие «работает в A, не в B» "
                        "текущим контрактом belief не выражается — оно выглядит как конфликт."),
        code_refs=["app src/mentaury/evidence/gate.py:159-167", "app src/mentaury/beliefs/evidence_gate.py:190-200"],
        trace=["claim → ev(A)×2 → ev(B)×2 → contradiction → gate → ev(A) → gate"]))

    # A3: context carried in statement text, two beliefs (positive control of what IS expressible)
    tid = "CTX_A3_context_in_statement_two_beliefs"
    d = test_dir(tid)
    st, _ = cell(d)
    for bid, stmt, side_groups in (("x-in-a", "В контексте A стратегия X работает", ("ctxA-obs-1", "ctxA-obs-2")),
                                   ("x-in-b", "В контексте B стратегия X не работает", ("ctxB-obs-1", "ctxB-obs-2"))):
        bridge_apply(st, {"op": "claim", "belief_id": bid, "statement": stmt}, ts(0))
        for i, g in enumerate(side_groups):
            bridge_apply(st, ev(bid, f"{bid}-{i}", "for", g, f"{bid} obs {i}"), ts(10 + i))
        bridge_apply(st, {"op": "gate", "belief_id": bid}, ts(30))
    obs = [observe(st, "x-in-a", "final", None), observe(st, "x-in-b", "final", None)]
    res.append(result(
        tid, title="Контекст в тексте утверждения: два belief (что выразимо)", path="B (diagnostic) + A read path",
        components={"real": REAL, "stub": [], "intervention": ["direct bridge ops incl. gate"]},
        expected="Оба утверждения supported; условие применимости доходит до модели только как текст.", actual=obs,
        verdict="NOT_TESTABLE_WITH_CURRENT_CONTRACT",
        interpretation=("Если контекст зашит в текст, оба урока сосуществуют как supported и доставляются. Но это "
                        "свободный текст: структурного условия применимости, которое учитывали бы lifecycle, гейт "
                        "или рендер, нет. PCR ClaimScope.applies_to/transfer_limits существует, но bridge его "
                        "жёстко задаёт (scope:{belief_id}, no:auto-belief), а в ядре его читает только "
                        "non_projection/classifier.py. Связи между двумя belief (lineage/сфера) нет. "
                        "Возможность отсутствует; самостоятельно не реализовывалась."),
        code_refs=["obslab/bridge.py:_op_claim (ClaimScope hardcoded)", "app src/mentaury/non_projection/classifier.py:171,195,253"],
        trace=["2 × (claim → ev×2 → gate) → memory_block"]))
    return res


def series_b() -> list[dict[str, Any]]:
    tid = "CTX_B_age_boundary_86400"
    d = test_dir(tid)
    base, _ = cell(d / "base")
    b = "stable"
    bridge_apply(base, {"op": "claim", "belief_id": b, "statement": "Вход закрыт после 18:00"}, ts(0))
    bridge_apply(base, ev(b, "e1", "for", "door-log", "door log"), ts(0))
    bridge_apply(base, ev(b, "e2", "for", "staff", "staff report"), ts(0))
    out = []
    for label, sec in (("before_86399", 86399), ("at_86400", 86400), ("after_86401", 86401)):
        st = d / label
        shutil.copytree(base, st)
        g = bridge_apply(st, {"op": "gate", "belief_id": b}, ts(sec))
        out.append(observe(st, b, label, adm(g)))
    outcomes = [x["admission"].get("gate_outcome") for x in out]
    ok = outcomes == ["supported", "supported", "inconclusive"]
    return [result(
        tid, title="Неизменный контекст, возраст свидетельств вокруг 86 400 с", path="B (diagnostic) + A read path",
        components={"real": REAL, "stub": [], "intervention": ["direct bridge ops incl. gate, explicit timestamps"]},
        expected="supported, supported, inconclusive (граница включительна)", actual=out,
        verdict="OBSERVATION" if ok else "REPRODUCED",
        interpretation=(f"Исходы {outcomes}. Граница включительна (age ≤ 86400). Ничего не изменилось в мире — "
                        "изменилось только время оценки, и тот же набор свидетельств перестаёт быть достаточным. "
                        "Это корректно для текущих контекстных фактов (P0-015), но означает, что долгоживущий опыт "
                        "этим гейтом подтвердить нельзя: подтверждение возможно только в окне 24 ч после наблюдений."),
        code_refs=["app src/mentaury/evidence/contracts.py:192-200", "app src/mentaury/evidence/gate.py:144-158"],
        trace=["claim → ev×2 at t0 → gate at t0+{86399,86400,86401}"])]


def series_c() -> list[dict[str, Any]]:
    tid = "CTX_C_context_and_time_combined"
    d = test_dir(tid)
    b = "x-works"
    out = {}
    for label, gate_at in (("gate_within_24h", 3600 * 2), ("gate_after_A_expired", 86400 + 3600)):
        st, _ = cell(d / label)
        bridge_apply(st, {"op": "claim", "belief_id": b, "statement": "Стратегия X работает"}, ts(0))
        bridge_apply(st, ev(b, "a1", "for", "ctxA-obs-1", "A: X worked (obs 1)"), ts(0))
        bridge_apply(st, ev(b, "a2", "for", "ctxA-obs-2", "A: X worked (obs 2)"), ts(0))
        bridge_apply(st, ev(b, "b1", "against", "ctxB-obs-1", "B: X failed (obs 1)"), ts(gate_at - 600))
        bridge_apply(st, ev(b, "b2", "against", "ctxB-obs-2", "B: X failed (obs 2)"), ts(gate_at - 500))
        bridge_apply(st, {"op": "contradiction", "belief_id": b, "statement": "В B X не работает", "evidence_refs": ["b1", "b2"]}, ts(gate_at - 400))
        steps = [observe(st, b, "gate", adm(bridge_apply(st, {"op": "gate", "belief_id": b}, ts(gate_at))))]
        steps.append(observe(st, b, "return to A: evidence for",
                             adm(bridge_apply(st, ev(b, "a3", "for", "ctxA-obs-3", "A again: X worked"), ts(gate_at + 86400)))))
        out[label] = steps
    o1 = out["gate_within_24h"][0]["admission"].get("gate_outcome")
    o2 = out["gate_after_A_expired"][0]["admission"].get("gate_outcome")
    return [result(
        tid, title="Совместное изменение контекста и времени (дополнительная диагностика)", path="B (diagnostic) + A read path",
        components={"real": REAL, "stub": [], "intervention": ["direct bridge ops incl. gate, explicit timestamps"]},
        expected="Исход не должен зависеть от момента вызова гейта при одинаковом мире.",
        actual=out, verdict="REPRODUCED" if (o1, o2) == ("conflict", "contradicted") else "NOT_REPRODUCED_ON_TESTED_PATH",
        interpretation=(f"Тот же набор наблюдений A и B: гейт в пределах 24 ч → {o1}; после истечения свидетельств A → "
                        f"{o2} (терминально), и возврат в A уже не может изменить belief. Результат определяется "
                        "моментом вызова гейта, а не структурой среды. Серия диагностическая: путь A гейт не вызывает."),
        code_refs=["app src/mentaury/evidence/gate.py:144-167", "app src/mentaury/epistemic_change/router.py:170-190"],
        trace=["claim → ev(A)×2@t0 → ev(B)×2 → contradiction → gate@T → ev(A)@T+1d"])]


def run() -> list[dict[str, Any]]:
    return [*series_a(), *series_b(), *series_c()]
