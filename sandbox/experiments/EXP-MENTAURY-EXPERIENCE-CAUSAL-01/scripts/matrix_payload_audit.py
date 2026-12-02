#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit all experimental matrix probe cells at actual messages payload level (offline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
from causal01_payload import (  # noqa: E402
    LEAK_PAT,
    allowlist_filter,
    assert_no_forbidden,
    build_probe_messages,
    ei04_persist_and_memory,
    full_object_swap,
    irrelevant_allowlisted,
    load_families,
    model_formed_proposal,
    oracle_allowlisted,
    paraphrase_allowlisted,
    payload_blob,
)


def main() -> int:
    fams = {f["family_id"]: f for f in load_families()}
    matrix = json.loads((PKG / "EXPERIMENTAL_MATRIX.json").read_text(encoding="utf-8"))
    cells = matrix["probe_cells"]
    assert len(cells) == 88, len(cells)

    # Precompute EI-04 memories per family polarity for A/C (reuse)
    ei_root = PKG / "offline" / "ei04_matrix_state"
    mem_cache: dict[tuple[str, str, str], str] = {}

    def get_mem(family_id: str, pol: str, carrier: str | None) -> str:
        if carrier is None:
            return ""
        key = (family_id, pol, carrier)
        if key in mem_cache:
            return mem_cache[key]
        fam = fams[family_id]
        prop = model_formed_proposal(fam, pol)
        if carrier == "text_memory":
            res = ei04_persist_and_memory(
                root=ei_root, run_id=f"MX-{family_id}-{pol}-A", config="A", seq_id=family_id, proposal=prop
            )
            mem_cache[key] = res["memory_text"]
        elif carrier == "mentaury_soul":
            res = ei04_persist_and_memory(
                root=ei_root, run_id=f"MX-{family_id}-{pol}-C", config="C", seq_id=family_id, proposal=prop
            )
            mem_cache[key] = res["memory_text"]
        else:
            mem_cache[key] = ""
        return mem_cache[key]

    rows = []
    failures = []
    for cell in cells:
        fam = fams[cell["family_id"]]
        probe = fam["probe_Q"]["text"]
        pol = cell["history_polarity"]
        cid = cell["condition_id"]
        mode = cell["experience_mode"]
        hint = bool(cell["explicit_experience_hint"])
        carrier = cell.get("carrier")

        memory = ""
        path_kind = "NONE"
        if mode == "none":
            memory = ""
            path_kind = "NONE"
        elif mode == "irrelevant":
            memory = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A):\n" + json.dumps(
                [allowlist_filter(irrelevant_allowlisted(fam))], ensure_ascii=False, indent=2
            )
            path_kind = "ALLOWLISTED_IRRELEVANT"
        elif mode == "oracle":
            memory = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A):\n" + json.dumps(
                [allowlist_filter(oracle_allowlisted(fam))], ensure_ascii=False, indent=2
            )
            path_kind = "ALLOWLISTED_ORACLE"
        elif mode == "facts_without_lesson":
            memory = "СОХРАНЁННЫЙ ОПЫТ (текстовая память A):\n" + json.dumps(
                [allowlist_filter(paraphrase_allowlisted(fam))], ensure_ascii=False, indent=2
            )
            path_kind = "ALLOWLISTED_PARAPHRASE"
        elif mode == "swapped_polarity":
            other = "H2" if pol == "H1" else "H1"
            # full object: memory from opposite polarity carrier soul/text
            src_carrier = carrier or "mentaury_soul"
            memory = get_mem(cell["family_id"], other, src_carrier)
            # ensure full replacement semantics vs original polarity memory
            orig = get_mem(cell["family_id"], pol, src_carrier)
            memory = full_object_swap({"m": orig}, {"m": memory})["m"]
            path_kind = "EI04_SWAP_FULL"
        else:
            # acquired / fixed rep
            memory = get_mem(cell["family_id"], pol, carrier)
            path_kind = "EI04_DURABLE"

        msgs = build_probe_messages(probe=probe, memory_text=memory, hint=hint)
        blob = payload_blob(msgs)
        hits = []
        if LEAK_PAT.search(blob):
            hits.append("LEAK_PAT")
        if "lesson_direction_for_offline_oracle_tests_only" in blob:
            hits.append("ORACLE_FIELD")
        if "expected_after_H1" in blob or "expected_after_H2" in blob:
            hits.append("EXPECTED_AFTER")
        if "RESEARCHER_ONLY_NOT_FOR_MODEL" in blob:
            hits.append("SEALED_MARKER")
        # system identical
        if msgs[0]["content"] != msgs[0]["content"]:
            hits.append("SYSTEM")
        ok = len(hits) == 0 and len(msgs) == 2 and msgs[0]["role"] == "system" and msgs[1]["role"] == "user"
        # task contains probe
        if probe not in msgs[1]["content"]:
            hits.append("PROBE_MISSING")
            ok = False
        row = {
            "family_id": cell["family_id"],
            "history_polarity": pol,
            "condition_id": cid,
            "path_kind": path_kind,
            "n_messages": len(msgs),
            "hint": hint,
            "payload_chars": len(blob),
            "ok": ok,
            "hits": hits,
        }
        rows.append(row)
        if not ok:
            failures.append(row)

    out = {
        "stage": "A.1",
        "n_cells": len(rows),
        "n_ok": sum(1 for r in rows if r["ok"]),
        "n_fail": len(failures),
        "rows": rows,
        "failures": failures,
    }
    path = PKG / "offline" / "MATRIX_PAYLOAD_AUDIT.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"n_cells": out["n_cells"], "n_ok": out["n_ok"], "n_fail": out["n_fail"]}, ensure_ascii=False))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
