#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MEI-22 offline regressions: LIVE interface contract repair (NO API).

Проверяет:
  * воспроизведение исходного отказа на сохранённом LIVE prose (не успех);
  * валидные EXPERIENCE_PROPOSAL_JSON / EXPERIENCE_REVISION_JSON;
  * добровольный save=false;
  * некорректные структуры → fail-closed;
  * отсутствие утечки sealed/oracle в acquire/revision prompts;
  * acquire + FIXED_REP + revision на InjectedTransport;
  * snapshot isolation suite целиком offline (0 LIVE calls).
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent


def resolve_live_flash_dir() -> Path | None:
    """Портативный поиск immutable LIVE-артефактов (без жёсткой зависимости от /cursor/stores/...).

    Не выдумывает файлы. FLASH-001 RAW_RESPONSE_UNAVAILABLE сохраняется явно.
    """
    import os

    env = os.environ.get("CAUSAL01_LIVE_FLASH_RUN")
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env))
    candidates.extend(
        [
            PKG / "offline" / "live-flash-run-immutable",
            PKG / "live-flash-run",
            # optional local store mount — used only if present
            Path(
                "/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/docs/"
                "EXP-MENTAURY-EXPERIENCE-CAUSAL-01/live-flash-run"
            ),
        ]
    )
    need = ("TRANSPORT_SENT_REDACTED.json", "FIRST_CALL_DIAGNOSTIC.json", "LIVE_RUN_SUMMARY.json")
    for c in candidates:
        if c.is_dir() and all((c / n).is_file() for n in need):
            return c
    return None


STORE_LIVE = resolve_live_flash_dir()

sys.path.insert(0, str(SCRIPTS))
import ea3_bind  # noqa: E402
import stage_b_runner as SB  # noqa: E402
from causal01_payload import (  # noqa: E402
    EXPERIENCE_PROPOSAL_FORMAT_INSTR,
    EXPERIENCE_REVISION_FORMAT_INSTR,
    LEAK_PAT,
    PROPOSAL_REQUIRED_FIELDS,
    REVISION_ALLOWED_KINDS,
    history_user_prompt,
    proposal_text,
    revision_user_prompt,
)
from transport import InjectedTransport  # noqa: E402


def rec(bid: str, ok: bool, detail: Any = None) -> dict[str, Any]:
    return {"id": bid, "pass": bool(ok), "detail": detail}


def load_live_preserved() -> dict[str, Any] | None:
    if STORE_LIVE is None:
        return None
    transport = json.loads((STORE_LIVE / "TRANSPORT_SENT_REDACTED.json").read_text(encoding="utf-8"))
    diag = json.loads((STORE_LIVE / "FIRST_CALL_DIAGNOSTIC.json").read_text(encoding="utf-8"))
    summary = json.loads((STORE_LIVE / "LIVE_RUN_SUMMARY.json").read_text(encoding="utf-8"))
    return {"transport": transport, "diag": diag, "summary": summary}


def reconstruct_live_prose(preview: str) -> str:
    """Расширение preview до полного prose-тела ТОЛЬКО для offline parse-regression.

    Это НЕ историческое свидетельство успеха и НЕ полный API transcript
    (полный body не сохранялся — только response_preview 200 символов).
    """
    return (
        preview
        + "… [RECONSTRUCTED_FOR_PARSE_REGRESSION_ONLY; not historical success evidence]\n\n"
        "**Основания**\n- путаница вложений при упаковке «на лету»\n"
        "**Применимость**\n- складская комплектация\n"
        "**Ограничения**\n- при жёстком лимите стола пакетный добор может не подойти\n"
    )


