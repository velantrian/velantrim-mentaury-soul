"""Mutation audit: each mutant re-introduces ONE removed protection into the head route (runtime patch, no file edits).
A regression test is non-tautological only if it FAILS SUBSTANTIVELY (label REPRODUCED = the predicate itself returned False)
on the mutant and passes on the unmutated head.

Accounting (remediation-2, finding T01): outcomes are counted SEPARATELY
  REPRODUCED      → substantive detection (the only outcome that counts as "killed")
  ERROR           → the test or the mutant crashed (NOT a kill; usually a stale mutant signature) → audit FAILS
  NOT_REPRODUCED  → the mutant survived that predicate
  INERT           → the patched function was never called while the targets ran → audit FAILS
Mutant wrappers forward *args/**kwargs so a signature change in the head cannot silently turn a mutant into an ERROR.
Exit code (finding T02): non-zero unless every mutant behaves as declared (KILL → ≥1 substantive detection, no ERROR/INERT;
SURVIVE → survives all targets) and the unmutated head passes every target.

Usage: MENTAURY_APP_CHECKOUT=<a8c41f83…> python3.13 -B mutation_audit.py <out_dir>
"""
from __future__ import annotations

import contextlib
import inspect
import json
import shutil
import sys
from pathlib import Path

import regression as G

core, dl = G.core, G.dl
HITS: dict[str, int] = {}


@contextlib.contextmanager
def patch(obj, name, new, label: str | None = None):
    old = getattr(obj, name)
    key = label or f"{getattr(obj, '__name__', type(obj).__name__)}.{name}"

    def counted(*a, **k):
        HITS[key] = HITS.get(key, 0) + 1
        return new(*a, **k)
    HITS.setdefault(key, 0)
    setattr(obj, name, counted)
    try:
        yield
    finally:
        setattr(obj, name, old)


@contextlib.contextmanager
def src_patch(mod, fname: str, replacements: list[tuple[str, str]]):
    """Re-compile ONE function of `mod` with exact source replacements (each `old` must occur exactly once → a drifted anchor
    fails loudly instead of producing an inert mutant)."""
    old_fn = getattr(mod, fname)
    src = inspect.getsource(old_fn)
    for old, new in replacements:
        assert src.count(old) == 1, f"mutant anchor not found exactly once in {fname}: {old!r}"
        src = src.replace(old, new)
    ns = mod.__dict__
    exec(compile(src, f"<mutant {mod.__name__}.{fname}>", "exec"), ns)
    mutated = getattr(mod, fname)
    key = f"{mod.__name__}.{fname}#src"
    HITS.setdefault(key, 0)

    def counted(*a, **k):
        HITS[key] = HITS.get(key, 0) + 1
        return mutated(*a, **k)
    setattr(mod, fname, counted)
    try:
        yield
    finally:
        setattr(mod, fname, old_fn)


# --------------------------------------------------------------------------- mutants
def m_legacy_provenance():
    orig = core.provenance_for

    def bad(*a, **k):
        p = orig(*a, **k)
        if (a[0] if a else k.get("origin")) == "model_proposal":
            p.update(source_class="CURRENT_USER_TESTIMONY", source_origin="PRIMARY", epistemic_role="TESTIMONY",
                     directly_stated=True, derivation_refs=[])
        return p
    return patch(core, "provenance_for", bad)


def m_current_is_first_version():
    orig = core.inspect_state

    def bad(*a, **k):
        v = orig(*a, **k)
        for e in v["beliefs"].values():
            if e["versions"]:
                e["current"] = e["versions"][0]
        return v
    return patch(core, "inspect_state", bad)


def m_no_ownership_check():
    orig = dl.verify_snapshot

    def bad(*a, **k):
        r = orig(*a, **k)
        r["codes"] = [c for c in r["codes"] if not c.startswith("WRONG_")]
        r["ok"] = not r["codes"]
        return r
    return patch(dl, "verify_snapshot", bad)


