"""Mutation audit: each mutant re-introduces ONE removed defect into the head route (runtime monkeypatch, no file edits).
A regression test is non-tautological only if it FAILS (REPRODUCED/ERROR) on the mutant and passes on the unmutated head.

Usage: MENTAURY_APP_CHECKOUT=<a8c41f83…> python3.13 -B mutation_audit.py <out_dir>
"""
from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path

import regression as G

core, dl = G.core, G.dl


@contextlib.contextmanager
def patch(obj, name, new):
    old = getattr(obj, name)
    setattr(obj, name, new)
    try:
        yield
    finally:
        setattr(obj, name, old)


def m_legacy_provenance():
    orig = core.provenance_for

    def bad(origin, family, turn, grounds, content_sha):
        p = orig(origin, family, turn, grounds, content_sha)
        if origin == "model_proposal":
            p.update(source_class="CURRENT_USER_TESTIMONY", source_origin="PRIMARY", epistemic_role="TESTIMONY",
                     directly_stated=True, derivation_refs=[])
        return p
    return patch(core, "provenance_for", bad)


def m_current_is_first_version():
    orig = core.inspect_state

    def bad(state, config):
        v = orig(state, config)
        for e in v["beliefs"].values():
            if e["versions"]:
                e["current"] = e["versions"][0]
        return v
    return patch(core, "inspect_state", bad)


def m_no_ownership_check():
    orig = dl.verify_snapshot

    def bad(snap, expected_cell, config, expected_journal_head=None):
        r = orig(snap, expected_cell, config, expected_journal_head)
        r["codes"] = [c for c in r["codes"] if not c.startswith("WRONG_")]
        r["ok"] = not r["codes"]
        return r
    return patch(dl, "verify_snapshot", bad)


def m_no_manifest_hash_layer():
    orig = dl.verify_snapshot

    def bad(snap, expected_cell, config, expected_journal_head=None):
        r = orig(snap, expected_cell, config, expected_journal_head)
        r["codes"] = [c for c in r["codes"] if not c.startswith(("FILE_HASH", "MANIFEST_HASH"))]
        r["ok"] = not r["codes"]
        return r
    return patch(dl, "verify_snapshot", bad)


def m_no_hash_layers_at_all():
    """Both the snapshot file-hash layer AND the journal hash-chain check removed."""
    stack = contextlib.ExitStack()
    stack.enter_context(m_no_manifest_hash_layer())

    def read(self):
        recs, issues = [], []
        if not self.path.exists():
            return recs, issues
        for line in self.path.read_text("utf-8").split("\n"):
            if line:
                try:
                    recs.append(json.loads(line))
                except ValueError:
                    issues.append("JOURNAL_TORN_TAIL")
        return recs, issues
    stack.enter_context(patch(core.Journal03, "read", read))
    return stack


def m_budget_always_fits():
    orig = dl.budget_check

    def bad(messages, policy):
        r = orig(messages, policy)
        r["fits"] = True
        return r
    return patch(dl, "budget_check", bad)


def m_reconcile_blind_commit():
    def bad(state, config, at=None):
        j = core.Journal03(state)
        recs, _ = j.read()
        done = []
        by = {}
        for r in recs:
            by.setdefault(r["txn"], {})[r["type"]] = r
        for txn, t in by.items():
            if "COMMIT" not in t and "ABORT" not in t:
                j.append("COMMIT", txn, {"txn": txn, "belief_id": t["INTENT"]["body"]["belief_id"], "stream_version": 0,
                                         "claim_fp": None, "soul_status": None, "recovered": True}, at or core.utc_stamp())
                done.append({"txn": txn, "action": "COMMIT_RECOVERED"})
        return {"reconciled": done, "refused": []}
    return patch(core, "reconcile", bad)


def m_receipt_always_verified():
    orig = dl.observe_transport

    def bad(receipt, sent):
        receipt["verified"], receipt["mismatch_codes"] = True, []
        receipt["transport_body_sha256"] = receipt["prepared_body_sha256"]
        return receipt
    return patch(dl, "observe_transport", bad)


def m_ignore_exceptions():
    orig = dl.applicability

    def bad(version, ctx):
        r = orig(version, ctx)
        if r["status"] == "NOT_APPLICABLE":
            r["status"] = "UNKNOWN"
        return r
    return patch(dl, "applicability", bad)


def m_everything_applicable():
    def bad(version, ctx):
        return {"status": "APPLICABLE", "exceptions": {e: "ABSENT" for e in version.get("exceptions") or []}, "reasons": []}
    return patch(dl, "applicability", bad)


def m_drop_mandatory_constraints():
    orig = dl.block_text

    def bad(items, withheld, ctx):
        return orig(items, withheld, dl.ContextFacts(domain=ctx.domain, exception_facts=ctx.exception_facts, mandatory_constraints=()))
    return patch(dl, "block_text", bad)


