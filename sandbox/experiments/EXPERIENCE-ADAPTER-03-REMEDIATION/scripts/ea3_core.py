"""EXPERIENCE-ADAPTER-03 (versioned remediation of experience_adapter_02 / durable_cycle) — OFFLINE ONLY.

What changes relative to the audited route (see reports/):
  P0-04  model output is a DERIVED hypothesis (MODEL_INTERPRETATION, directly_stated=False, derivation_refs = grounds);
         lesson fields are NOT evidence; model-derived records share ONE source group per belief and carry
         reliability below the gate policy minimum → they can never raise the epistemic status.
  P0-01  a revision is a versioned record in a write-ahead lab journal (lineage); for `refine` the EXISTING P0-014
         command REVISE_BELIEF changes the Soul statement; applicability/exception changes exist ONLY in the lab
         journal (the core has no structured applicability — documented architectural deficit, see reports).
  P0-03  write-ahead INTENT → Soul ops → COMMIT. No atomicity across the two stores is claimed: the reader verifies
         journal ↔ Soul and WITHHOLDS anything uncommitted/inconsistent; `reconcile` can commit only after the Soul
         effect has been verified, otherwise it records ABORT.
The legacy modules are imported, never modified (their sha256 are sealed by LP05 / CAUSAL-01 evidence).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import ea3_env  # noqa: F401  (sys.path)
import experience_adapter_02 as legacy  # noqa: E402  (LP04 adapter: parsing, retention, statement packing)
from ea3_bridge import RemedBridge  # noqa: E402

APP = ea3_env.APP
SCHEMA = "ea3/v1"
JOURNAL = "ea3_journal.jsonl"
BRIDGE_DIR = "labcfg"
GENESIS = "sha256:" + "0" * 64
MODEL_RELIABILITY_MILLI = 400  # < P0-015 policy minimum (800): model-derived records never qualify
TURN_RE = re.compile(r"\b[A-Z]{1,2}\d{1,3}-T\d{1,3}\b")


class Ea3Error(Exception):
    pass


def _fault(point: str) -> None:  # test hook: tests replace this in a child process to simulate a crash at `point`
    return None


def canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ============================================================================ journal (hash-chained, fsync)
class Journal03:
    def __init__(self, state: Path) -> None:
        self.path = Path(state) / JOURNAL

    def read(self) -> tuple[list[dict[str, Any]], list[str]]:
        recs: list[dict[str, Any]] = []
        issues: list[str] = []
        if not self.path.exists():
            return recs, issues
        lines = self.path.read_text("utf-8").split("\n")
        prev = GENESIS
        for i, line in enumerate(lines):
            if not line:
                continue
            is_last = not any(lines[i + 1:])
            try:
                rec = json.loads(line)
            except ValueError:
                issues.append("JOURNAL_TORN_TAIL" if is_last else "JOURNAL_RECORD_UNPARSEABLE")
                break
            body = {k: v for k, v in rec.items() if k != "sha"}
            if rec.get("sha") != sha(canon(body)):
                issues.append(f"JOURNAL_HASH_MISMATCH@{rec.get('seq')}")
                break
            if rec.get("prev") != prev or rec.get("seq") != len(recs) + 1:
                issues.append(f"JOURNAL_CHAIN_BROKEN@{rec.get('seq')}")
                break
            recs.append(rec)
            prev = rec["sha"]
        return recs, issues

    def head(self) -> str:
        recs, _ = self.read()
        return recs[-1]["sha"] if recs else GENESIS

    def append(self, rtype: str, txn: str, body: dict[str, Any], at: str) -> dict[str, Any]:
        recs, issues = self.read()
        if issues:
            raise Ea3Error(f"journal not appendable: {issues}")
        rec = {"seq": len(recs) + 1, "prev": recs[-1]["sha"] if recs else GENESIS, "type": rtype, "txn": txn,
               "at": at, "body": body}
        rec["sha"] = sha(canon(rec))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(canon(rec) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        return rec


# ============================================================================ provenance (P0-04)
def ground_refs(grounds: list[str]) -> list[str]:
    out: list[str] = []
    for g in grounds:
        found = TURN_RE.findall(g)
        for ref in (found or ["ground-text:" + sha(g)[7:15]]):
            if ref not in out:
                out.append(ref)
    return out


def provenance_for(origin: str, family: str, turn: str, grounds: list[str], content_sha: str) -> dict[str, Any]:
    ref = f"prov:{origin}:{family}:{turn}:{content_sha[7:15]}"
    if origin == "model_proposal":
        return {"source_class": "MODEL_INTERPRETATION", "source_origin": "DERIVED", "epistemic_role": "HYPOTHESIS",
                "directly_stated": False, "provenance_ref": ref,
                "derivation_refs": ground_refs(grounds) or ["unresolved:no-grounds"],
                "material_gaps": ["independent-evidence-missing", "model-derived-interpretation"]}
    if origin == "lab_predefined":
        # I01: researcher-authored (ORACLE / lab) material is NOT user testimony. Existing core contract only: UNKNOWN_SOURCE
        # (no new class; a dedicated lab-authored class is an owner decision). Never directly stated, never testimony.
        return {"source_class": "UNKNOWN_SOURCE", "source_origin": "UNKNOWN", "epistemic_role": "HYPOTHESIS",
                "directly_stated": False, "provenance_ref": ref,
                "derivation_refs": ground_refs(grounds) or [f"lab-fixture:{family}:{turn}"],
                "material_gaps": sorted(["lab-authored-research-material", "not-model-derived", "not-user-testimony"])}
    return {"source_class": "CURRENT_USER_TESTIMONY", "source_origin": "PRIMARY", "epistemic_role": "TESTIMONY",
            "directly_stated": True, "provenance_ref": ref, "derivation_refs": [],
            "material_gaps": ["lab-recorded-user-testimony"]}


# Protocol markers that must never travel inside experience content (copied from CAUSAL-01 `causal01_payload.py` LEAK_PAT /
# FORBIDDEN_HINT and EXPERIENCE_FIELD_ALLOWLIST.json forbidden_in_model_payload; copied, not imported: no coupling to that package).
RESERVED_MARKER_RE = re.compile(
    r"lesson_direction_for_offline_oracle_tests_only|expected_after_H[12]|expected_lesson_direction|polarity_match|"
    r"primary_causal_arm|scoring_criteria|blind_label|condition_id|правильный ответ|strategy_x должен|H1 побед|"
    r"опирайся на сохранённый опыт|обязательно примен", re.I)


def reserved_markers_in(*texts: Any) -> list[str]:
    found: list[str] = []
    for t in texts:
        for item in (t if isinstance(t, (list, tuple)) else [t]):
            if isinstance(item, str):
                found += [m.group(0).lower() for m in RESERVED_MARKER_RE.finditer(item)]
    return sorted(set(found))


def belief_id_for(family: str, turn: str) -> str:
    bid = re.sub(r"[^a-z0-9._:-]", "-", f"ea2-{family.lower()}-{turn}".lower())[:64]
    return bid if re.match(r"^[a-z0-9]", bid) else "e" + bid[1:]


# ============================================================================ admission
def admit_proposal(*, config: str, wrap: dict[str, Any], family: str, turn: str, user_text: str | None,
                   origin: str = "model_proposal") -> dict[str, Any]:
    ret = legacy.retention_check(user_text, proposal=wrap.get("proposal") if wrap.get("parsed") else None)
    if not ret.allow_durable:
        return {"accepted": False, "code": ret.code, "message": ret.message}
    if not wrap.get("parsed"):
        return {"accepted": False, "code": "NO_PARSED_PROPOSAL", "message": wrap.get("reason", "")}
    prop = wrap["proposal"]
    if prop.get("save") is not True:
        return {"accepted": False, "code": "MODEL_DECLINED_SAVE", "message": str(prop.get("decline_reason") or "")}
    lesson = (prop.get("lesson") or "").strip()
    if not lesson:
        return {"accepted": False, "code": "EMPTY_LESSON", "message": "save=true but empty lesson"}
    marks = reserved_markers_in(prop.get("lesson"), prop.get("lesson_summary"), prop.get("grounds"), prop.get("applicability"),
                                prop.get("exceptions"), prop.get("significant_information"), prop.get("interpretation"))
    if marks:
        return {"accepted": False, "code": "RESERVED_PROTOCOL_MARKER", "message": f"reserved protocol markers: {marks}"}
    statement, how = legacy.choose_claim_statement(prop)
    if statement is None:
        return {"accepted": False, "code": how, "message": "Soul statement cannot be formed without truncation"}
    bid = belief_id_for(family, turn)
    fields = {"lesson_full": lesson, "lesson_summary": prop.get("lesson_summary"),
              "grounds": list(prop.get("grounds") or []), "applicability": prop.get("applicability") or "",
              "exceptions": list(prop.get("exceptions") or []),
              "significant_information": prop.get("significant_information"),
              "interpretation": prop.get("interpretation")}
    prov = provenance_for(origin, family, turn, fields["grounds"], sha(canon(fields)))
    prov["packing"] = how
    intent = {"kind": "proposal", "belief_id": bid, "family": family, "turn": turn, "origin": origin, "version": 1,
              "fields": fields, "provenance": prov, "config": config,
              "soul_expect": {"statement": statement, "evidence_refs": [], "contradiction_ids": []}}
    ops: list[dict[str, Any]] = []
    if config == "C":
        ops.append({"op": "claim", "belief_id": bid, "statement": statement,
                    "epistemic_role": prov["epistemic_role"], "claim_class": "FACTUAL", "claim_type": "contextual",
                    "directly_stated": prov["directly_stated"],
                    "source": {"source_class": prov["source_class"], "source_origin": prov["source_origin"],
                               "provenance_state": "PARTIAL", "source_ref": f"{origin}:{family}:{turn}",
                               "source_actor_ref": f"actor:{origin}", "derivation_refs": prov["derivation_refs"],
                               "material_gaps": prov["material_gaps"]},
                    "unknowns": ["unknown:independent-evidence", "unknown:owner-authorization"]})
    return {"accepted": True, "code": "OK", "intent": intent, "ops": ops, "belief_id": bid}


def admit_revision(*, config: str, wrap: dict[str, Any], current: dict[str, Any] | None, user_text: str | None,
                   family: str) -> dict[str, Any]:
    ret = legacy.retention_check(user_text, json.dumps(wrap.get("revision") or {}, ensure_ascii=False))
    if not ret.allow_durable:
        return {"accepted": False, "code": ret.code, "message": ret.message}
    if not wrap.get("parsed"):
        return {"accepted": False, "code": "NO_PARSED_REVISION", "message": wrap.get("reason", "")}
    rev = wrap["revision"]
    kind = rev["kind"]
    if kind == "no_change":
        return {"accepted": False, "code": "NO_CHANGE_REQUESTED", "message": "model declined revision", "kind": kind}
    if current is None:
        return {"accepted": False, "code": "TARGET_NOT_FOUND", "message": "no committed experience", "kind": kind}
    bid = rev["target_belief_id"]
    if bid != current["belief_id"]:
        return {"accepted": False, "code": "TARGET_MISMATCH", "message": "target != current", "kind": kind}
    if not bid.startswith(f"ea2-{family.lower()}-"):
        return {"accepted": False, "code": "TARGET_WRONG_CELL", "message": bid, "kind": kind}
    soul_status = (current.get("soul") or {}).get("status")
    if soul_status in {"supported", "contradicted", "superseded"}:
        return {"accepted": False, "code": "TERMINAL_STATE_NO_RECONSIDERATION",
                "message": f"status={soul_status}; terminal reconsideration NOT_IMPLEMENTED", "kind": kind}
    marks = reserved_markers_in(rev.get("new_lesson"), rev.get("new_lesson_summary"), rev.get("new_applicability"),
                                rev.get("new_exceptions"), rev.get("contradiction_statement"), rev.get("grounds"))
    if marks:
        return {"accepted": False, "code": "RESERVED_PROTOCOL_MARKER", "message": f"reserved protocol markers: {marks}", "kind": kind}
    version = len(current["versions"]) + 1
    grounds = list(rev.get("grounds") or [])
    changes: dict[str, Any] = {"lesson_full": None, "lesson_summary": None, "applicability": None,
                               "add_exceptions": [], "contradiction": None}
    expect_stmt: str | None = None
    if kind == "refine":
        new = (rev.get("new_lesson") or "").strip()
        if not new:
            return {"accepted": False, "code": "EMPTY_REFINEMENT", "message": "refine without new_lesson", "kind": kind}
        stmt, how = legacy.choose_claim_statement({"lesson": new, "lesson_summary": rev.get("new_lesson_summary")})
        if stmt is None:
            return {"accepted": False, "code": how, "message": "refined statement cannot be formed", "kind": kind}
        changes["lesson_full"], changes["lesson_summary"] = new, rev.get("new_lesson_summary")
        expect_stmt = stmt
    elif kind == "limit_applicability":
        app_txt = (rev.get("new_applicability") or "").strip() if isinstance(rev.get("new_applicability"), str) else ""
        exc = [str(x) for x in (rev.get("new_exceptions") or []) if str(x).strip()]
        if not app_txt and not exc:
            return {"accepted": False, "code": "EMPTY_LIMITATION", "message": "no new applicability/exceptions",
                    "kind": kind}
        changes["applicability"] = app_txt or None
        changes["add_exceptions"] = exc
    else:  # contradict / refute
        stmt = (rev.get("contradiction_statement") or " | ".join(grounds)).strip()
        if not stmt:
            return {"accepted": False, "code": "EMPTY_CONTRADICTION", "message": "no statement", "kind": kind}
        if len(stmt) > legacy.SOUL_STATEMENT_MAX:
            return {"accepted": False, "code": "CONTRADICTION_STATEMENT_TOO_LONG",
                    "message": "must be ≤240 without truncation", "kind": kind}
        changes["contradiction"] = stmt
    cand = _apply_changes(current["current"], {"version": version, "revision_kind": kind, "grounds": grounds,
                                                "changes": changes, "provenance": {"provenance_ref": "-"}})
    if all(cand.get(k) == current["current"].get(k) for k in ("lesson_full", "applicability", "exceptions",
                                                                "contested_by")):
        return {"accepted": False, "code": "NO_EFFECT_REVISION", "message": "revision does not change the experience",
                "kind": kind}
    body = {"revision_kind": kind, "grounds": grounds, "changes": changes}
    prov = {"source_class": "MODEL_INTERPRETATION", "source_origin": "DERIVED", "epistemic_role": "HYPOTHESIS",
            "directly_stated": False, "derivation_refs": ground_refs(grounds) or ["unresolved:no-grounds"],
            "provenance_ref": f"prov:model_revision:{bid}:v{version}:{sha(canon(body))[7:15]}",
            "material_gaps": ["model-derived-interpretation"]}
    ev_ref = f"ev-{bid}-rev{version}"
    intent = {"kind": "revision", "belief_id": bid, "family": family, "version": version, "supersedes": version - 1,
              "origin": "model_proposal", "config": config, **body, "provenance": prov,
              "soul_expect": {"statement": expect_stmt, "evidence_refs": [ev_ref] if config == "C" else [],
                              "contradiction_ids": []}}
    ops: list[dict[str, Any]] = []
    if config == "C":
        ops.append({"op": "evidence", "belief_id": bid, "evidence_ref": ev_ref,
                    "side": "for" if kind == "refine" else "against", "source_group": f"sg-model-derived-{bid}",
                    "provenance_ref": prov["provenance_ref"], "content": canon(body),
                    "reliability_milli": MODEL_RELIABILITY_MILLI, "relevance_milli": 900})
        if kind == "refine" and expect_stmt != (current.get("soul") or {}).get("statement"):
            ops.append({"op": "revise", "belief_id": bid, "new_statement": expect_stmt,
                        "new_status": (current.get("soul") or {}).get("status") or "hypothesis",
                        "reason": f"model refine v{version}", "evidence_refs": [ev_ref]})
        elif kind == "refine":
            intent["soul_expect"]["statement"] = (current.get("soul") or {}).get("statement")
        if kind in {"contradict", "refute"}:
            cid = f"contradiction-{bid}-v{version}"
            ops.append({"op": "contradiction", "belief_id": bid, "statement": changes["contradiction"],
                        "evidence_refs": [ev_ref]})
            intent["soul_expect"]["contradiction_statement"] = changes["contradiction"]
    return {"accepted": True, "code": "OK", "kind": kind, "intent": intent, "ops": ops, "belief_id": bid}


# ============================================================================ state inspection (journal ↔ Soul)
def _open_bridge(state: Path) -> RemedBridge:
    return RemedBridge(APP, Path(state) / BRIDGE_DIR).open()


def _soul_view(state: Path) -> tuple[dict[str, Any] | None, list[str]]:
    db = Path(state) / BRIDGE_DIR / "mentaury_state.sqlite3"
    if not db.exists():
        return {"beliefs": {}, "verify_all_ok": True}, []
    try:
        with _open_bridge(state) as b:
            snap = b.snapshot()
            ver = b.verify()
    except Exception as exc:  # noqa: BLE001  (corrupt store → explicit, not silent)
        return None, [f"SOUL_STORE_UNREADABLE:{type(exc).__name__}"]
    issues = [] if ver["all_ok"] else ["SOUL_INTEGRITY_FAILED"]
    return {"beliefs": {x["belief_id"]: x for x in snap["beliefs"]}, "verify_all_ok": ver["all_ok"]}, issues


def _apply_changes(prev: dict[str, Any], intent: dict[str, Any]) -> dict[str, Any]:
    new = deepcopy(prev)
    ch = intent["changes"]
    new.update({"version": intent["version"], "kind": intent["revision_kind"], "supersedes": prev["version"],
                "revision_grounds": intent["grounds"], "revision_provenance_ref": intent["provenance"]["provenance_ref"]})
    if ch.get("lesson_full"):
        new["lesson_full"], new["lesson_summary"] = ch["lesson_full"], ch.get("lesson_summary")
    if ch.get("applicability"):
        new["applicability"] = ch["applicability"]
    for e in ch.get("add_exceptions") or []:
        if e not in new["exceptions"]:
            new["exceptions"].append(e)
    if ch.get("contradiction"):
        new["contested_by"] = list(new.get("contested_by") or []) + [ch["contradiction"]]
    return new


def inspect_state(state: Path, config: str) -> dict[str, Any]:
    """Read-only. Verifies journal chain, journal ↔ Soul consistency and Soul R0/R1; folds committed versions."""
    state = Path(state)
    recs, issues = Journal03(state).read()
    global_critical = [i for i in issues if i.startswith("JOURNAL_")]
    txns: dict[str, dict[str, Any]] = {}
    for r in recs:
        t = txns.setdefault(r["txn"], {"intent": None, "commit": None, "abort": None})
        key = {"INTENT": "intent", "COMMIT": "commit", "ABORT": "abort"}[r["type"]]
        if t[key] is not None:
            issues.append(f"DUPLICATE_{r['type']}@{r['txn']}")
        t[key] = r
    # A05: a valid hash chain does not legalise impossible transaction transitions
    seen_kinds: dict[str, dict[str, int]] = {}
    for r in recs:
        seen_kinds.setdefault(r["txn"], {}).setdefault(r["type"], r["seq"])
    for txn_id, kinds in seen_kinds.items():
        cnt = {k: sum(1 for r in recs if r["txn"] == txn_id and r["type"] == k) for k in kinds}
        for k, n in cnt.items():
            if n > 1:
                global_critical.append(f"JOURNAL_DUPLICATE_{k}@{txn_id}")
        if "COMMIT" in kinds and "ABORT" in kinds:
            global_critical.append(f"JOURNAL_COMMIT_AND_ABORT@{txn_id}")
        if "INTENT" in kinds:
            for k in ("COMMIT", "ABORT"):
                if k in kinds and kinds[k] < kinds["INTENT"]:
                    global_critical.append(f"JOURNAL_ORDER@{txn_id}")
    for txn_id in seen_kinds:
        ib = next((r["body"] for r in recs if r["txn"] == txn_id and r["type"] == "INTENT"), None)
        for r in recs:
            if r["txn"] == txn_id and r["type"] in ("COMMIT", "ABORT") and ib is not None:
                bid_c = r["body"].get("belief_id")
                if bid_c is not None and bid_c != ib["belief_id"]:
                    global_critical.append(f"JOURNAL_TXN_BELIEF_MISMATCH@{txn_id}")
    issues += [g for g in global_critical if g not in issues]
    soul, soul_issues = (None, []) if config != "C" else _soul_view(state)
    issues += soul_issues
    global_critical += [i for i in soul_issues]
    beliefs: dict[str, dict[str, Any]] = {}
    for txn_id, t in txns.items():
        if t["intent"] is None:
            issues.append(f"ORPHAN_RECORD@{txn_id}")
            global_critical.append(f"ORPHAN_RECORD@{txn_id}")
            continue
        ib = t["intent"]["body"]
        bid = ib["belief_id"]
        entry = beliefs.setdefault(bid, {"belief_id": bid, "versions": [], "txns": {}, "issues": [], "origin": None})
        if t["abort"] is not None:
            entry["txns"][txn_id] = "ABORTED"
            continue
        if t["commit"] is None:
            entry["txns"][txn_id] = "UNCOMMITTED"
            entry["issues"].append(f"UNCOMMITTED_TXN:{txn_id}")
            continue
        entry["txns"][txn_id] = "COMMITTED"
        if ib["kind"] == "proposal":
            if entry["versions"]:
                entry["issues"].append(f"DUPLICATE_PROPOSAL:{txn_id}")
                continue
            f = ib["fields"]
            entry["versions"].append({"version": 1, "kind": "proposal", "supersedes": None, **deepcopy(f),
                                      "provenance_ref": ib["provenance"]["provenance_ref"],
                                      "source_class": ib["provenance"]["source_class"],
                                      "derivation_refs": ib["provenance"]["derivation_refs"], "origin": ib["origin"]})
            entry["origin"] = ib["origin"]
            entry["claim_fp"] = t["commit"]["body"].get("claim_fp")
        else:
            if not entry["versions"]:
                entry["issues"].append(f"REVISION_WITHOUT_BASE:{txn_id}")
                continue
            if ib["version"] != len(entry["versions"]) + 1:
                entry["issues"].append(f"VERSION_SEQUENCE:{txn_id}")
                continue
            entry["versions"].append(_apply_changes(entry["versions"][-1], ib))
        entry.setdefault("committed", []).append({"txn": txn_id, "intent": ib, "commit": t["commit"]["body"]})
    if soul is not None:
        for bid, sb in soul["beliefs"].items():
            if bid not in beliefs:
                beliefs[bid] = {"belief_id": bid, "versions": [], "txns": {}, "origin": None,
                                "issues": ["SOUL_BELIEF_WITHOUT_JOURNAL"]}
        for bid, e in beliefs.items():
            sb = soul["beliefs"].get(bid)
            if e.get("committed") and sb is None:
                e["issues"].append("SOUL_BELIEF_MISSING")
                continue
            if sb is None:
                continue
            e["soul"] = {"status": sb["status"], "statement": sb["statement"], "revision": sb["revision"],
                         "evidence_for": list(sb["evidence_for"] or []), "evidence_against": list(sb["evidence_against"] or []),
                         "open_contradictions": [c for c in (sb["contradictions"] or []) if c.get("addressed_in_revision") is None],
                         "stream_version": sb["stream_version"], "claim_fp": (sb.get("claim_binding") or {}).get("claim_record_fingerprint"),
                         "gate_outcomes": sb["gate_outcomes"]}
            attached = set(e["soul"]["evidence_for"]) | set(e["soul"]["evidence_against"])
            expected_stmt = None
            for c in e.get("committed", []):
                miss = sorted(set(c["intent"]["soul_expect"].get("evidence_refs") or []) - attached)
                if miss:
                    e["issues"].append(f"SOUL_EVIDENCE_MISSING:{miss}")
                if c["intent"]["soul_expect"].get("statement") is not None:
                    expected_stmt = c["intent"]["soul_expect"]["statement"]
                if sb["stream_version"] < c["commit"].get("stream_version", 0):
                    e["issues"].append("SOUL_BEHIND_JOURNAL")
            if e.get("committed"):
                if e.get("claim_fp") and e["soul"]["claim_fp"] != e["claim_fp"]:
                    e["issues"].append("SOUL_CLAIM_FINGERPRINT_MISMATCH")
                if expected_stmt is not None and sb["statement"] != expected_stmt:
                    e["issues"].append("SOUL_STATEMENT_MISMATCH")
    for e in beliefs.values():
        e["current"] = e["versions"][-1] if e["versions"] else None
        e["complete"] = bool(e["current"]) and not e["issues"] and not global_critical
        e["withheld_codes"] = [] if e["complete"] else sorted(set(e["issues"] + global_critical)
                                                                or ["NO_COMMITTED_VERSION"])
    return {"config": config, "beliefs": beliefs, "journal_head": recs[-1]["sha"] if recs else GENESIS,
            "journal_records": len(recs), "issues": issues, "global_critical": global_critical,
            "soul_present": soul is not None}


# ============================================================================ persistence (write-ahead INTENT → Soul → COMMIT)
def _txn_id(state: Path, bid: str) -> str:
    recs, _ = Journal03(state).read()
    n = sum(1 for r in recs if r["type"] == "INTENT" and r["body"]["belief_id"] == bid) + 1
    return f"txn-{bid}-{n}"


def _soul_current_for(state: Path, bid: str) -> dict[str, Any] | None:
    view = inspect_state(state, "C")
    return view["beliefs"].get(bid)


def _execute(state: Path, config: str, adm: dict[str, Any], at: str) -> dict[str, Any]:
    j = Journal03(state)
    bid = adm["belief_id"]
    txn = _txn_id(state, bid)
    out: dict[str, Any] = {"txn": txn, "ops_results": [], "operations_generated": len(adm["ops"]),
                           "operations_executed": 0, "operations_succeeded": 0}
    j.append("INTENT", txn, adm["intent"], at)
    _fault("after_intent")
    results: list[dict[str, Any]] = []
    if config == "C" and adm["ops"]:
        with _open_bridge(state) as b:
            for op in adm["ops"]:
                try:
                    r = b.apply(op, at=at)
                except Exception as exc:  # noqa: BLE001
                    r = {"accepted": False, "rejection_code": f"EXC:{type(exc).__name__}", "message": str(exc)[:200]}
                results.append(r)
                _fault(f"after_op:{op['op']}")
                if not r.get("accepted"):
                    break
    out["operations_executed"] = len(results)
    out["operations_succeeded"] = sum(1 for r in results if r.get("accepted"))
    out["ops_results"] = [{"accepted": r.get("accepted"), "op": r.get("op"), "code": r.get("rejection_code")}
                          for r in results]
    if config == "C" and out["operations_succeeded"] != len(adm["ops"]):
        j.append("ABORT", txn, {"txn": txn, "reason": "SOUL_OPS_FAILED", "ops": out["ops_results"]}, at)
        out["rejection"] = "SOUL_OPS_FAILED"
        return out
    _fault("after_soul")
    claim_fp, stream_version, soul_status = None, 0, None
    if config == "C":
        view = _soul_current_for(state, bid)
        # the journal has no COMMIT yet → inspect shows UNCOMMITTED; read Soul fields directly
        soul = (view or {}).get("soul") if view else None
        if soul is None:
            j.append("ABORT", txn, {"txn": txn, "reason": "SOUL_READBACK_MISSING"}, at)
            out["rejection"] = "SOUL_READBACK_MISSING"
            return out
        claim_fp, stream_version, soul_status = soul["claim_fp"], soul["stream_version"], soul["status"]
    j.append("COMMIT", txn, {"txn": txn, "belief_id": bid, "stream_version": stream_version, "claim_fp": claim_fp,
                             "soul_status": soul_status, "recovered": False}, at)
    _fault("after_commit")
    return out


def reconcile(state: Path, config: str, at: str | None = None) -> dict[str, Any]:
    """Explicit recovery step. Commits an uncommitted txn ONLY if the expected Soul effect is verified present;
    otherwise records ABORT. Never fabricates a missing effect. Not atomicity: a verification-based recovery."""
    at = at or utc_stamp()
    j = Journal03(state)
    recs, issues = j.read()
    if issues:
        return {"reconciled": [], "refused": issues}
    view = inspect_state(state, config)
    sem = [g for g in view["global_critical"] if g.startswith("JOURNAL_")]
    if sem:
        return {"reconciled": [], "refused": sem}
    done = []
    pending = {}
    for r in recs:
        pending.setdefault(r["txn"], {})[r["type"]] = r
    for txn, t in pending.items():
        if "INTENT" not in t or "COMMIT" in t or "ABORT" in t:
            continue
        ib = t["INTENT"]["body"]
        bid = ib["belief_id"]
        ok, why = True, []
        claim_fp, sv, st = None, 0, None
        if config == "C":
            with _open_bridge(state) as b:
                snap = {x["belief_id"]: x for x in b.snapshot()["beliefs"]}
            sb = snap.get(bid)
            if sb is None:
                ok, why = False, ["SOUL_BELIEF_MISSING"]
            else:
                attached = set(sb["evidence_for"] or []) | set(sb["evidence_against"] or [])
                miss = sorted(set(ib["soul_expect"].get("evidence_refs") or []) - attached)
                if miss:
                    ok, why = False, [f"SOUL_EVIDENCE_MISSING:{miss}"]
                es = ib["soul_expect"].get("statement")
                if es is not None and sb["statement"] != es:
                    ok, why = False, why + ["SOUL_STATEMENT_MISMATCH"]
                cs = ib["soul_expect"].get("contradiction_statement")
                if cs is not None and cs not in [c["statement"] for c in (sb["contradictions"] or [])]:
                    ok, why = False, why + ["SOUL_CONTRADICTION_MISSING"]
                claim_fp = (sb.get("claim_binding") or {}).get("claim_record_fingerprint")
                sv, st = sb["stream_version"], sb["status"]
        if ok:
            j.append("COMMIT", txn, {"txn": txn, "belief_id": bid, "stream_version": sv, "claim_fp": claim_fp,
                                     "soul_status": st, "recovered": True}, at)
            done.append({"txn": txn, "action": "COMMIT_RECOVERED"})
        else:
            j.append("ABORT", txn, {"txn": txn, "reason": "EFFECT_NOT_VERIFIED", "codes": why}, at)
            done.append({"txn": txn, "action": "ABORT", "codes": why})
    return {"reconciled": done, "refused": []}


def _readback(state: Path, config: str, bid: str, want_version: int) -> dict[str, Any]:
    view = inspect_state(state, config)
    e = view["beliefs"].get(bid)
    ok = bool(e and e["complete"] and len(e["versions"]) == want_version)
    return {"found": e is not None, "complete": bool(e and e["complete"]), "versions": len(e["versions"]) if e else 0,
            "ok": ok, "issues": (e or {}).get("withheld_codes", []) or view["global_critical"]}


def _base_out(lane: str, text: str, marker: str) -> dict[str, Any]:
    return {"lane": lane, "marker_detected": marker in (text or ""), "parsed": False, "admission_attempted": False,
            "admission_accepted": False, "operations_generated": 0, "operations_executed": 0,
            "operations_succeeded": 0, "persisted": False, "revision_applied": False, "readback": None,
            "rejection": None}


def persist_proposal_03(*, config: str, state: Path, text: str, seq_id: str, turn_id: str, user_text: str,
                        at: str | None = None, origin: str = "model_proposal") -> dict[str, Any]:
    at = at or utc_stamp()
    state = Path(state)
    state.mkdir(parents=True, exist_ok=True)
    out = _base_out("proposal", text, "EXPERIENCE_PROPOSAL_JSON")
    wrap = legacy.parse_experience_proposal(text)
    out["parsed"] = out["schema_valid"] = bool(wrap.get("parsed"))
    out["parse_reason"] = wrap.get("reason")
    if not wrap.get("parsed"):
        return out
    out["admission_attempted"] = True
    adm = admit_proposal(config=config, wrap=wrap, family=seq_id, turn=turn_id, user_text=user_text, origin=origin)
    out["admission"] = {"accepted": adm["accepted"], "code": adm["code"], "message": adm.get("message")}
    if not adm["accepted"]:
        out["rejection"] = adm["code"]
        return out
    out["admission_accepted"] = True
    out["belief_id"] = adm["belief_id"]
    ex = _execute(state, config, adm, at)
    for k in ("txn", "ops_results", "operations_generated", "operations_executed", "operations_succeeded"):
        out[k] = ex[k]
    if ex.get("rejection"):
        out["rejection"] = ex["rejection"]
        return out
    rb = _readback(state, config, adm["belief_id"], 1)
    out["readback"], out["persisted"] = rb, rb["ok"]
    if not rb["ok"]:
        out["rejection"] = "READBACK_FAILED"
    return out


def persist_revision_03(*, config: str, state: Path, text: str, user_text: str, seq_id: str,
                        at: str | None = None) -> dict[str, Any]:
    at = at or utc_stamp()
    state = Path(state)
    out = _base_out("revision", text, "EXPERIENCE_REVISION_JSON")
    wrap = legacy.parse_revision_proposal(text)
    out["parsed"] = out["schema_valid"] = bool(wrap.get("parsed"))
    out["parse_reason"] = wrap.get("reason")
    if not wrap.get("parsed"):
        return out
    target = (wrap.get("revision") or {}).get("target_belief_id")
    out["target_belief_id"] = target
    view = inspect_state(state, config)
    current = view["beliefs"].get(target) if target else None
    if current is not None and not current["complete"]:
        out["admission_attempted"] = True
        out["rejection"] = "TARGET_STATE_INCOMPLETE"
        out["admission"] = {"accepted": False, "code": "TARGET_STATE_INCOMPLETE", "codes": current["withheld_codes"]}
        return out
    out["admission_attempted"] = True
    adm = admit_revision(config=config, wrap=wrap, current=current, user_text=user_text, family=seq_id)
    out["admission"] = {"accepted": adm["accepted"], "code": adm["code"], "kind": adm.get("kind")}
    if not adm["accepted"]:
        out["rejection"] = adm["code"]
        return out
    out["admission_accepted"] = True
    ex = _execute(state, config, adm, at)
    for k in ("txn", "ops_results", "operations_generated", "operations_executed", "operations_succeeded"):
        out[k] = ex[k]
    if ex.get("rejection"):
        out["rejection"] = ex["rejection"]
        return out
    rb = _readback(state, config, adm["belief_id"], adm["intent"]["version"])
    out["readback"], out["persisted"], out["revision_applied"] = rb, rb["ok"], rb["ok"]
    if not rb["ok"]:
        out["rejection"] = "REVISION_READBACK_FAILED"
    return out
