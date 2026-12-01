#!/usr/bin/env python3
"""Подготовка закрытого blind evaluation для LIVE (offline).

Случайный mapping генерируется при подготовке оценки и пишется только
вне публичного репозитория. Исторические fixture mapping не используются.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIGS = ("N", "A", "C")
# Непрозрачные метки (не совпадают с историческим fixture α/β/γ порядком как «канон»).
OPAQUE_LABELS = ("CFG-P", "CFG-Q", "CFG-R")

# Исторические раскрытые mapping — запрещены для LIVE.
FORBIDDEN_HISTORICAL_MAPS = (
    {"N": "CFG-α", "A": "CFG-β", "C": "CFG-γ"},
    {"N": "CFG-γ", "A": "CFG-α", "C": "CFG-β"},
)

SECRETS_DEFAULT = Path(
    os.environ.get(
        "LP04_SECRETS",
        "/home/ubuntu/mentaury-portable-sandbox-01/secrets-never-commit",
    )
)
LIVE_BLIND_DIR = SECRETS_DEFAULT / "LIVE-PILOT-04-BLIND-LIVE"
LIVE_BLIND_KEY = LIVE_BLIND_DIR / "BLIND_EVAL_KEY.json"

_CONFIG_ID_RE = re.compile(r'(?<![A-Za-z0-9_])["\']?(?:config|configuration)["\']?\s*[:=]\s*["\']?[NAC]["\']?', re.I)
_BARE_CFG_RE = re.compile(r'(?<![A-Za-z0-9_-])\b(?:N|A|C)\b(?![A-Za-z0-9_-])')


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_random_live_mapping(*, seed: int | None = None) -> dict[str, str]:
    """Случайная биекция CONFIGS → opaque labels; не равна историческим fixture maps."""
    rng = random.Random(seed)
    while True:
        labels = list(OPAQUE_LABELS)
        rng.shuffle(labels)
        mapping = {cfg: labels[i] for i, cfg in enumerate(CONFIGS)}
        if mapping not in FORBIDDEN_HISTORICAL_MAPS and set(mapping.values()) == set(OPAQUE_LABELS):
            return mapping


def seal_live_blind_key(
    *,
    mapping: dict[str, str] | None = None,
    head: str,
    run_id: str,
    path: Path = LIVE_BLIND_KEY,
) -> Path:
    """Пишет ключ только offline (secrets). Не для GitHub."""
    mapping = mapping or generate_random_live_mapping()
    if mapping in FORBIDDEN_HISTORICAL_MAPS:
        raise RuntimeError("refusing to seal historically disclosed mapping for LIVE")
    inverse = {v: k for k, v in mapping.items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "purpose": "LIVE_BLIND_EVAL_ONLY",
        "pilot": "LIVE-PILOT-04",
        "run_id": run_id,
        "expected_commit": head,
        "mapping": mapping,
        "inverse": inverse,
        "sealed": True,
        "not_in_github_until_evaluation": True,
        "historical_fixture_mapping_forbidden": True,
        "created_at": utc_now(),
        "generator": "live_blind_eval.generate_random_live_mapping",
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    return path


def load_live_blind_key(path: Path = LIVE_BLIND_KEY) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"LIVE blind key missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def build_blind_pack_items(calls_jsonl: Path, mapping: dict[str, str]) -> list[dict[str, Any]]:
    """Строит items только с config_blind; без прямых N/A/C."""
    items: list[dict[str, Any]] = []
    if not calls_jsonl.exists():
        return items
    for line in calls_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("session") != "S2":
            continue
        cfg = o.get("config")
        if cfg not in mapping:
            continue
        blind = mapping[cfg]
        items.append(
            {
                "item_id": f"{o.get('sequence_id')}-{o.get('turn_id')}-{blind}",
                "sequence_id": o.get("sequence_id"),
                "turn_id": o.get("turn_id"),
                "phase": o.get("phase"),
                "config_blind": blind,
                "session": o.get("session"),
                "model_id_returned": o.get("model_id_returned"),
                "assistant_text": (o.get("llm_response_full") or {}).get("text"),
                "admission_code": ((o.get("admission") or {}) or {}).get("code"),
            }
        )
    return items


def pack_contains_direct_config_ids(pack: dict[str, Any]) -> list[str]:
    """Ищет прямые идентификаторы конфигураций N/A/C в слепом пакете."""
    hits: list[str] = []
    blob = json.dumps(pack, ensure_ascii=False)
    if '"mapping"' in blob and "mapping" in pack:
        hits.append("mapping_field_present")
    if any(k in pack for k in ("config_labels_blinded", "inverse", "unblind")):
        hits.append("unblind_fields_present")
    for item in pack.get("items") or []:
        if not isinstance(item, dict):
            continue
        if item.get("config") in CONFIGS:
            hits.append(f"item_config_field:{item.get('item_id')}")
        for k, v in item.items():
            if k == "config_blind":
                continue
            if isinstance(v, str) and v in CONFIGS and k in {"config", "configuration", "lab_config"}:
                hits.append(f"{k}={v}")
    # грубый поиск явных '"config": "A"' паттернов в сериализованном pack
    if _CONFIG_ID_RE.search(blob):
        hits.append("serialized_config_assignment")
    return sorted(set(hits))


def assert_blind_pack_safe(pack: dict[str, Any]) -> dict[str, Any]:
    hits = pack_contains_direct_config_ids(pack)
    return {
        "pass": not hits and pack.get("mapping_included_in_pack") is False and "mapping" not in pack,
        "hits": hits,
        "n_items": pack.get("n_items"),
    }


def write_repo_pointer(*, offline_key: Path, out: Path) -> Path:
    pointer = {
        "purpose": "pointer_only",
        "mapping_published_in_github": False,
        "offline_key_path": str(offline_key),
        "offline_dir": str(offline_key.parent),
        "note": "LIVE blind mapping is generated at prep time and sealed offline until evaluation.",
        "historical_fixture_evidence_kept": [
            "execution_acceptance/BLIND_EVAL_KEY.json",
            "execution_acceptance/BLIND_EVAL_PACK.json",
            "final_executable_route/sealed/BLIND_EVAL_KEY.json",
            "final_executable_route/BLIND_EVAL_PACK.json",
            "integration_repair/BLIND_EVAL_KEY.json",
            "integration_repair/BLIND_EVAL_PACK.json",
        ],
        "labels_policy": "opaque CFG-P/Q/R randomly assigned; historical α/β/γ maps forbidden for LIVE",
    }
    out.write_text(json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def public_code_has_fixed_live_mapping(scripts_root: Path) -> list[str]:
    """Детект фиксированных LIVE mapping литералов в новом исполнительном маршруте."""
    offenders: list[str] = []
    # только новый маршрут / launch prep — не трогаем исторические acceptance evidence scripts целиком,
    # но gate_closure и live_blind / final_launch не должны содержать готовый N→label словарь.
    watch = [
        "gate_closure_acceptance.py",
        "live_blind_eval.py",
        "final_launch_preparation.py",
        "pilot04_runner.py",
        "pilot04_runtime.py",
    ]
    # запрещённые готовые словари (как литералы)
    needles = [
        '{"N": "CFG-γ", "A": "CFG-α", "C": "CFG-β"}',
        '{"N": "CFG-α", "A": "CFG-β", "C": "CFG-γ"}',
        "BLIND_CONFIG_MAP =",
    ]
    for name in watch:
        p = scripts_root / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        for n in needles:
            if n in text:
                # live_blind_eval держит denylist исторических map — не offender.
                if name == "live_blind_eval.py":
                    continue
                offenders.append(f"{name}:{n}")
    return offenders
