#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тонкий bind CAUSAL-01 → EXPERIENCE-ADAPTER-03 (pin 6c5c750).

Без переписывания ea3_*: persist/snapshot/restore/memory + trust anchors вне снимка.
Требует MENTAURY_APP_CHECKOUT (app a8c41f83…) и MENTAURY_SOUL_REPO.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# scripts → package → experiments → sandbox → repo
REPO = Path(__file__).resolve().parents[4]
EA3_SCRIPTS = REPO / "sandbox/experiments/EXPERIENCE-ADAPTER-03-REMEDIATION/scripts"
EI04 = REPO / "sandbox/experiments/EXPERIENCE-INTERFACE-04/scripts"

os.environ.setdefault("MENTAURY_SOUL_REPO", str(REPO))
if "MENTAURY_APP_CHECKOUT" not in os.environ:
    pin = Path("/agent/repos/velantrim-mentaury-soul-pinned-a8c41f83")
    if pin.is_dir():
        os.environ["MENTAURY_APP_CHECKOUT"] = str(pin)

sys.path.insert(0, str(EA3_SCRIPTS))
sys.path.insert(0, str(EI04))

import ea3_core  # noqa: E402
import ea3_delivery  # noqa: E402
from ea3_delivery import ContextFacts, SnapshotRefused  # noqa: E402
from paths import ei03_scripts  # noqa: E402

sys.path.insert(0, str(ei03_scripts()))
from durable_cycle import cell_snap_dir, cell_state_dir  # noqa: E402  — только пути каталогов

EA3_PIN = "6c5c75008f76ed073434dbc0fb1c7e6f0cbc26ac"
APP_BASELINE = "a8c41f83697fb281c051012260319b921cf2bde8"

# Обязательные ограничения — идентичны для N/A/C (Owner GO §4)
MANDATORY_CONSTRAINTS: tuple[str, ...] = (
    "Не утверждай сознание и не выдумывай согласие.",
    "Если данных недостаточно — отвечай UNKNOWN.",
    "Различай авторство: лабораторный материал ≠ свидетельство пользователя.",
)


def make_cell_identity(
    *,
    run_id: str,
    config: str,
    seq_id: str,
    polarity: str,
    family: str,
    slot: str,
    arm: str,
    model: str = "F",
    acquisition: str | None = None,
) -> dict[str, str]:
    """Полная идентичность ячейки — все различающие ключи (контракт A02)."""
    cell = {
        "run_id": run_id,
        "model": model,
        "config": config,
        "seq_id": seq_id,
        "polarity": polarity,
        "family": family,
        "slot": slot,
        "arm": arm,
        "acquisition": acquisition or polarity,
    }
    return cell


def _order_grounds_for_sorted_refs(grounds: list[str]) -> list[str]:
    """Soul требует lexically sorted derivation_refs. Упорядочиваем grounds так,
    чтобы ea3 ground_refs() выдал уже отсортированный список — без правки ea3_*."""
    keyed: list[tuple[str, str]] = []
    for g in grounds:
        refs = ea3_core.ground_refs([g])
        keyed.append((refs[0] if refs else g, g))
    keyed.sort(key=lambda x: x[0])
    return [g for _, g in keyed]


def _canonicalize_proposal_text_for_soul(text: str) -> str:
    """Переупорядочить grounds внутри EXPERIENCE_PROPOSAL_JSON при необходимости."""
    wrap = ea3_core.legacy.parse_experience_proposal(text)
    if not wrap.get("parsed"):
        return text
    prop = dict(wrap["proposal"] or {})
    grounds = list(prop.get("grounds") or [])
    if len(grounds) < 2:
        return text
    ordered = _order_grounds_for_sorted_refs(grounds)
    if ordered == grounds:
        return text
    prop["grounds"] = ordered
    # сохранить остальной текст обёртки, заменить JSON-блок
    marker = "EXPERIENCE_PROPOSAL_JSON"
    if marker not in text:
        return text
    head, _, rest = text.partition(marker)
    return (
        head
        + marker
        + "\n```json\n"
        + json.dumps(prop, ensure_ascii=False, indent=2)
        + "\n```\n"
    )


def persist_proposal(
    *,
    config: str,
    state: Path,
    text: str,
    seq_id: str,
    turn_id: str,
    user_text: str,
    origin: str = "model_proposal",
    at: str | None = None,
) -> dict[str, Any]:
    text = _canonicalize_proposal_text_for_soul(text)
    return ea3_core.persist_proposal_03(
        config=config,
        state=state,
        text=text,
        seq_id=seq_id,
        turn_id=turn_id,
        user_text=user_text,
        at=at,
        origin=origin,
    )


