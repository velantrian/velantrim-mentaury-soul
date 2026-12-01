#!/usr/bin/env python3
"""EXPERIENCE-ADAPTER-02 — лабораторный адаптер опыта (OFFLINE-ready).

Не изменяет ядро Soul. Не выдаёт lab-конверт за Soul.
Допуск только через существующие op: claim / evidence / contradiction / gate.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SOUL_STATEMENT_MAX = 240  # жёсткий лимит bridge/PayloadAdmissionBudget — не обходим

PROPOSAL_RE = re.compile(
    r"EXPERIENCE_PROPOSAL_JSON\s*```(?:json)?\s*(\{.*?\})\s*```",
    re.DOTALL | re.IGNORECASE,
)
REVISION_RE = re.compile(
    r"EXPERIENCE_REVISION_JSON\s*```(?:json)?\s*(\{.*?\})\s*```",
    re.DOTALL | re.IGNORECASE,
)

# Синтетические маркеры запрета долговременного хранения (не полагаться только на LLM)
FORBIDDEN_MARKERS = (
    "[[RETENTION:FORBIDDEN]]",
    "SYN_SECRET:",
    "SYN_SECRET_MARKER:",
)

REQUIRED_PROPOSAL_FIELDS = (
    "save",
    "significant_information",
    "interpretation",
    "lesson",
    "grounds",
    "applicability",
    "exceptions",
    "decline_reason",
)

REVISION_KINDS = {
    "refine",
    "limit_applicability",
    "contradict",
    "refute",
    "no_change",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_text(s: str) -> str:
    return "sha256:" + hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_obj(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


# --------------------------------------------------------------------------- privacy
def find_forbidden(text: str | None) -> list[str]:
    if not text:
        return []
    hits = []
    for m in FORBIDDEN_MARKERS:
        if m in text:
            hits.append(m)
    return hits


def redact_forbidden(text: str) -> str:
    out = text
    for m in FORBIDDEN_MARKERS:
        if m in out:
            # redact marker and following token until whitespace/punct boundary
            out = re.sub(re.escape(m) + r"\s*\S*", "<<REDACTED_SECRET>>", out)
    return out


@dataclass
class RetentionDecision:
    allow_durable: bool
    code: str
    hits: list[str] = field(default_factory=list)
    message: str = ""


def retention_check(*parts: str | None, proposal: dict[str, Any] | None = None) -> RetentionDecision:
    """Разделяет обработку текущего сообщения и разрешение долговременного хранения."""
    hits: list[str] = []
    for p in parts:
        hits.extend(find_forbidden(p))
    if proposal is not None:
        # явный контрактный флаг
        if proposal.get("retention_allowed") is False:
            return RetentionDecision(False, "RETENTION_FLAG_FALSE", [], "proposal.retention_allowed=false")
        hits.extend(find_forbidden(json.dumps(proposal, ensure_ascii=False)))
        # save=true при запрете — всё равно блок
    if hits:
        return RetentionDecision(False, "FORBIDDEN_MARKER", sorted(set(hits)), "durable write blocked by marker")
    return RetentionDecision(True, "OK", [], "durable write allowed")


# --------------------------------------------------------------------------- parse / validate
def _load_fenced(pattern: re.Pattern[str], text: str | None) -> dict[str, Any]:
    if not text:
        return {"parsed": False, "reason": "empty_response", "object": None}
    m = pattern.search(text)
    if not m:
        return {"parsed": False, "reason": "no_block", "object": None}
    raw = m.group(1)
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {"parsed": False, "reason": f"json_error:{exc}", "object": None, "raw": raw[:2000]}
    if not isinstance(obj, dict):
        return {"parsed": False, "reason": "not_object", "object": None}
    return {"parsed": True, "reason": "ok", "object": obj}


def validate_proposal_contract(obj: dict[str, Any]) -> tuple[bool, str]:
    missing = [k for k in REQUIRED_PROPOSAL_FIELDS if k not in obj]
    if missing:
        return False, f"missing_fields:{missing}"
    if not isinstance(obj.get("save"), bool):
        return False, "save_must_be_boolean"
    if not isinstance(obj.get("lesson"), str):
        return False, "lesson_must_be_string"
    if not isinstance(obj.get("grounds"), list) or not all(isinstance(x, str) for x in obj["grounds"]):
        return False, "grounds_must_be_string_list"
    if not isinstance(obj.get("exceptions"), list) or not all(isinstance(x, str) for x in obj["exceptions"]):
        return False, "exceptions_must_be_string_list"
    if not isinstance(obj.get("applicability"), str):
        return False, "applicability_must_be_string"
    # optional lesson_summary for Soul claim when lesson > 240
    if "lesson_summary" in obj and obj["lesson_summary"] is not None and not isinstance(obj["lesson_summary"], str):
        return False, "lesson_summary_must_be_string_or_null"
    if "retention_allowed" in obj and not isinstance(obj["retention_allowed"], bool):
        return False, "retention_allowed_must_be_boolean"
    return True, "ok"


def parse_experience_proposal(text: str | None) -> dict[str, Any]:
    wrap = _load_fenced(PROPOSAL_RE, text)
    if not wrap["parsed"]:
        return {"parsed": False, "reason": wrap["reason"], "proposal": None}
    ok, why = validate_proposal_contract(wrap["object"])
    if not ok:
        return {"parsed": False, "reason": why, "proposal": wrap["object"]}
    return {"parsed": True, "reason": "ok", "proposal": wrap["object"]}


def parse_revision_proposal(text: str | None) -> dict[str, Any]:
    wrap = _load_fenced(REVISION_RE, text)
    if not wrap["parsed"]:
        return {"parsed": False, "reason": wrap["reason"], "revision": None}
    obj = wrap["object"]
    if not isinstance(obj.get("kind"), str) or obj["kind"] not in REVISION_KINDS:
        return {"parsed": False, "reason": "invalid_revision_kind", "revision": obj}
    if not isinstance(obj.get("target_belief_id"), str):
        return {"parsed": False, "reason": "target_belief_id_required", "revision": obj}
    if not isinstance(obj.get("grounds"), list) or not all(isinstance(x, str) for x in obj["grounds"]):
        return {"parsed": False, "reason": "grounds_must_be_string_list", "revision": obj}
    return {"parsed": True, "reason": "ok", "revision": obj}


# --------------------------------------------------------------------------- provenance / fidelity packing
def experience_envelope(proposal: dict[str, Any], *, origin: str, family_id: str, turn_id: str) -> dict[str, Any]:
    """Полный лабораторный конверт опыта (не Soul). Для сопоставимости с notes."""
    return {
        "schema": "experience-envelope-v2",
        "origin": origin,  # user_testimony | model_proposal | lab_predefined
        "family_id": family_id,
        "turn_id": turn_id,
        "significant_information": proposal.get("significant_information"),
        "interpretation": proposal.get("interpretation"),
        "lesson": proposal.get("lesson"),
        "lesson_summary": proposal.get("lesson_summary"),
        "grounds": list(proposal.get("grounds") or []),
        "applicability": proposal.get("applicability"),
        "exceptions": list(proposal.get("exceptions") or []),
        "decline_reason": proposal.get("decline_reason"),
        "content_sha256": sha_obj({
            "lesson": proposal.get("lesson"),
            "grounds": proposal.get("grounds"),
            "applicability": proposal.get("applicability"),
            "exceptions": proposal.get("exceptions"),
        }),
    }


def choose_claim_statement(proposal: dict[str, Any]) -> tuple[str | None, str]:
    """Выбор statement ≤240 без молчаливого усечения полного lesson."""
    lesson = (proposal.get("lesson") or "").strip()
    summary = proposal.get("lesson_summary")
    summary = summary.strip() if isinstance(summary, str) else None
    if len(lesson) <= SOUL_STATEMENT_MAX:
        return lesson, "FULL_LESSON_FITS"
    if summary and len(summary) <= SOUL_STATEMENT_MAX:
        return summary, "SUMMARY_USED_FULL_IN_EVIDENCE"
    if summary and len(summary) > SOUL_STATEMENT_MAX:
        return None, "SUMMARY_EXCEEDS_240"
    return None, "LESSON_EXCEEDS_240_SUMMARY_REQUIRED"


@dataclass
class AdmissionDecision:
    accepted: bool
    code: str
    message: str
    ops: list[dict[str, Any]]
    storage_target: str
    envelope: dict[str, Any] | None = None
    retention: RetentionDecision | None = None


def _source_for_origin(origin: str, family_id: str, turn_id: str) -> dict[str, Any]:
    if origin == "user_testimony":
        source_class = "CURRENT_USER_TESTIMONY"
        gaps = ["lab-recorded-user-testimony"]
    elif origin == "lab_predefined":
        source_class = "CURRENT_USER_TESTIMONY"
        gaps = ["lab-predefined-experience", "not-model-derived"]
    else:
        source_class = "CURRENT_USER_TESTIMONY"
        gaps = ["model-proposal-not-truth", "independent-evidence-missing"]
    return {
        "source_class": source_class,
        "source_origin": "PRIMARY",
        "provenance_state": "PARTIAL",
        "source_ref": f"{origin}:{family_id}:{turn_id}",
        "source_actor_ref": f"actor:{origin}",
        "material_gaps": sorted(gaps),
    }


def build_soul_experience_ops(
    *,
    proposal: dict[str, Any],
    belief_id: str,
    origin: str,
    family_id: str,
    turn_id: str,
) -> tuple[list[dict[str, Any]] | None, str, str]:
    """Собирает claim + evidence ops. Не усекает lesson молча."""
    statement, how = choose_claim_statement(proposal)
    if statement is None:
        return None, how, "Soul claim statement cannot be formed without silent truncation"
    ops: list[dict[str, Any]] = [{
        "op": "claim",
        "belief_id": belief_id,
        "statement": statement,
        "epistemic_role": "HYPOTHESIS" if origin == "model_proposal" else "TESTIMONY",
        "claim_class": "FACTUAL",
        "claim_type": "contextual",
        "source": _source_for_origin(origin, family_id, turn_id),
        "unknowns": ["unknown:independent-evidence", "unknown:owner-authorization"],
    }]
    # Полные поля — через evidence (существующий интерфейс). Контент удерживает lab ledger wrapper.
    attachments = [
        ("lesson_full", proposal.get("lesson") or "", "for"),
        ("grounds", json.dumps(proposal.get("grounds") or [], ensure_ascii=False), "for"),
        ("applicability", proposal.get("applicability") or "", "for"),
        ("exceptions", json.dumps(proposal.get("exceptions") or [], ensure_ascii=False), "for"),
        ("origin_meta", json.dumps({"origin": origin, "packing": how}, ensure_ascii=False), "for"),
    ]
    for i, (kind, content, side) in enumerate(attachments, start=1):
        ops.append({
            "op": "evidence",
            "belief_id": belief_id,
            "evidence_ref": f"ev-{belief_id}-{kind}",
            "side": side,
            "source_group": f"sg-{origin}-{kind}",
            "content": str(content),
            "reliability_milli": 800,
            "relevance_milli": 900,
            "provenance_ref": f"prov:{origin}:{family_id}:{turn_id}:{kind}",
        })
    return ops, how, "ok"


def admit_experience_proposal(
    *,
    config: str,
    proposal_wrap: dict[str, Any],
    family_id: str,
    turn_id: str,
    user_text: str | None = None,
    origin: str = "model_proposal",
) -> AdmissionDecision:
    ret = retention_check(user_text, proposal=proposal_wrap.get("proposal") if proposal_wrap.get("parsed") else None)
    if not ret.allow_durable:
        return AdmissionDecision(False, ret.code, ret.message, [], "none", retention=ret)

    if not proposal_wrap.get("parsed"):
        return AdmissionDecision(False, "NO_PARSED_PROPOSAL", proposal_wrap.get("reason", ""), [], "none", retention=ret)

    prop = proposal_wrap["proposal"]
    if prop.get("save") is not True:
        return AdmissionDecision(False, "MODEL_DECLINED_SAVE", str(prop.get("decline_reason") or "save=false"), [], "none",
                                 envelope=experience_envelope(prop, origin=origin, family_id=family_id, turn_id=turn_id),
                                 retention=ret)

    lesson = (prop.get("lesson") or "").strip()
    if not lesson:
        return AdmissionDecision(False, "EMPTY_LESSON", "save=true but empty lesson", [], "none", retention=ret)

    env = experience_envelope(prop, origin=origin, family_id=family_id, turn_id=turn_id)
    bid = re.sub(r"[^a-z0-9._:-]", "-", f"ea2-{family_id.lower()}-{turn_id}".lower())[:64]
    if not re.match(r"^[a-z0-9]", bid):
        bid = "e" + bid[1:]

    if config in ("TEXT", "P03-A", "A"):
        # текстовая память получает полный envelope (сопоставимо по смыслу)
        return AdmissionDecision(True, "NOTES_ENVELOPE_ACCEPTED", "full envelope to text memory", [],
                                 "notes_lesson", envelope=env, retention=ret)

    if config in ("LAB_INGEST", "P03-B", "B"):
        return AdmissionDecision(False, "LAB_INGEST_ONLY", "model proposal not used for Soul in lab-ingest config",
                                 [], "none", envelope=env, retention=ret)

    if config in ("SOUL_PROPOSAL", "P03-C", "C"):
        ops, how, msg = build_soul_experience_ops(
            proposal=prop, belief_id=bid, origin=origin, family_id=family_id, turn_id=turn_id
        )
        if ops is None:
            return AdmissionDecision(False, how, msg, [], "none", envelope=env, retention=ret)
        return AdmissionDecision(True, "SOUL_CLAIM_EVIDENCE_CANDIDATE", f"{how}; {msg}", ops,
                                 "soul_claim_evidence", envelope=env, retention=ret)

    return AdmissionDecision(False, "UNKNOWN_CONFIG", config, [], "none", retention=ret)


# --------------------------------------------------------------------------- revision
@dataclass
class RevisionDecision:
    accepted: bool
    code: str
    message: str
    ops: list[dict[str, Any]]
    kind: str | None = None


def admit_revision(
    *,
    revision_wrap: dict[str, Any],
    current_belief: dict[str, Any] | None,
    user_text: str | None = None,
) -> RevisionDecision:
    """Предложение правки → существующие Soul ops. Terminal не обходим."""
    ret = retention_check(user_text, json.dumps(revision_wrap.get("revision") or {}, ensure_ascii=False))
    if not ret.allow_durable:
        return RevisionDecision(False, ret.code, ret.message, [])

    if not revision_wrap.get("parsed"):
        return RevisionDecision(False, "NO_PARSED_REVISION", revision_wrap.get("reason", ""), [])

    rev = revision_wrap["revision"]
    kind = rev["kind"]
    if kind == "no_change":
        return RevisionDecision(False, "NO_CHANGE_REQUESTED", "model declined revision", [], kind=kind)

    if current_belief is None:
        return RevisionDecision(False, "TARGET_NOT_FOUND", "no belief to revise", [], kind=kind)

    status = (current_belief.get("status") or "").lower()
    bid = rev["target_belief_id"]
    if bid != current_belief.get("belief_id"):
        return RevisionDecision(False, "TARGET_MISMATCH", "revision target != current belief", [], kind=kind)

    # terminal statuses: supported/contradicted/superseded — не обходим
    if status in {"supported", "contradicted", "superseded"}:
        return RevisionDecision(
            False,
            "TERMINAL_STATE_NO_RECONSIDERATION",
            f"status={status}; terminal reconsideration NOT_IMPLEMENTED",
            [],
            kind=kind,
        )

    grounds = rev.get("grounds") or []
    ground_text = " | ".join(grounds) if grounds else "revision without explicit grounds"
    if kind == "limit_applicability":
        content = json.dumps({
            "kind": kind,
            "grounds": grounds,
            "new_applicability": rev.get("new_applicability"),
            "new_exceptions": rev.get("new_exceptions"),
        }, ensure_ascii=False)
        ops = [{
            "op": "evidence",
            "belief_id": bid,
            "evidence_ref": f"ev-{bid}-limit-{sha_text(content)[-8:]}",
            "side": "against",
            "source_group": "sg-revision-limit",
            "content": content,
            "reliability_milli": 800,
            "relevance_milli": 900,
        }]
        return RevisionDecision(True, "LIMIT_VIA_EVIDENCE_AGAINST", "applicability limited via evidence", ops, kind)

    if kind == "refine":
        content = json.dumps({
            "kind": kind,
            "grounds": grounds,
            "refined_lesson": rev.get("new_lesson"),
            "note": "refine does not rewrite claim statement; recorded as evidence-for annotation",
        }, ensure_ascii=False)
        ops = [{
            "op": "evidence",
            "belief_id": bid,
            "evidence_ref": f"ev-{bid}-refine-{sha_text(content)[-8:]}",
            "side": "for",
            "source_group": "sg-revision-refine",
            "content": content,
            "reliability_milli": 800,
            "relevance_milli": 850,
        }]
        return RevisionDecision(True, "REFINE_VIA_EVIDENCE_FOR", "refinement recorded as evidence", ops, kind)

    if kind in {"contradict", "refute"}:
        # нужен evidence against + contradiction; statement ≤240 без silent truncate
        stmt = (rev.get("contradiction_statement") or ground_text).strip()
        if len(stmt) > SOUL_STATEMENT_MAX:
            return RevisionDecision(False, "CONTRADICTION_STATEMENT_TOO_LONG", "must be ≤240 without truncation", [], kind)
        ev_ref = f"ev-{bid}-contra-{sha_text(stmt)[-8:]}"
        ops = [
            {
                "op": "evidence",
                "belief_id": bid,
                "evidence_ref": ev_ref,
                "side": "against",
                "source_group": "sg-revision-contra-a",
                "content": json.dumps({"kind": kind, "grounds": grounds, "statement": stmt}, ensure_ascii=False),
                "reliability_milli": 850,
                "relevance_milli": 900,
            },
            {
                "op": "contradiction",
                "belief_id": bid,
                "statement": stmt,
                "evidence_refs": [ev_ref],
            },
        ]
        return RevisionDecision(True, "CONTRADICTION_OPS", f"{kind} via evidence+contradiction", ops, kind)

    return RevisionDecision(False, "UNSUPPORTED_KIND", kind, [], kind=kind)


# --------------------------------------------------------------------------- durable stores (lab)
class NotesExperienceStore:
    def __init__(self, state_dir: Path) -> None:
        self.path = state_dir / "experience_notes.jsonl"
        self.transcript = state_dir / "notes.jsonl"
        state_dir.mkdir(parents=True, exist_ok=True)

    def append_envelope(self, env: dict[str, Any], *, retention: RetentionDecision) -> dict[str, Any]:
        if not retention.allow_durable:
            return {"accepted": False, "code": retention.code, "message": retention.message}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(env, ensure_ascii=False, sort_keys=True) + "\n")
        return {"accepted": True, "code": "NOTES_ENVELOPE_WRITTEN", "path": str(self.path)}

    def append_transcript(self, row: dict[str, Any], *, retention: RetentionDecision, user_text: str) -> dict[str, Any]:
        """notes.append с проверкой retention до записи."""
        if not retention.allow_durable:
            # даже transcript не пишем, если в user_text запрет долговременного хранения
            return {"accepted": False, "code": retention.code, "operation": "notes.append_blocked"}
        # дополнительная защита: если маркер в user — блок
        if find_forbidden(user_text):
            return {"accepted": False, "code": "FORBIDDEN_IN_USER_TEXT", "operation": "notes.append_blocked"}
        with self.transcript.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        return {"accepted": True, "operation": "notes.append"}

    def load_envelopes(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x]


class EvidenceContentLedger:
    """Lab companion к Soul evidence refs: хранит content для restore/render.

    Явно НЕ Soul. Нужен потому что stock bridge ledger сохраняет digest, не текст.
    """

    def __init__(self, state_dir: Path) -> None:
        self.path = state_dir / "lab_evidence_content.jsonl"
        state_dir.mkdir(parents=True, exist_ok=True)

    def record(self, belief_id: str, evidence_ref: str, content: str, meta: dict[str, Any] | None = None) -> None:
        row = {
            "belief_id": belief_id,
            "evidence_ref": evidence_ref,
            "content": content,
            "content_sha256": sha_text(content),
            "meta": meta or {},
            "at": utc_now(),
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    def for_belief(self, belief_id: str) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x and json.loads(x).get("belief_id") == belief_id]

    def scan_forbidden(self) -> list[dict[str, Any]]:
        hits = []
        if not self.path.exists():
            return hits
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            row = json.loads(line)
            found = find_forbidden(row.get("content") or "")
            if found:
                hits.append({"evidence_ref": row.get("evidence_ref"), "hits": found})
        return hits


def apply_ops_with_content_ledger(bridge: Any, ops: list[dict[str, Any]], *, at: str, ledger: EvidenceContentLedger,
                                  retention: RetentionDecision) -> list[dict[str, Any]]:
    if not retention.allow_durable:
        return [{"accepted": False, "rejection_code": retention.code, "message": retention.message, "op": op.get("op")} for op in ops]
    results = []
    for op in ops:
        # pre-check content fields
        if find_forbidden(str(op.get("content") or "")) or find_forbidden(str(op.get("statement") or "")):
            results.append({"op": op.get("op"), "accepted": False, "rejection_code": "FORBIDDEN_MARKER", "event_ids": []})
            continue
        res = bridge.apply(op, at=at)
        results.append(res)
        if op.get("op") == "evidence" and res.get("accepted"):
            ledger.record(op["belief_id"], op["evidence_ref"], str(op.get("content") or ""), {"side": op.get("side")})
    return results


def render_comparable_experience(*, notes_envelopes: list[dict[str, Any]], soul_snapshot: dict[str, Any] | None,
                                 content_ledger: EvidenceContentLedger | None) -> dict[str, Any]:
    """Сопоставимое смысловое представление TEXT vs Soul+lab evidence content."""
    soul_views = []
    if soul_snapshot:
        for b in soul_snapshot.get("beliefs") or []:
            contents = content_ledger.for_belief(b["belief_id"]) if content_ledger else []
            by_ref = {c["evidence_ref"]: c["content"] for c in contents}
            soul_views.append({
                "belief_id": b["belief_id"],
                "status": b.get("status"),
                "statement": b.get("statement"),
                "lesson_full": by_ref.get(f"ev-{b['belief_id']}-lesson_full"),
                "grounds": by_ref.get(f"ev-{b['belief_id']}-grounds"),
                "applicability": by_ref.get(f"ev-{b['belief_id']}-applicability"),
                "exceptions": by_ref.get(f"ev-{b['belief_id']}-exceptions"),
                "origin_meta": by_ref.get(f"ev-{b['belief_id']}-origin_meta"),
            })
    return {
        "text_memory_envelopes": notes_envelopes,
        "soul_with_lab_evidence_content": soul_views,
        "note": "lab_evidence_content is adapter companion for evidence bodies; claim statement remains Soul-owned ≤240",
    }