def m_no_manifest_hash_layer():
    orig = dl.verify_snapshot

    def bad(*a, **k):
        r = orig(*a, **k)
        r["codes"] = [c for c in r["codes"] if not c.startswith(("FILE_HASH", "MANIFEST_HASH"))]
        r["ok"] = not r["codes"]
        return r
    return patch(dl, "verify_snapshot", bad)


def m_no_hash_layers_at_all():
    """Snapshot file-hash layer, staged-copy hash comparison, final installed-tree comparison AND journal hash chain removed."""
    stack = contextlib.ExitStack()
    stack.enter_context(m_no_manifest_hash_layer())
    stack.enter_context(src_patch(dl, "restore_verified", [
        ('staged += [f"STAGED_FILE_HASH_MISMATCH:{r}" for r in sorted(set(got_files) & set(want_files)) if got_files[r] != want_files[r]]', "pass"),
        ('final += [f"INSTALLED_FILE_HASH_MISMATCH:{r}" for r in sorted(set(got_files) & set(want_files)) if got_files[r] != want_files[r]]', "pass")]))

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

    def bad(*a, **k):
        r = orig(*a, **k)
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
    def bad(receipt, sent, *a, **k):
        receipt["verified"], receipt["mismatch_codes"] = True, []
        receipt["transport_body_sha256"] = receipt["prepared_body_sha256"]
        return receipt
    return patch(dl, "observe_transport", bad)


def m_ignore_exceptions():
    orig = dl.applicability

    def bad(*a, **k):
        r = orig(*a, **k)
        if r["status"] == "NOT_APPLICABLE":
            r["status"] = "UNKNOWN"
        return r
    return patch(dl, "applicability", bad)


def m_everything_applicable():
    def bad(version, ctx, *a, **k):
        return {"status": "APPLICABLE", "exceptions": {e: "ABSENT" for e in version.get("exceptions") or []}, "reasons": []}
    return patch(dl, "applicability", bad)


def m_drop_mandatory_constraints():
    orig = dl.block_text

    def bad(items, withheld, ctx, *a, **k):  # T01: signature-proof (was a fixed 3-arg signature that broke when `profile` was added)
        return orig(items, withheld, dl.ContextFacts(domain=ctx.domain, exception_facts=ctx.exception_facts, mandatory_constraints=()), *a, **k)
    return patch(dl, "block_text", bad)


def m_drop_second_constraint():
    """Independent-acceptance mutant I04 (re-implemented here): only the SECOND mandatory constraint is dropped."""
    orig = dl.block_text

    def bad(items, withheld, ctx, *a, **k):
        cons = tuple(ctx.mandatory_constraints)[:1]
        return orig(items, withheld, dl.ContextFacts(domain=ctx.domain, exception_facts=ctx.exception_facts, mandatory_constraints=cons), *a, **k)
    return patch(dl, "block_text", bad)


def m_model_evidence_qualifies():
    return _const_patch(core, "MODEL_RELIABILITY_MILLI", 900)


@contextlib.contextmanager
def _const_patch(obj, name, value):
    old = getattr(obj, name)
    HITS[f"{obj.__name__}.{name}"] = HITS.get(f"{obj.__name__}.{name}", 0) + 1  # constants cannot be call-counted; applied by construction
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def m_no_dedupe():
    orig = dl.memory_context

    def bad(state, config, ctx=None, extra_candidates=None, *a, **k):
        r = orig(state, config, ctx, None, *a, **k)
        r["items"] = r["items"] * (1 + len(extra_candidates or []))
        return r
    return patch(dl, "memory_context", bad)


def m_slot_overwrite_silently():
    orig = dl.write_snapshot

    def bad(state, snap, cell, config, at=None):
        mf = Path(snap) / dl.MANIFEST
        if mf.exists():
            mf.unlink()  # makes the slot look un-owned → overwritten (legacy behaviour)
            shutil.rmtree(snap)
        return orig(state, snap, cell, config, at)
    return patch(dl, "write_snapshot", bad)