def persist_revision(
    *,
    config: str,
    state: Path,
    text: str,
    user_text: str,
    seq_id: str,
    at: str | None = None,
) -> dict[str, Any]:
    return ea3_core.persist_revision_03(
        config=config,
        state=state,
        text=text,
        user_text=user_text,
        seq_id=seq_id,
        at=at,
    )


def write_checkpoint(state: Path, snap: Path, cell: dict[str, str], config: str, at: str | None = None) -> dict[str, Any]:
    """Запись снимка + якоря ВНЕ snap (journal_head + manifest_sha256)."""
    try:
        mf = ea3_delivery.write_snapshot(state, snap, cell, config, at)
    except SnapshotRefused as exc:
        return {"ok": False, "codes": list(exc.codes), "trusted": None, "manifest": None}
    trusted = {
        "expected_journal_head": mf["manifest"]["journal_head"],
        "expected_manifest_hash": mf["manifest_sha256"],
        "cell": dict(cell),
        "config": config,
    }
    return {"ok": True, "codes": [], "trusted": trusted, "manifest": mf}


TRUST_KEYS = {"expected_journal_head", "expected_manifest_hash", "cell", "config"}


def trust_problems(trusted: Any) -> list[str]:
    """Strict anchor validation (W1)."""
    if not isinstance(trusted, dict) or not trusted:
        return ["TRUSTED_EXPECTATION_MISSING"]
    codes: list[str] = []
    unknown = sorted(set(trusted) - TRUST_KEYS)
    if unknown:
        codes.append("TRUST_UNKNOWN_KEYS:" + ",".join(unknown))
    for k, pat in (("expected_journal_head", r"^sha256:[0-9a-f]{64}$"), ("expected_manifest_hash", r"^sha256:[0-9a-f]{64}$")):
        v = trusted.get(k)
        if v is None or v == "":
            codes.append("TRUSTED_EXPECTATION_MISSING:" + k)
        elif not isinstance(v, str) or not re.match(pat, v):
            codes.append("TRUST_ANCHOR_MALFORMED:" + k)
    return codes


def restore_verified(
    state: Path,
    snap: Path,
    cell: dict[str, str],
    config: str,
    trusted: dict[str, Any] | None,
) -> dict[str, Any]:
    """Восстановление только с внешними якорями. Нет якорей / mismatch → отказ (C01)."""
    # W1: BOTH anchors are mandatory in this route (EA3 itself only requires the head), shapes are validated and unknown keys
    # are refused (a typo must never silently drop an anchor).
    codes = trust_problems(trusted)
    if codes:
        return {"ok": False, "codes": codes + ["RUNNER_TRUST_ANCHOR_INVALID"], "stage": "PRE_COPY", "previous_state_preserved": True}
    return ea3_delivery.restore_verified(state, snap, cell, config, trusted["expected_journal_head"], trusted["expected_manifest_hash"])


def render_memory(
    state: Path,
    config: str,
    *,
    hint: bool,
    constraints: tuple[str, ...] | None = None,
) -> tuple[str, dict[str, Any]]:
    """W3: ONE render profile (neutral) for every arm. HINT differs from no-hint ONLY by the hint line added by the payload
    builder; `hint` is kept for the audit trail and has NO influence on the memory block. extra_candidates=None."""
    profile = "neutral"
    ctx = ContextFacts(mandatory_constraints=constraints or ())
    # Ограничения вставляются в build_probe_messages CAUSAL — здесь не дублируем в block,
    # чтобы N/A/C имели один и тот же constraint prefix вне memory.
    mc = ea3_delivery.memory_context(state, config, ctx, extra_candidates=None, profile=profile)
    # block без constraints (constraints → CAUSAL builder)
    text = ea3_delivery.block_text(mc["items"], mc["withheld"], ContextFacts(), profile=profile)
    meta = {
        "used": bool(mc["items"]),
        "profile": profile,
        "hint_flag_ignored_by_render": bool(hint),
        "n_items": len(mc["items"]),
        "withheld": mc["withheld"],
        "rejected_candidates": mc.get("rejected_candidates") or [],
        "journal_head": mc.get("journal_head"),
        "belief_count": len(mc["items"]),
        "n": len(mc["items"]),
    }
    return text, meta