def m_model_evidence_qualifies():
    return patch(core, "MODEL_RELIABILITY_MILLI", 900)


def m_no_dedupe():
    orig = dl.memory_context

    def bad(state, config, ctx=None, extra_candidates=None):
        r = orig(state, config, ctx, None)
        r["items"] = r["items"] * (1 + len(extra_candidates or []))
        return r
    return patch(dl, "memory_context", bad)


def m_slot_overwrite_silently():
    orig = dl.write_snapshot

    def bad(state, snap, cell, config, at=None):
        mf = Path(snap) / dl.MANIFEST
        if mf.exists():
            mf.unlink()  # makes the slot look un-owned → overwritten (legacy behaviour)
            import shutil
            shutil.rmtree(snap)
        return orig(state, snap, cell, config, at)
    return patch(dl, "write_snapshot", bad)


def m_neutral_renders_annotated():
    """Neutral profile renders the annotated verdicts AND the leak guard is off → only the test's own scan can catch it."""
    orig = dl.render_item
    stack = contextlib.ExitStack()
    stack.enter_context(patch(dl, "_render_item_neutral", lambda entry, n: orig(entry, dl.ContextFacts(), n, "annotated")))
    stack.enter_context(patch(dl, "verdict_leaks", lambda messages: []))
    return stack


def m_neutral_keeps_instruction():
    stack = contextlib.ExitStack()
    stack.enter_context(patch(dl, "APPLY_INSTRUCTION", "\x00never-present"))
    stack.enter_context(patch(dl, "verdict_leaks", lambda messages: []))
    return stack


def m_neutral_selection_by_context():
    orig = dl.memory_context

    def bad(state, config, ctx=None, extra_candidates=None, profile="annotated"):
        r = orig(state, config, ctx, extra_candidates, "annotated")
        for it in r["items"]:  # annotated verdict text leaks into a neutral block
            pass
        return r
    return patch(dl, "memory_context", bad)


def m_leak_guard_removed():
    return patch(dl, "verdict_leaks", lambda messages: [])


MUTANTS = [
    ("M01_legacy_provenance_classification", m_legacy_provenance, ["F01", "P02"]),
    ("M02_render_first_version_as_current", m_current_is_first_version, ["R02", "R03", "V01", "V02"]),
    ("M03_no_snapshot_ownership_check", m_no_ownership_check, ["D07"]),
    ("M04a_no_snapshot_file_hash_layer_only", m_no_manifest_hash_layer, ["D04a", "D05"]),  # EXPECTED to still pass (defense in depth)
    ("M04b_no_hash_layers_at_all", m_no_hash_layers_at_all, ["D04a", "D05"]),
    ("M05_budget_not_enforced", m_budget_always_fits, ["B01", "B02"]),
    ("M06_reconcile_commits_without_verification", m_reconcile_blind_commit, ["D01"]),
    ("M07_receipt_always_verified", m_receipt_always_verified, ["Q02"]),
    ("M08_explicit_exceptions_ignored", m_ignore_exceptions, ["E01"]),
    ("M09_everything_applicable", m_everything_applicable, ["U01", "E02", "E01"]),
    ("M10_mandatory_constraints_dropped", m_drop_mandatory_constraints, ["B04"]),
    ("M11_model_evidence_qualifies_by_policy", m_model_evidence_qualifies, ["P01"]),
    ("M12_no_dedup_of_duplicate_candidates", m_no_dedupe, ["X01"]),
    ("M13_snapshot_slot_overwritten_silently", m_slot_overwrite_silently, ["D08C"]),
    ("M14_neutral_profile_renders_verdicts", m_neutral_renders_annotated, ["N01"]),
    ("M15_neutral_keeps_apply_instruction", m_neutral_keeps_instruction, ["N03"]),
    ("M16_neutral_selection_by_context", m_neutral_selection_by_context, ["N01"]),
    ("M17_neutral_leak_guard_removed", m_leak_guard_removed, ["N05"]),
]


def main() -> int:
    G.OUT = Path(sys.argv[1]).resolve()
    G.OUT.mkdir(parents=True, exist_ok=True)
    report = {"unmutated_head": {t: G.run_one("head", t)["label"] for t in sorted({t for _, _, ts in MUTANTS for t in ts})}, "mutants": []}
    for name, mk, targets in MUTANTS:
        with mk():
            labels = {t: G.run_one("head", t)["label"] for t in targets}
        caught = {t: labels[t] in ("REPRODUCED", "ERROR") for t in targets}
        report["mutants"].append({"mutant": name, "targets": labels, "caught": caught,
                                  "all_caught": all(caught.values()), "any_caught": any(caught.values())})
        print(f"{name:48s} {labels}")
    (G.OUT / "MUTATION_AUDIT.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("unmutated:", report["unmutated_head"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