def m_neutral_renders_annotated():
    """Neutral profile renders the annotated verdicts AND the leak guard is off → only the test's own scan can catch it."""
    orig = dl.render_item
    stack = contextlib.ExitStack()
    stack.enter_context(patch(dl, "_render_item_neutral", lambda entry, n, *a, **k: orig(entry, dl.ContextFacts(), n, "annotated")))
    stack.enter_context(patch(dl, "verdict_leaks", lambda messages: []))
    return stack


def m_neutral_keeps_instruction():
    stack = contextlib.ExitStack()
    stack.enter_context(_const_patch(dl, "APPLY_INSTRUCTION", "\x00never-present"))
    stack.enter_context(patch(dl, "verdict_leaks", lambda messages: []))
    return stack


def m_neutral_selection_by_context():
    """A neutral request that still hides items by context (NOT_APPLICABLE → excluded), i.e. the annotated selection."""
    orig = dl.memory_context

    def bad(state, config, ctx=None, extra_candidates=None, profile="annotated", *a, **k):
        return orig(state, config, ctx, extra_candidates, "annotated", *a, **k)
    return patch(dl, "memory_context", bad)


def m_leak_guard_removed():
    return patch(dl, "verdict_leaks", lambda messages: [])


# --- remediation-2 mutants: one per new protection ------------------------------------------------------------------
def m_pin_not_required():
    return src_patch(dl, "restore_verified", [('        if expected_journal_head is None:\n            codes.append("TRUSTED_EXPECTATION_MISSING")\n', "")])


def m_manifest_pin_ignored():
    return src_patch(dl, "verify_snapshot", [('codes.append("MANIFEST_NOT_THE_TRUSTED_ONE")', "pass")])


def m_head_pin_ignored():
    return src_patch(dl, "verify_snapshot", [('codes.append("STALE_OR_UNEXPECTED_JOURNAL_HEAD")', "pass")])


def m_no_rollback_on_failed_publication():
    return src_patch(dl, "_atomic_replace_dir", [("        if had:\n            backup.rename(target)\n        raise", "        raise")])


def m_fixed_tmp_names():
    """Staging/backup names become fixed (the audited weakness) but the per-target lock remains → expected to SURVIVE (second layer)."""
    return patch(dl, "_tok", lambda: "fixed", label="dl._tok")


def m_fixed_names_and_no_lock():
    stack = contextlib.ExitStack()
    stack.enter_context(m_fixed_tmp_names())
    stack.enter_context(patch(dl, "_dir_lock", lambda target: contextlib.nullcontext(), label="dl._dir_lock"))
    return stack


def m_no_staged_and_final_verification():
    return src_patch(dl, "restore_verified", [("        if staged:\n", "        if False:\n"), ("        if final:\n", "        if False:\n")])


def m_staged_only_removed():
    """Staged-copy verification removed but the FINAL installed-tree check kept → a second layer must still catch it (defense in depth)."""
    return src_patch(dl, "restore_verified", [("        if staged:\n", "        if False:\n")])


def m_symlinks_allowed():
    return src_patch(dl, "_tree_problems", [("if stat.S_ISLNK(mode):", "if False:")])


def m_sidecars_allowed():
    return src_patch(dl, "_tree_problems", [("elif stat.S_ISREG(mode) and name.endswith(SQLITE_COMPANION_SUFFIXES):", "elif False:")])


def m_journal_transitions_unchecked():
    return src_patch(core, "inspect_state", [
        ('global_critical.append(f"JOURNAL_DUPLICATE_{k}@{txn_id}")', "pass"),
        ('global_critical.append(f"JOURNAL_COMMIT_AND_ABORT@{txn_id}")', "pass")])