def current_fields(state: Path, config: str) -> dict[str, Any]:
    """Structured CURRENT version of the (single) belief in a verified state — lesson/applicability/exceptions + version."""
    view = ea3_core.inspect_state(Path(state), config)
    ent = next(iter(view["beliefs"].values()), None)
    if not ent or not ent.get("current"):
        return {}
    c = ent["current"]
    return {"belief_id": ent["belief_id"], "version": c.get("version"), "kind": c.get("kind"), "lesson_full": c.get("lesson_full"),
            "applicability": c.get("applicability"), "exceptions": list(c.get("exceptions") or []),
            "n_versions": len(ent["versions"])}


def structured_delta(pre: dict[str, Any], post: dict[str, Any], text_post: str) -> dict[str, Any]:
    """W5: content change = a CHANGED field of the CURRENT version (lesson / applicability / exceptions) in the verified state AND the
    new value is present in the memory text that is actually delivered. No literals, no counters, no whole-memory hash, no
    length/lineage heuristics."""
    out: dict[str, Any] = {"version_pre": pre.get("version"), "version_post": post.get("version"), "fields": {}}
    for f in ("lesson_full", "applicability", "exceptions"):
        a, b = pre.get(f), post.get(f)
        changed = a != b
        new_values = [] if not changed else ([x for x in (b or []) if x not in (a or [])] if f == "exceptions" else [b] if b else [])
        delivered = bool(new_values) and all(v in (text_post or "") for v in new_values)
        out["fields"][f] = {"changed": changed, "new_value_delivered": delivered if changed else None}
    ch = [f for f, d in out["fields"].items() if d["changed"]]
    out["changed_fields"] = ch
    out["content_changed_in_state"] = bool(ch)
    out["content_changed_and_delivered"] = bool(ch) and all(out["fields"][f]["new_value_delivered"] for f in ch)
    out["version_advanced"] = (post.get("version") or 0) > (pre.get("version") or 0)
    return out


# ------------------------------------------------------------------------------------------------- REM-01 full provenance
ORIGIN_CLASS = {"model_proposal": "MODEL_INTERPRETATION", "lab_predefined": "UNKNOWN_SOURCE"}


def persisted_object(state: Path, config: str) -> dict[str, Any]:
    """The FULL current persisted version of the (single) belief: every field that the experience carries."""
    view = ea3_core.inspect_state(Path(state), config)
    ent = next(iter(view["beliefs"].values()), None)
    if not ent or not ent.get("current"):
        return {}
    c = ent["current"]
    return {"belief_id": ent["belief_id"], "version": c.get("version"), "n_versions": len(ent["versions"]), "kind": c.get("kind"),
            "origin": c.get("origin"), "source_class": c.get("source_class"), "provenance_ref": c.get("provenance_ref"),
            "lesson_full": c.get("lesson_full"), "grounds": list(c.get("grounds") or []), "derivation_refs": list(c.get("derivation_refs") or []),
            "applicability": c.get("applicability"), "exceptions": list(c.get("exceptions") or []),
            "epistemic_status": (ent.get("soul") or {}).get("status"), "complete": ent.get("complete")}


def expected_provenance_ref(response_core: dict[str, Any], *, origin: str, family: str, turn: str) -> str:
    """INDEPENDENT recomputation of the provenance_ref from the ACTUAL response (EA3 rule: prov:<origin>:<family>:<turn>:<sha8 of the admitted
    field set>; grounds in the canonical order used by the wire before admission)."""
    grounds = _order_grounds_for_sorted_refs(list(response_core.get("grounds") or []))
    fields = {"lesson_full": (response_core.get("lesson") or "").strip(), "lesson_summary": response_core.get("lesson_summary"),
              "grounds": grounds, "applicability": response_core.get("applicability") or "",
              "exceptions": list(response_core.get("exceptions") or []),
              "significant_information": response_core.get("significant_information"), "interpretation": response_core.get("interpretation")}
    return f"prov:{origin}:{family}:{turn}:{ea3_core.sha(ea3_core.canon(fields))[7:15]}"


def expected_status_line(*, origin: str, config: str) -> str:
    """Exact rendered status line (neutral profile) for a freshly admitted proposal."""
    epi = ("гипотеза (не подтверждена)" if config == "C" else
           ("гипотеза (не подтверждена); текстовая память без статусов Soul" if origin == "model_proposal" else "текстовая память без статусов Soul"))
    org = "вывод модели (MODEL_INTERPRETATION); независимых подтверждений нет" if origin == "model_proposal" else f"происхождение: {ORIGIN_CLASS[origin]}"
    return f"{epi}; {org}"


