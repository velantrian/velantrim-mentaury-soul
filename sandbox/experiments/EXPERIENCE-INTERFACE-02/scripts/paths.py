#!/usr/bin/env python3
"""Repository-relative path resolution (F04). No hardcoded Cursor absolute paths."""
from __future__ import annotations

import os
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    env = os.environ.get("MENTAURY_SOUL_REPO") or os.environ.get("EI02_REPO_ROOT")
    if env:
        root = Path(env).expanduser().resolve()
        if not root.exists():
            raise FileNotFoundError(f"EI02_REPO_ROOT/MENTAURY_SOUL_REPO not found: {root}")
        return root
    cur = (start or Path(__file__)).resolve()
    if cur.is_file():
        cur = cur.parent
    for p in [cur, *cur.parents]:
        if (p / ".git").exists() and (p / "sandbox" / "MANIFEST.json").exists():
            return p
        if (p / "sandbox" / "MANIFEST.json").exists() and (p / "sandbox" / "experiments").exists():
            return p
    raise FileNotFoundError("Cannot locate repository root; set MENTAURY_SOUL_REPO")


def pkg_root() -> Path:
    return Path(__file__).resolve().parents[1]


def repo_root() -> Path:
    return find_repo_root(Path(__file__))


def lp04_scripts() -> Path:
    return repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "scripts"


def lp04_corpus() -> Path:
    override = os.environ.get("EI02_CORPUS_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "corpus_dev" / "dialogues"


def app_checkout() -> Path:
    """Pinned Soul application checkout — require MENTAURY_APP_CHECKOUT for Soul C tests."""
    override = os.environ.get("MENTAURY_APP_CHECKOUT")
    if override:
        return Path(override).expanduser().resolve()
    return repo_root()  # same repo may hold application sources; Soul C may NOT_TESTED


def observation_lab() -> Path | None:
    """Optional Observation Lab root — set OBSLAB_ROOT / EI02_OBSLAB_ROOT."""
    override = os.environ.get("OBSLAB_ROOT") or os.environ.get("EI02_OBSLAB_ROOT")
    if override:
        p = Path(override).expanduser().resolve()
        return p if p.exists() else None
    cand = repo_root() / "sandbox" / "observation-lab"
    return cand if cand.exists() else None


def offline_dir() -> Path:
    d = pkg_root() / "offline"
    d.mkdir(parents=True, exist_ok=True)
    return d