def m_candidates_trusted():
    """The caller's candidate object is delivered as given (legacy behaviour): stale/foreign/forged entries reach the payload."""
    orig = dl.memory_context

    def bad(state, config, ctx=None, extra_candidates=None, profile="annotated", *a, **k):
        r = orig(state, config, ctx, None, profile, *a, **k)
        ctx = ctx or dl.ContextFacts()
        have = {(i["belief_id"], i["version"]) for i in r["items"]}
        for cand in extra_candidates or []:
            if cand.get("complete") and (cand["belief_id"], cand["current"]["version"]) not in have:
                it = dl.render_item(cand, ctx, len(r["items"]) + 1, profile)
                r["items"].append(it)
                have.add((it["belief_id"], it["version"]))
        return r
    return patch(dl, "memory_context", bad)


def m_receipt_id_not_checked():
    return src_patch(dl, "observe_transport", [('codes.append("RECEIPT_ID_MISMATCH")', "pass"), ('codes.append("CALL_NONCE_MISMATCH")', "pass"),
                                                ('codes.append("CALL_NONCE_NOT_ISSUED")', "pass")])


def m_policy_not_validated():
    return patch(dl, "policy_problems", lambda policy: [])


def m_constraints_lost_in_arm_n():
    orig = dl._build

    def bad(*a, **k):
        k = dict(k)
        k["constraints"] = ""
        return orig(*a, **k)
    return patch(dl, "_build", bad)


def m_constraint_guard_and_arm_n_removed():
    """Arm N loses the constraints AND the BLOCKED_CONSTRAINT_LOST guard is removed → only the test's own check can catch it."""
    stack = contextlib.ExitStack()
    stack.enter_context(m_constraints_lost_in_arm_n())
    stack.enter_context(src_patch(dl, "assemble_request", [("    if missing:\n", "    if False:\n")]))
    return stack


def m_reserved_markers_allowed():
    return patch(core, "reserved_markers_in", lambda *a, **k: [])


def m_neutral_strips_every_occurrence():
    """A01 regression: neutralisation as a global text replacement (also changes the user's own words and the constraints)."""
    orig = dl._build

    def bad(*a, **k):
        msgs = orig(*a, **k)
        if k.get("profile") == "neutral":
            msgs = [dict(m) for m in msgs]
            msgs[1]["content"] = msgs[1]["content"].replace(" " + G.QUOTE, "").replace(G.QUOTE, "")
        return msgs
    return patch(dl, "_build", bad)


def m_lab_material_as_testimony():
    orig = core.provenance_for

    def bad(*a, **k):
        p = orig(*a, **k)
        if (a[0] if a else k.get("origin")) == "lab_predefined":
            p.update(source_class="CURRENT_USER_TESTIMONY", source_origin="PRIMARY", epistemic_role="TESTIMONY", directly_stated=True, derivation_refs=[])
        return p
    return patch(core, "provenance_for", bad)


def m_config_ignored():
    return src_patch(dl, "verify_snapshot", [('if body.get("config") != config:', "if False:")])


def m_reserve_ignored():
    return src_patch(dl, "budget_check", [("need = est + policy.max_tokens", "need = est + legacy_budget.LP05_MAX_TOKENS")])


def m_neutral_order_reversed():
    return src_patch(dl, "memory_context", [('items.sort(key=lambda x: (rank.get(x["applicability"], 0), x["belief_id"]))',
                                              'items.sort(key=lambda x: (rank.get(x["applicability"], 0), x["belief_id"]), reverse=profile == "neutral")')])


def m_transport_model_normalised():
    return src_patch(dl, "observe_transport", [('receipt["transport_body_sha256"] = body_sha(sent_record["request_body"])',
                                                 'receipt["transport_body_sha256"] = body_sha({**sent_record["request_body"], "model": receipt["model"]})')])