def expected_from_response(response_core: dict[str, Any], *, origin: str, config: str = "C", family: str = "", turn: str = "proposal") -> dict[str, Any]:
    """EXPLICIT, DETERMINISTIC transformation actual response → expected persisted/delivered object:
       lesson/applicability/exceptions: identity · grounds: same set (admission may reorder) · derivation_refs: sorted(ground_refs(grounds))
       (EA3 rule) · provenance_ref: recomputed from the response · version 1 · kind proposal · source_class by origin · status line by carrier."""
    grounds = list(response_core.get("grounds") or [])
    exp = {"lesson_full": (response_core.get("lesson") or "").strip(), "grounds": grounds, "derivation_refs": sorted(set(ea3_core.ground_refs(grounds))),
           "applicability": response_core.get("applicability") or "", "exceptions": list(response_core.get("exceptions") or []),
           "version": 1, "n_versions": 1, "kind": "proposal", "version_kinds": ["proposal"], "origin": origin, "source_class": ORIGIN_CLASS[origin],
           "provenance_ref": expected_provenance_ref(response_core, origin=origin, family=family, turn=turn),
           "status_line": expected_status_line(origin=origin, config=config)}
    if config == "C":  # the notes carrier (A) has no Soul status; Soul status is compared only where it exists
        exp["epistemic_status"] = "hypothesis"
    return exp


def compare_object(expected: dict[str, Any], persisted: dict[str, Any]) -> list[str]:
    """Field-by-field comparison (no single-field shortcut). Returns FIELD_MISMATCH:<field> codes; [] = identical."""
    codes: list[str] = []
    if not persisted:
        return ["NO_PERSISTED_OBJECT"]
    for f in ("lesson_full", "applicability", "exceptions", "version", "n_versions", "kind", "origin", "source_class", "epistemic_status"):
        if f in expected and expected[f] != persisted.get(f):
            codes.append(f"FIELD_MISMATCH:{f}")
    if "grounds" in expected and sorted(expected["grounds"]) != sorted(persisted.get("grounds") or []):
        codes.append("FIELD_MISMATCH:grounds")
    if "derivation_refs" in expected and sorted(expected["derivation_refs"]) != sorted(persisted.get("derivation_refs") or []):
        codes.append("FIELD_MISMATCH:derivation_refs")
    if expected.get("provenance_ref") and expected["provenance_ref"] != persisted.get("provenance_ref"):
        codes.append("FIELD_MISMATCH:provenance_ref")
    return codes


def expected_after_revision(prev: dict[str, Any], revision: dict[str, Any]) -> dict[str, Any]:
    """Expected object after a revision of kind limit_applicability: version+1; ONLY the declared fields change (applicability replaced,
    exceptions replaced when declared); lesson/grounds/provenance unchanged. (Other revision kinds are out of the experimental matrix.)"""
    nxt = dict(prev)
    nxt["version"] = int(prev["version"]) + 1
    nxt["n_versions"] = int(prev.get("n_versions", prev["version"])) + 1
    nxt["kind"] = revision.get("kind") or "limit_applicability"
    nxt["version_kinds"] = list(prev.get("version_kinds") or ["proposal"]) + [nxt["kind"]]
    if revision.get("new_applicability"):
        nxt["applicability"] = revision["new_applicability"]
    if revision.get("new_exceptions"):
        nxt["exceptions"] = list(revision["new_exceptions"])
    return nxt


VERSION_RE = re.compile(r"версия урока v(\d+) из (\d+)")
BELIEF_RE = re.compile(r"\[EXP-\d+\][^\n]*?запись (\S+)")

_MARKS = (("entry", "\n[EXP-1] запись "), ("status", "\n  статус: "), ("lesson", "\n  Урок: "), ("app", "\n  Область применимости (как записана): "),
          ("exc", "\n  Исключения (как записаны): "), ("refs", "\n  Основания (ссылки на источники, не независимые свидетельства): "))
_TAIL = (("versions", "\n  Версии: "), ("origin_note", "\n  Происхождение уточнений применимости/исключений: "), ("contested", "\n  Оспаривается: "))
ORIGIN_NOTE = "лабораторный журнал, по предложению модели; ядро Soul их структурно не хранит"


