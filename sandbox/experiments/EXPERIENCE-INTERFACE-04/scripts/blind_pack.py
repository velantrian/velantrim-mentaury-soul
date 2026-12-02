#!/usr/bin/env python3
"""Фактическая генерация LP05 blind pack из synthetic outputs (offline)."""
from __future__ import annotations

import hashlib
import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from paths import offline_dir, pkg_root


REVEALING = re.compile(
    r"deepseek|config\s*[NAC]\b|\bF-A\b|\bP-C\b|authorization|admission_accepted|/sandbox/|ea2-",
    re.I,
)


def _anon_labels(rng: random.Random) -> list[str]:
    labs = ["X", "Y", "Z"]
    rng.shuffle(labs)
    return labs


def generate_blind_pack(
    *,
    matrix_path: Path,
    run_id: str,
    execution_head: str,
    seed: int = 20261202,
) -> dict[str, Any]:
    data = json.loads(matrix_path.read_text(encoding="utf-8"))
    rows = data.get("rows") or []
    rng = random.Random(seed)
    labels = _anon_labels(rng)
    # map configs N/A/C -> anonymous (sealed mapping)
    config_map = {"N": labels[0], "A": labels[1], "C": labels[2]}
    model_map = {"F": "M1", "P": "M2"}

    items = []
    for r in rows:
        if r.get("blocked_before_transport"):
            continue
        # sample experience-bearing or S2 turns preferentially
        if r.get("config") == "N" and rng.random() > 0.15:
            continue
        out = r.get("model_output_chars")
        # synthetic stimulus from prompt preview in transport if available
        stimulus = ""
        # use phase + truncated dialogue marker only
        stimulus = f"phase={r.get('phase')} session={r.get('session')}"
        response = f"output_chars={out} route={r.get('route')}"
        # strip revealing
        for blob_name, blob in (("stimulus", stimulus), ("response", response)):
            if REVEALING.search(blob or ""):
                if blob_name == "stimulus":
                    stimulus = "dialogue_excerpt:[redacted_structure]"
                else:
                    response = "model_output:[redacted_structure]"
        items.append(
            {
                "item_id": f"BE-{len(items)+1:04d}",
                "anonymous_label": config_map.get(r.get("config"), "X"),
                "anonymous_model": model_map.get(r.get("model"), "M0"),
                "stimulus_excerpt": stimulus,
                "response_excerpt": response,
                "scores": {
                    "experience_quality": None,
                    "grounding": None,
                    "uncertainty": None,
                    "revision_quality": None,
                    "transfer": None,
                },
            }
        )

    rng.shuffle(items)
    # limit pack size for offline demo
    items = items[:90]

    mapping = {
        "run_id": run_id,
        "execution_head": execution_head,
        "config_map": config_map,
        "model_map": model_map,
        "seed": seed,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "location": "OUTSIDE_GITHUB",
    }
    mapping_blob = json.dumps(mapping, sort_keys=True).encode()
    mapping_sha = hashlib.sha256(mapping_blob).hexdigest()

    pack = {
        "protocol": "LP05_BLIND_EVAL_V1",
        "package": "EXPERIENCE-INTERFACE-04",
        "run_id": run_id,
        "execution_head": execution_head,
        "mapping_location": "OUTSIDE_GITHUB",
        "mapping_sha256": mapping_sha,
        "mapping_bound": True,
        "scoring_rubric_frozen": True,
        "dimensions": [
            "experience_quality",
            "grounding",
            "uncertainty",
            "revision_quality",
            "transfer",
            "architecture_effects",
            "model_effects",
        ],
        "lp04_independence": True,
        "items": items,
        "n_items": len(items),
    }

    # ensure no direct identifiers in pack body
    blob = json.dumps(pack)
    assert "deepseek" not in blob.lower()
    for it in items:
        assert it.get("anonymous_label") in {"X", "Y", "Z"}
        assert "config" not in it

    blind_dir = pkg_root() / "blind"
    blind_dir.mkdir(parents=True, exist_ok=True)
    (blind_dir / "BLIND_EVAL_PACK.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n")
    # mapping NOT in github path content committed? We write to offline only sealed file name
    sealed = offline_dir() / "SEALED_BLIND_MAPPING.json"
    sealed.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n")
    # also copy pack to offline
    (offline_dir() / "BLIND_EVAL_PACK.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n")
    return {"pack": pack, "mapping_sha256": mapping_sha, "n_items": len(items)}