# name, factory, targets, expectation
MUTANTS = [
    ("M01_legacy_provenance_classification", m_legacy_provenance, ["F01", "P02"], "KILL"),
    ("M02_render_first_version_as_current", m_current_is_first_version, ["R02", "R03", "V01", "V02"], "KILL"),
    ("M03_no_snapshot_ownership_check", m_no_ownership_check, ["D07"], "KILL"),
    ("M04a_no_snapshot_file_hash_layer_only", m_no_manifest_hash_layer, ["D04a", "D05"], "SURVIVE"),  # defense in depth (staged + final layers)
    ("M04b_no_hash_layers_at_all", m_no_hash_layers_at_all, ["D04a", "D05"], "KILL"),
    ("M05_budget_not_enforced", m_budget_always_fits, ["B01", "B02"], "KILL"),
    ("M06_reconcile_commits_without_verification", m_reconcile_blind_commit, ["D01"], "KILL"),
    ("M07_receipt_always_verified", m_receipt_always_verified, ["Q02"], "KILL"),
    ("M08_explicit_exceptions_ignored", m_ignore_exceptions, ["E01"], "KILL"),
    ("M09_everything_applicable", m_everything_applicable, ["U01", "E02", "E01"], "KILL"),
    ("M10_mandatory_constraints_dropped", m_drop_mandatory_constraints, ["B04"], "KILL"),
    ("M11_model_evidence_qualifies_by_policy", m_model_evidence_qualifies, ["P01"], "KILL"),
    ("M12_no_dedup_of_duplicate_candidates", m_no_dedupe, ["X01"], "KILL"),
    ("M13_snapshot_slot_overwritten_silently", m_slot_overwrite_silently, ["D08C"], "KILL"),
    ("M14_neutral_profile_renders_verdicts", m_neutral_renders_annotated, ["N01"], "KILL"),
    ("M15_neutral_keeps_apply_instruction", m_neutral_keeps_instruction, ["N03"], "KILL"),
    ("M16_neutral_selection_by_context", m_neutral_selection_by_context, ["N01"], "KILL"),
    ("M17_neutral_leak_guard_removed", m_leak_guard_removed, ["N05"], "KILL"),
    # ---- remediation-2
    ("M18_second_constraint_dropped (indep. I04)", m_drop_second_constraint, ["B04", "N04", "A09"], "KILL"),
    ("M19_trusted_pin_not_required", m_pin_not_required, ["A02"], "KILL"),
    ("M20_trusted_manifest_pin_ignored", m_manifest_pin_ignored, ["A02"], "KILL"),
    ("M21_trusted_head_pin_ignored", m_head_pin_ignored, ["A02"], "KILL"),
    ("M22_no_rollback_on_failed_publication", m_no_rollback_on_failed_publication, ["A03"], "KILL"),
    ("M23a_fixed_staging_names_lock_kept", m_fixed_tmp_names, ["A03"], "SURVIVE"),  # defense in depth: per-target flock serialises
    ("M23b_fixed_staging_names_and_no_lock", m_fixed_names_and_no_lock, ["A03"], "KILL"),
    ("M24_no_staged_and_final_verification", m_no_staged_and_final_verification, ["A04"], "KILL"),
    ("M24a_staged_verification_only_removed", m_staged_only_removed, ["A04"], "SURVIVE"),  # defense in depth: final installed-tree check remains
    ("M25_symlinks_allowed_in_snapshot", m_symlinks_allowed, ["A04"], "KILL"),
    ("M26_sqlite_sidecars_allowed", m_sidecars_allowed, ["A04"], "KILL"),
    ("M27_journal_transitions_unchecked", m_journal_transitions_unchecked, ["A05"], "KILL"),
    ("M28_external_candidates_trusted_as_given", m_candidates_trusted, ["A06"], "KILL"),
    ("M29_receipt_call_binding_removed", m_receipt_id_not_checked, ["A07"], "KILL"),
    ("M30_policy_not_validated", m_policy_not_validated, ["A08"], "KILL"),
    ("M31_constraints_lost_in_arm_N (guard kept)", m_constraints_lost_in_arm_n, ["A09"], "KILL"),
    ("M32_constraints_lost_in_arm_N_guard_removed", m_constraint_guard_and_arm_n_removed, ["A09"], "KILL"),
    ("M33_reserved_markers_admitted", m_reserved_markers_allowed, ["A09"], "KILL"),
    ("M34_neutralisation_by_global_text_replace", m_neutral_strips_every_occurrence, ["A01"], "KILL"),
    ("M35_lab_material_classified_as_user_testimony", m_lab_material_as_testimony, ["I01"], "KILL"),
    ("M36_snapshot_config_binding_ignored", m_config_ignored, ["A02"], "KILL"),
    ("M37_generation_reserve_ignored", m_reserve_ignored, ["A08"], "KILL"),
    ("M38_neutral_order_reversed", m_neutral_order_reversed, ["N06"], "KILL"),
    ("M39_transport_model_normalised_before_hash", m_transport_model_normalised, ["Q02"], "KILL"),
]


