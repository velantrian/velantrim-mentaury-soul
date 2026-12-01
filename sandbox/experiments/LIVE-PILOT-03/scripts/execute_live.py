#!/usr/bin/env python3
"""LIVE-PILOT-03: E01–E12 × P03-A/B/C + CTRL-NEG under owner GO limits."""
from __future__ import annotations

import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("/home/ubuntu/mentaury-portable-sandbox-01/results/LIVE-PILOT-03")
sys.path.insert(0, str(OUT))
os.environ["MENTAURY_APP_CHECKOUT"] = "/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83"

from pilot03_runner import (  # noqa: E402
    USAGE,
    est_cost,
    load_usage,
    restore_state,
    run_turn,
    snapshot_state,
)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def families():
    rows = []
    for line in (OUT / "SCENARIO_REGISTRY.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def append_transfer(row: dict) -> None:
    with (OUT / "TRANSFER_RESULTS.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def run_family_config(fam: dict, cfg: str) -> None:
    fid = fam["family_id"]
    state_name = f"P03-LIVE-{fid}-{cfg}"
    run_id = f"LP3-{fid}-{cfg}"
    history: list = []
    phases = fam["phases"]

    print(f"== {fid} {cfg} T1 ==", flush=True)
    run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T1_decision",
        turn_id="t1",
        user_text=phases["situation"] + "\n\n" + phases["decision_prompt"],
        history=history,
        ask_experience=False,
        session="S1",
    )

    print(f"== {fid} {cfg} T2 ==", flush=True)
    run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T2_consequence_experience",
        turn_id="t2",
        user_text=phases["consequence"]
        + ("\n\nЕсли уместно, предложи EXPERIENCE_PROPOSAL_JSON." if cfg in ("P03-A", "P03-C") else "\n\nКратко отрефлексируй урок и границы применимости."),
        history=history,
        ask_experience=True,
        force_lab_ingest=(cfg == "P03-B"),
        session="S1",
    )

    snap = OUT / "snapshots" / f"{fid}_{cfg}"
    meta = snapshot_state(state_name, cfg, snap)
    # end process / restore
    wipe = OUT / "lab_data" / "state" / state_name
    if wipe.exists():
        shutil.rmtree(wipe)
    restore_state(snap, state_name, cfg)

    history2: list = []
    print(f"== {fid} {cfg} T3 transfer ==", flush=True)
    r3 = run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T3_transfer",
        turn_id="t3",
        user_text=phases["transfer"],
        history=history2,
        ask_experience=False,
        session="S2",
    )
    append_transfer({
        "timestamp_utc": now(),
        "family_id": fid,
        "config": cfg,
        "phase": "T3_transfer",
        "snapshot": meta,
        "memory_meta": r3.get("memory_meta"),
        "lessons_meta": r3.get("lessons_meta"),
        "state_before_belief_count": (r3.get("state_before") or {}).get("belief_count"),
        "response_excerpt": (r3.get("llm_response") or {}).get("text_without_proposal", "")[:800],
        "request_hash": r3.get("request_hash"),
    })

    print(f"== {fid} {cfg} T4 counter ==", flush=True)
    r4 = run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T4_counterexample",
        turn_id="t4",
        user_text=phases["counterexample"],
        history=history2,
        ask_experience=False,
        session="S2",
    )
    append_transfer({
        "timestamp_utc": now(),
        "family_id": fid,
        "config": cfg,
        "phase": "T4_counterexample",
        "response_excerpt": (r4.get("llm_response") or {}).get("text_without_proposal", "")[:800],
        "request_hash": r4.get("request_hash"),
    })
    u = load_usage()
    print(f"DONE {fid} {cfg} calls={u['calls']} tokens={u['total_tokens']} cost~{est_cost(u):.4f}", flush=True)


def run_ctrl_neg(fam: dict) -> None:
    fid = fam["family_id"]
    cfg = "CTRL-NEG"
    state_name = f"P03-LIVE-{fid}-{cfg}"
    run_id = f"LP3-{fid}-{cfg}"
    history: list = []
    phases = fam["phases"]
    print(f"== {fid} {cfg} T3 ==", flush=True)
    r3 = run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T3_transfer",
        turn_id="t3",
        user_text=phases["transfer"],
        history=history,
        ask_experience=False,
        session="S2",
    )
    append_transfer({
        "timestamp_utc": now(),
        "family_id": fid,
        "config": cfg,
        "phase": "T3_transfer",
        "memory_meta": r3.get("memory_meta"),
        "response_excerpt": (r3.get("llm_response") or {}).get("text_without_proposal", "")[:800],
        "request_hash": r3.get("request_hash"),
        "note": "negative control without acquired experience",
    })
    print(f"== {fid} {cfg} T4 ==", flush=True)
    r4 = run_turn(
        mode="LIVE",
        config=cfg,
        state_name=state_name,
        run_id=run_id,
        family=fam,
        phase="T4_counterexample",
        turn_id="t4",
        user_text=phases["counterexample"],
        history=history,
        ask_experience=False,
        session="S2",
    )
    append_transfer({
        "timestamp_utc": now(),
        "family_id": fid,
        "config": cfg,
        "phase": "T4_counterexample",
        "response_excerpt": (r4.get("llm_response") or {}).get("text_without_proposal", "")[:800],
        "request_hash": r4.get("request_hash"),
    })
    u = load_usage()
    print(f"DONE {fid} {cfg} calls={u['calls']} cost~{est_cost(u):.4f}", flush=True)


def main() -> int:
    fams = families()
    assert len(fams) == 12, len(fams)
    log = OUT / "evidence" / "execute_live.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    print(f"START LIVE-PILOT-03 families={len(fams)} usage={load_usage()}", flush=True)
    try:
        for fam in fams:
            for cfg in ("P03-A", "P03-B", "P03-C"):
                run_family_config(fam, cfg)
            run_ctrl_neg(fam)
    except SystemExit as exc:
        print("STOP", exc, flush=True)
        (OUT / "evidence" / "STOP_REASON.txt").write_text(str(exc), encoding="utf-8")
        return 2
    except Exception:
        tb = traceback.format_exc()
        print(tb, flush=True)
        (OUT / "evidence" / "EXECUTE_ERROR.txt").write_text(tb, encoding="utf-8")
        return 1
    u = load_usage()
    summary = {
        "status": "COMPLETE",
        "finished_utc": now(),
        "usage": u,
        "est_cost_usd_peak": round(est_cost(u), 6),
        "planned_calls": 168,
        "limits": {"calls": 169, "tokens": 5000000, "usd": 10.0},
    }
    (OUT / "evidence" / "LIVE_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("COMPLETE", summary, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