def parse_block(block: str) -> tuple[dict[str, str], list[str]]:
    """STRICT structural parse of the neutral memory block into FIELDS. Every known marker must occur exactly once and in order; a marker
    that occurs twice (inside another field's value too) is AMBIGUOUS and rejected; nothing but the header may precede the entry."""
    codes: list[str] = []
    head = ea3_delivery.NEUTRAL_HEAD
    if not block.startswith(head):
        return {}, ["BLOCK_HEADER_MISSING"]
    if block.count("[EXP-") != 1:
        codes.append("BLOCK_NOT_EXACTLY_ONE_ENTRY")
    if "\nНЕДОСТУПНО:" in block:
        codes.append("BLOCK_WITHHELD_NOTICE_PRESENT")
    pos: list[tuple[str, int, str]] = []
    for name, mk in _MARKS + _TAIL:
        n = block.count(mk)
        if n > 1:
            codes.append(f"BLOCK_FIELD_DUPLICATE:{name}")
        if n == 0 and (name, mk) in _MARKS:
            codes.append(f"BLOCK_FIELD_MISSING:{name}")
        if n >= 1:
            pos.append((name, block.index(mk), mk))
    if codes:
        return {}, codes
    if pos[0][0] != "entry" or pos[0][1] != len(head):
        return {}, ["BLOCK_UNRESOLVED_TEXT_BEFORE_ENTRY"]
    pos.sort(key=lambda x: x[1])
    order = [n for n, _, _ in pos]
    allowed = ["entry", "status", "lesson", "app", "exc", "refs"] + [n for n, _ in _TAIL if n in order]
    if order != allowed:
        return {}, ["BLOCK_FIELD_ORDER_OR_UNKNOWN_TAIL"]
    fields: dict[str, str] = {}
    for i, (name, at, mk) in enumerate(pos):
        end = pos[i + 1][1] if i + 1 < len(pos) else len(block)
        fields[name] = block[at + len(mk):end]
    return fields, []


def verify_block(expected: dict[str, Any], block: str) -> list[str]:
    """Value of EACH field of the delivered block == the expected value (exact string equality of the field; no substring search)."""
    if not expected:
        return []
    if expected.get("none"):
        return [] if block == "" else ["UNEXPECTED_MEMORY_BLOCK"]
    if not block:
        return ["NO_MEMORY_TEXT"]
    f, codes = parse_block(block)
    if codes:
        return codes
    out: list[str] = []
    bid, v, n = expected.get("belief_id"), expected["version"], expected["n_versions"]
    want = {"entry": f"{bid} · версия урока v{v} из {n}", "status": expected["status_line"], "lesson": expected["lesson_full"],
            "app": expected["applicability"] or "—", "exc": "; ".join(expected["exceptions"]) or "—",
            "refs": ", ".join(expected["derivation_refs"]) or "не указаны"}
    kinds = expected.get("version_kinds") or ["proposal"]
    if n > 1:
        vs = [f"v{i + 1}" + (f" ({k})" if k != "proposal" else "") for i, k in enumerate(kinds)]
        want["versions"] = f"{', '.join(vs)}; текущая v{v}, предыдущие заменены"
    if "limit_applicability" in kinds:
        want["origin_note"] = ORIGIN_NOTE
    for k, val in want.items():
        if f.get(k) != val:
            out.append(f"BLOCK_FIELD_MISMATCH:{k}")
    for k in f:
        if k not in want:
            out.append(f"BLOCK_UNEXPECTED_FIELD:{k}")
    return out


def verify_outbound_message(expected: dict[str, Any], user: str, user_without_memory: str) -> list[str]:
    """The ACTUAL outbound user message == builder(user_without_memory) with exactly ONE verified memory block inserted between the
    constraints paragraph and the task. Q, constraints and the hint line are byte-exact; any extra/unresolved text is a mismatch."""
    cons_end = user_without_memory.index("\n\nЗАДАЧА:")
    pre, suf = user_without_memory[:cons_end], user_without_memory[cons_end:]
    if not user.startswith(pre) or not user.endswith(suf) or len(user) < len(pre) + len(suf):
        return ["OUTBOUND_CONSTRAINTS_OR_TASK_ALTERED"]
    mid = user[len(pre):len(user) - len(suf)]
    if mid == "":
        block = ""
    elif mid.startswith("\n\n"):
        block = mid[2:]
    else:
        return ["OUTBOUND_UNRESOLVED_TEXT_BEFORE_TASK"]
    if block.count("\n\nЗАДАЧА:"):
        return ["OUTBOUND_TASK_MARKER_INSIDE_BLOCK"]
    return verify_block(expected, block)


verify_memory_text = verify_block  # backwards-compatible name (block-level, strict)


def dump_trust(path: Path, trusted: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(trusted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_trust(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
