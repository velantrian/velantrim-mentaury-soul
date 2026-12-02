#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тонкий bind CAUSAL-01 → EXPERIENCE-ADAPTER-03 (pin 6c5c750).

Без переписывания ea3_*: persist/snapshot/restore/memory + trust anchors вне снимка.
Требует MENTAURY_APP_CHECKOUT (app a8c41f83…) и MENTAURY_SOUL_REPO.
"""
from __future__ import annotations

import json
import os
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


def restore_verified(
    state: Path,
    snap: Path,
    cell: dict[str, str],
    config: str,
    trusted: dict[str, Any] | None,
) -> dict[str, Any]:
    """Восстановление только с внешними якорями. Нет якорей / mismatch → отказ (C01)."""
    if not trusted:
        return {
            "ok": False,
            "codes": ["TRUSTED_EXPECTATION_MISSING", "RUNNER_TRUST_ANCHOR_ABSENT"],
            "stage": "PRE_COPY",
            "previous_state_preserved": True,
        }
    head = trusted.get("expected_journal_head")
    mhash = trusted.get("expected_manifest_hash")
    return ea3_delivery.restore_verified(state, snap, cell, config, head, mhash)


def render_memory(
    state: Path,
    config: str,
    *,
    hint: bool,
    constraints: tuple[str, ...] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Neutral для no-hint; annotated допускается только для HINT. extra_candidates=None."""
    profile = "annotated" if hint else "neutral"
    ctx = ContextFacts(mandatory_constraints=constraints or ())
    # Ограничения вставляются в build_probe_messages CAUSAL — здесь не дублируем в block,
    # чтобы N/A/C имели один и тот же constraint prefix вне memory.
    mc = ea3_delivery.memory_context(state, config, ctx, extra_candidates=None, profile=profile)
    # block без constraints (constraints → CAUSAL builder)
    text = ea3_delivery.block_text(mc["items"], mc["withheld"], ContextFacts(), profile=profile)
    meta = {
        "used": bool(mc["items"]),
        "profile": profile,
        "n_items": len(mc["items"]),
        "withheld": mc["withheld"],
        "rejected_candidates": mc.get("rejected_candidates") or [],
        "journal_head": mc.get("journal_head"),
        "belief_count": len(mc["items"]),
        "n": len(mc["items"]),
    }
    return text, meta


def lesson_fields_changed(text_pre: str, text_post: str, *, new_applicability: str | None = None) -> dict[str, Any]:
    """Метрики содержания: не whole-memory hash / counters."""
    pre = text_pre or ""
    post = text_post or ""
    appl = (new_applicability or "").strip()
    appl_delivered = bool(appl) and appl in post and appl not in pre
    # эвристика смены урока: длина блока EXP выросла существенно или новый маркер
    lesson_content_changed = appl_delivered or (len(post) - len(pre) >= 40 and "заменен" in post.lower()) or (
        "REFINED-MARK" in post and "REFINED-MARK" not in pre
    ) or ("LIMIT-MARK" in post and "LIMIT-MARK" not in pre)
    return {
        "lesson_content_changed": lesson_content_changed,
        "applicability_changed": appl_delivered,
        "status_changed": ("HYPOTHESIS" in post) != ("HYPOTHESIS" in pre) or ("статус" in post.lower()) != ("статус" in pre.lower()),
        "delivered": bool(post),
        "appl_needle": appl[:120] if appl else None,
    }


def dump_trust(path: Path, trusted: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(trusted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_trust(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