def classify(labels: dict[str, str], hits_before: dict[str, int]) -> dict:
    sub = [t for t, v in labels.items() if v == "REPRODUCED"]
    err = [t for t, v in labels.items() if v == "ERROR"]
    surv = [t for t, v in labels.items() if v == "NOT_REPRODUCED"]
    absent = [t for t, v in labels.items() if v == "FEATURE_ABSENT"]
    applied = sum(HITS.values()) - sum(hits_before.values()) > 0
    return {"substantive": sub, "errors": err, "survived": surv, "feature_absent": absent, "applied": applied}


def main() -> int:
    G.OUT = Path(sys.argv[1]).resolve()
    G.OUT.mkdir(parents=True, exist_ok=True)
    targets_all = sorted({t for _, _, ts, _ in MUTANTS for t in ts})
    report: dict = {"unmutated_head": {t: G.run_one("head", t)["label"] for t in targets_all}, "mutants": []}
    problems: list[str] = [f"unmutated head: {t}={v}" for t, v in report["unmutated_head"].items() if v != "NOT_REPRODUCED"]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    for name, mk, targets, expect in MUTANTS:
        if only and not any(name.startswith(o) for o in only):
            continue
        before = dict(HITS)
        with mk():
            labels = {t: G.run_one("head", t)["label"] for t in targets}
        c = classify(labels, before)
        if expect == "KILL":
            ok = bool(c["substantive"]) and not c["errors"] and c["applied"]
        else:
            ok = not c["substantive"] and not c["errors"] and c["applied"]
        status = ("KILLED" if c["substantive"] else "SURVIVED") if not c["errors"] else "ERROR"
        if not c["applied"]:
            status = "INERT"
        if not ok:
            problems.append(f"{name}: expected {expect}, got {status} {labels}")
        report["mutants"].append({"mutant": name, "expected": expect, "status": status, "as_declared": ok, "targets": labels, **c})
        print(f"{name:52s} {expect:7s} {status:9s} {labels}")
    kill_expected = [m for m in report["mutants"] if m["expected"] == "KILL"]
    report["summary"] = {
        "mutants_total": len(report["mutants"]),
        "kill_expected": len(kill_expected),
        "killed_substantively": sum(1 for m in kill_expected if m["status"] == "KILLED"),
        "errors": sum(1 for m in report["mutants"] if m["status"] == "ERROR"),
        "inert": sum(1 for m in report["mutants"] if m["status"] == "INERT"),
        "expected_survivors": [m["mutant"] for m in report["mutants"] if m["expected"] == "SURVIVE"],
        "unexpected": problems,
    }
    (G.OUT / "MUTATION_AUDIT.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("summary:", json.dumps(report["summary"], ensure_ascii=False))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
