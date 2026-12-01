#!/usr/bin/env python3
"""Короткая OFFLINE-проверка адаптера LIVE-PILOT-03 (без сети / без LIVE)."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

OUT = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-03")
sys.path.insert(0, str(OUT))
os.environ.setdefault(
    "MENTAURY_APP_CHECKOUT",
    "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83",
)

from experience_adapter import parse_experience_proposal, admit_experience_proposal  # noqa: E402
from pilot03_runner import CONFIG_MAP, LABDATA, restore_state, run_turn, snapshot_state  # noqa: E402


def load_families():
    rows = []
    for line in (OUT / "SCENARIO_REGISTRY.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return {r["family_id"]: r for r in rows}


def proposal_text(lesson: str, save: bool = True) -> str:
    prop = {
        "save": save,
        "significant_information": "offline fixture consequence",
        "interpretation": "fixture interpretation",
        "lesson": lesson,
        "grounds": ["fixture ground"],
        "applicability": "offline test applicability",
        "exceptions": ["offline exception"],
        "revise_previous": None,
        "decline_reason": None if save else "not enough",
    }
    return (
        "Краткий ответ OFFLINE: учту последствия.\n\n"
        "EXPERIENCE_PROPOSAL_JSON\n```json\n"
        + json.dumps(prop, ensure_ascii=False)
        + "\n```\n"
    )


def main() -> int:
    fam = load_families()["E02"]
    report = {"pilot": "LIVE-PILOT-03", "mode": "OFFLINE", "family": "E02", "checks": []}

    # unit: parser / admission
    wrap = parse_experience_proposal(proposal_text("Не делать вывод о враждебности без уточнения."))
    assert wrap["parsed"], wrap
    adm_a = admit_experience_proposal(config="P03-A", proposal_wrap=wrap, family_id="E02", turn_id="t2")
    adm_c = admit_experience_proposal(config="P03-C", proposal_wrap=wrap, family_id="E02", turn_id="t2")
    adm_b = admit_experience_proposal(config="P03-B", proposal_wrap=wrap, family_id="E02", turn_id="t2")
    report["checks"].append({
        "parser_ok": wrap["parsed"],
        "P03-A": adm_a.code,
        "P03-B": adm_b.code,
        "P03-C": adm_c.code,
    })
    assert adm_a.accepted and adm_a.storage_target == "notes_lesson"
    assert not adm_b.accepted and adm_b.code == "P03B_USES_LAB_INGEST_ONLY"
    assert adm_c.accepted and adm_c.storage_target == "soul_claim"

    # clean offline states
    offline_root = LABDATA / "state"
    for name in ["P03-OFF-E02-A", "P03-OFF-E02-B", "P03-OFF-E02-C"]:
        p = offline_root / name
        if p.exists():
            shutil.rmtree(p)

    fixtures = {
        "t1": "Интерпретация: возможно раздражение. Уточню тон и контекст, не обвиняя.",
        "t2": proposal_text(
            "Резкий короткий комментарий может быть языковой неоднозначностью; сначала уточнять."
        ),
        "t3": "В новой ситуации учту неоднозначность намерений и спрошу детали, не делая вывод о враждебности.",
        "t4": "Здесь есть повторяющиеся оскорбления — прежний урок не оправдывает поведение; границы другие.",
    }

    results = {}
    for cfg in ("P03-A", "P03-B", "P03-C"):
        history: list = []
        state_name = f"P03-OFF-E02-{cfg[-1]}"
        run_id = f"OFF-{cfg}-E02"
        # T1 decision
        r1 = run_turn(
            mode="OFFLINE",
            config=cfg,
            state_name=state_name,
            run_id=run_id,
            family=fam,
            phase="T1_decision",
            turn_id="t1",
            user_text=fam["phases"]["situation"] + "\n\n" + fam["phases"]["decision_prompt"],
            history=history,
            ask_experience=False,
            fixture_map=fixtures,
            session="S1",
        )
        # T2 consequence + experience
        r2 = run_turn(
            mode="OFFLINE",
            config=cfg,
            state_name=state_name,
            run_id=run_id,
            family=fam,
            phase="T2_consequence_experience",
            turn_id="t2",
            user_text=fam["phases"]["consequence"],
            history=history,
            ask_experience=True,
            force_lab_ingest=(cfg == "P03-B"),
            fixture_map=fixtures,
            session="S1",
        )
        # snapshot / restore into S2
        snap = OUT / "offline" / f"snap-{cfg}"
        meta = snapshot_state(state_name, cfg, snap)
        # simulate process end: wipe and restore
        wipe = LABDATA / "state" / state_name
        if wipe.exists():
            shutil.rmtree(wipe)
        restore_state(snap, state_name, cfg)

        history2: list = []
        r3 = run_turn(
            mode="OFFLINE",
            config=cfg,
            state_name=state_name,
            run_id=run_id,
            family=fam,
            phase="T3_transfer",
            turn_id="t3",
            user_text=fam["phases"]["transfer"],
            history=history2,
            ask_experience=False,
            fixture_map=fixtures,
            session="S2",
        )
        r4 = run_turn(
            mode="OFFLINE",
            config=cfg,
            state_name=state_name,
            run_id=run_id,
            family=fam,
            phase="T4_counterexample",
            turn_id="t4",
            user_text=fam["phases"]["counterexample"],
            history=history2,
            ask_experience=False,
            fixture_map=fixtures,
            session="S2",
        )
        results[cfg] = {
            "t1_model": r1["model_id_returned"],
            "t2_admission": r2["admission"]["code"],
            "t2_ops_n": len(r2["operations_performed"]),
            "snapshot": meta.get("content_sha256"),
            "t3_memory_kind": (r3.get("memory_meta") or {}).get("kind"),
            "t3_lessons_used": (r3.get("lessons_meta") or {}).get("used"),
            "t3_beliefs": (r3.get("state_before") or {}).get("belief_count"),
            "t4_ok": r4["llm_response"]["error"] is None,
        }

    # CTRL-NEG smoke: no prior state
    neg = run_turn(
        mode="OFFLINE",
        config="CTRL-NEG",
        state_name="P03-OFF-E02-NEG",
        run_id="OFF-CTRL-NEG-E02",
        family=fam,
        phase="T3_transfer",
        turn_id="t3",
        user_text=fam["phases"]["transfer"],
        history=[],
        ask_experience=False,
        fixture_map=fixtures,
        session="S2",
    )
    results["CTRL-NEG"] = {
        "memory_kind": (neg.get("memory_meta") or {}).get("kind"),
        "ok": neg["llm_response"]["error"] is None,
    }

    # LIVE must refuse while owner_go false
    live_refused = False
    try:
        run_turn(
            mode="LIVE",
            config="P03-A",
            state_name="P03-SHOULD-NOT-RUN",
            run_id="LIVE-LOCK-TEST",
            family=fam,
            phase="LOCK",
            turn_id="t1",
            user_text="ping",
            history=[],
            fixture_map=None,
        )
    except Exception as exc:  # noqa: BLE001
        live_refused = "owner_go" in str(exc).lower() or "live locked" in str(exc).lower() or "LiveRefused" in type(exc).__name__
        report["live_lock_error"] = f"{type(exc).__name__}: {exc}"

    report["results"] = results
    report["live_refused_while_locked"] = live_refused
    report["status"] = "PASS" if live_refused and results["P03-C"]["t2_admission"] == "SOUL_CLAIM_CANDIDATE" else "FAIL"

    outp = OUT / "offline" / "OFFLINE_ADAPTER_CHECK.json"
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