def main() -> int:
    rows: list[dict[str, Any]] = []
    preserved = load_live_preserved()
    rows.append(
        rec(
            "HIST00_flash001_raw_status",
            True,
            {
                "raw_response": "RAW_RESPONSE_UNAVAILABLE",
                "artifacts_dir": str(STORE_LIVE) if STORE_LIVE else None,
                "portable_resolution": STORE_LIVE is not None,
            },
        )
    )
    if preserved is None:
        rows.append(
            rec(
                "HIST01_live_not_rewritten_as_success",
                False,
                {"error": "immutable LIVE artifacts not found via portable resolution; not invented"},
            )
        )
        live_user = ""
        preview = ""
    else:
        sent = preserved["transport"]["sent"][0]
        preview = sent["response_preview"]
        live_user = sent["messages"][1]["content"]
        diag = preserved["diag"]
        summary = preserved["summary"]

        # --- A: immutable LIVE history still shows fail-closed, not success ---
        rows.append(
            rec(
                "HIST01_live_not_rewritten_as_success",
                summary.get("run_stopped", {}).get("reason") == "ISOLATION_SUITE_STOPPED"
                and (summary.get("probe_cells") or {}).get("ok", -1) == 0
                and diag.get("response_starts_with_prose_not_EXPERIENCE_PROPOSAL_JSON") is True
                and "EXPERIENCE_PROPOSAL_JSON" not in preview,
                {
                    "run_stopped": summary.get("run_stopped"),
                    "api_calls_real": summary.get("api_calls_real"),
                    "preview_starts": preview[:80],
                    "raw_response": "RAW_RESPONSE_UNAVAILABLE",
                },
            )
        )

        # --- B: reproduce refusal on preserved/reconstructed LIVE prose ---
        # reconstruct_live_prose — ТОЛЬКО parse-regression; не историческое доказательство и не полный RAW.
        prose = reconstruct_live_prose(preview)
        wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(prose)
        rows.append(
            rec(
                "RC01_live_prose_still_not_parsed",
                wrap.get("parsed") is False,
                {"parsed": wrap.get("parsed"), "reason": wrap.get("reason")},
            )
        )

        # Original LIVE user prompt lacked format contract
        rows.append(
            rec(
                "RC02_original_live_prompt_lacked_schema",
                "EXPERIENCE_PROPOSAL_JSON" not in live_user
                and "ФОРМАТ ОТВЕТА" not in live_user
                and "save=false" in live_user,
                {"live_user_len": len(live_user)},
            )
        )

    fams = SB.families_by_id()
    fam = fams["CF01"]
    new_msgs = SB.history_messages(fam, "H1")
    new_user = new_msgs[1]["content"]
    rows.append(
        rec(
            "FIX01_acquire_prompt_has_full_proposal_schema",
            "EXPERIENCE_PROPOSAL_JSON" in new_user
            and all(f'"{k}"' in new_user or k in new_user for k in PROPOSAL_REQUIRED_FIELDS)
            and "boolean" in new_user
            and "save=false" in new_user
            and EXPERIENCE_PROPOSAL_FORMAT_INSTR[:40] in new_user,
            {"has_marker": "EXPERIENCE_PROPOSAL_JSON" in new_user},
        )
    )
    # Observations / MAIN scientific content unchanged (prefix before format block)
    obs_prefix = history_user_prompt(
        family_id=fam["family_id"],
        polarity="H1",
        domain=fam["domain"],
        observation_lines=[f"- {o['text']}" for o in fam["H1"]["observations"]],
    ).split("ФОРМАТ ОТВЕТА")[0]
    live_prefix = live_user  # old prompt was only observations + short ask
    # observations texts must still appear
    rows.append(
        rec(
            "FIX02_observations_unchanged_in_acquire",
            all(o["text"] in new_user for o in fam["H1"]["observations"]) and fam["domain"] in new_user,
            {"domain": fam["domain"]},
        )
    )
    rows.append(
        rec(
            "FIX03_no_oracle_leak_in_acquire_or_revision_format",
            not LEAK_PAT.search(new_user)
            and not LEAK_PAT.search(EXPERIENCE_PROPOSAL_FORMAT_INSTR)
            and not LEAK_PAT.search(EXPERIENCE_REVISION_FORMAT_INSTR)
            and "expected_after_H1" not in new_user
            and "strategy_x" not in new_user,
        )
    )

    # Valid proposal / save=false / invalid
    good = SB.mock_proposal_from_observations(fam, "H1")
    good_text = proposal_text(SB.proposal_core(good))
    good_wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(good_text)
    rows.append(rec("P01_valid_proposal_parses", good_wrap.get("parsed") is True, good_wrap.get("reason")))

    declined = dict(SB.proposal_core(good))
    declined["save"] = False
    declined["decline_reason"] = "недостаточно устойчивых оснований"
    declined["lesson"] = ""
    declined_text = proposal_text(declined)
    d_wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(declined_text)
    rows.append(rec("P02_save_false_parses_as_contract_ok", d_wrap.get("parsed") is True and d_wrap["proposal"]["save"] is False))

    # persist path: save=false → MODEL_DECLINED_SAVE (not technical success rewrite of LIVE)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        runner = SB.StageBRunner(root, run_id="CONTRACT-DECLINE", transport=InjectedTransport())
        # force injected reply to declined
        core = declined
        seq = SB.durable_seq("CF01", "H1", "DECLINE")
        from durable_cycle import cell_state_dir

        state = cell_state_dir(root, run_id=runner.run_id, model="F", config="C", seq_id=seq)
        state.mkdir(parents=True)
        persist = ea3_bind.persist_proposal(
            config="C",
            state=state,
            text=declined_text,
            seq_id="CF01",
            turn_id="proposal",
            user_text="decline test",
            origin="model_proposal",
        )
        rows.append(
            rec(
                "P03_save_false_is_MODEL_DECLINED_SAVE_not_success",
                persist.get("rejection") == "MODEL_DECLINED_SAVE" and not persist.get("persisted"),
                {"rejection": persist.get("rejection"), "persisted": persist.get("persisted")},
            )
        )

    bad_marker_only = "EXPERIENCE_PROPOSAL_JSON\nне json"
    bad_wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(bad_marker_only)
    rows.append(rec("P04_marker_without_fence_fails", bad_wrap.get("parsed") is False, bad_wrap.get("reason")))

    missing_fields = "EXPERIENCE_PROPOSAL_JSON\n```json\n{\"save\": true}\n```\n"
    miss_wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(missing_fields)
    rows.append(rec("P05_missing_fields_fail", miss_wrap.get("parsed") is False, miss_wrap.get("reason")))

    save_str = proposal_text({**SB.proposal_core(good), "save": "true"})  # type: ignore[arg-type]
    # force bad type
    save_str = (
        "EXPERIENCE_PROPOSAL_JSON\n```json\n"
        + json.dumps({**{k: good.get(k) for k in PROPOSAL_REQUIRED_FIELDS}, "save": "true"}, ensure_ascii=False)
        + "\n```\n"
    )
    type_wrap = ea3_bind.ea3_core.legacy.parse_experience_proposal(save_str)
    rows.append(rec("P06_save_string_type_fails", type_wrap.get("parsed") is False, type_wrap.get("reason")))

    # Revision schema in prompt + parse (фактический target_belief_id передаётся в prompt)
    belief_id = "ea2-cf01-proposal"
    rev_prompt = revision_user_prompt(
        proposal_core_obj=SB.proposal_core(good),
        contradicting_evidence=[o["text"] for o in fam["H2"]["observations"][:2]],
        target_belief_id=belief_id,
    )
    rows.append(
        rec(
            "R01_revision_prompt_full_schema",
            "EXPERIENCE_REVISION_JSON" in rev_prompt
            and all(k in rev_prompt for k in REVISION_ALLOWED_KINDS)
            and "target_belief_id" in rev_prompt
            and EXPERIENCE_REVISION_FORMAT_INSTR[:40] in rev_prompt,
        )
    )
    rev_ok_text = SB.revision_text(fam=fam, pol="H1", target_belief_id=belief_id)
    rev_wrap = ea3_bind.ea3_core.legacy.parse_revision_proposal(rev_ok_text)
    rows.append(rec("R02_valid_revision_parses", rev_wrap.get("parsed") is True, rev_wrap.get("reason")))

    rev_bad = "EXPERIENCE_REVISION_JSON\n```json\n{\"kind\":\"nope\",\"target_belief_id\":\"x\",\"grounds\":[]}\n```\n"
    rev_bad_wrap = ea3_bind.ea3_core.legacy.parse_revision_proposal(rev_bad)
    rows.append(rec("R03_invalid_kind_fails", rev_bad_wrap.get("parsed") is False, rev_bad_wrap.get("reason")))

    # Transport paths: acquire, FIXED_REP, revision, isolation — InjectedTransport only
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "wire"
        root.mkdir()
        runner = SB.StageBRunner(root, run_id="CONTRACT-WIRE", transport=InjectedTransport())
        acq = runner.acquire_via_transport(fam, "H1", "C", slot="ACQ")
        rows.append(
            rec(
                "W01_acquire_persists",
                bool(acq["persist"].get("persisted")) and runner.api_calls == 0,
                {"belief": acq["persist"].get("belief_id"), "api": runner.api_calls},
            )
        )
        fr = runner.acquire_fixed_rep_pair(fam, "H1")
        rows.append(
            rec(
                "W02_fixed_rep_shared_hash",
                fr.get("single_transport_call") is True
                and fr["arms"]["A"]["proposal_hash"] == fr["arms"]["C"]["proposal_hash"]
                and runner.api_calls == 0,
                {"origin_id": fr.get("origin_id")},
            )
        )
        # ensure acquire prompt used in FIXED_REP contains schema (via history_messages)
        # already covered by FIX01; wire path used same builder
        rev_cell = {
            "family_id": "CF01",
            "history_polarity": "H1",
            "condition_id": "A_REV",
            "carrier": "text_memory",
            "probe": "Q1",
            "explicit_experience_hint": False,
        }
        rev_out = runner.run_revision_cell(rev_cell)
        rows.append(
            rec(
                "W03_revision_chain_ok",
                rev_out.get("acquire_persisted")
                and rev_out.get("restore_post_ok")
                and rev_out.get("audit_pass")
                and runner.api_calls == 0,
                {"statuses": rev_out.get("statuses"), "api": runner.api_calls},
            )
        )
        iso = runner.run_snapshot_isolation_suite()
        rows.append(
            rec(
                "W04_isolation_offline_pass_zero_live",
                iso.get("pass") is True
                and runner.api_calls == 0
                and (iso.get("foreign_snap") or {}).get("live_api_calls") == 0
                and (iso.get("foreign_snap") or {}).get("transport") == "InjectedTransport",
                {
                    "pass": iso.get("pass"),
                    "api": runner.api_calls,
                    "foreign": iso.get("foreign_snap"),
                    "cases": [{"order": c["order"], "pass": c["pass"]} for c in iso.get("cases") or []],
                },
            )
        )

    # MAIN probe constraints unchanged — build_probe_messages still has no experience schema (correct)
    from causal01_payload import build_probe_messages

    probe = fam["probe_Q"]["text"] if isinstance(fam["probe_Q"], dict) else fam["probe_Q"]
    main = build_probe_messages(probe=probe, memory_text="MEMORY", hint=False)
    rows.append(
        rec(
            "MAIN01_probe_prompt_unchanged_no_experience_schema",
            "EXPERIENCE_PROPOSAL_JSON" not in main[1]["content"]
            and "EXPERIENCE_REVISION_JSON" not in main[1]["content"]
            and "ЗАДАЧА:" in main[1]["content"]
            and probe in main[1]["content"],
        )
    )

    # Prefix of scientific ask still present
    rows.append(
        rec(
            "FIX04_scientific_ask_prefix_preserved",
            "Сформируй предложение приобретённого опыта" in new_user
            and obs_prefix.strip().startswith("ИСТОРИЯ НАБЛЮДЕНИЙ"),
        )
    )

    failed = [r for r in rows if not r["pass"]]
    out = {
        "suite": "MEI-22_LIVE_CONTRACT_REPAIR_OFFLINE",
        "n": len(rows),
        "pass": len(failed) == 0,
        "failed": [r["id"] for r in failed],
        "rows": rows,
        "notes": [
            "Stopped LIVE artifacts treated as IMMUTABLE fail-closed evidence, not success.",
            "Full LIVE response body was never stored; prose reconstruction is parse-regression only.",
            "Isolation engineering path uses InjectedTransport (0 LIVE calls); matrix unchanged.",
        ],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
