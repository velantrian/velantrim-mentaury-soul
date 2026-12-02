#!/usr/bin/env python3
"""Repository-relative paths for EXPERIENCE-INTERFACE-03."""
from __future__ import annotations

import os
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    env = os.environ.get("MENTAURY_SOUL_REPO") or os.environ.get("EI03_REPO_ROOT")
    if env:
        root = Path(env).expanduser().resolve()
        if not root.exists():
            raise FileNotFoundError(root)
        return root
    cur = (start or Path(__file__)).resolve().parent
    for p in [cur, *cur.parents]:
        if (p / ".git").exists() and (p / "sandbox" / "MANIFEST.json").exists():
            return p
    raise FileNotFoundError("set MENTAURY_SOUL_REPO")


def pkg_root() -> Path:
    return Path(__file__).resolve().parents[1]


def repo_root() -> Path:
    return find_repo_root(Path(__file__))


def lp04_scripts() -> Path:
    return repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "scripts"


def ei02_scripts() -> Path:
    return repo_root() / "sandbox" / "experiments" / "EXPERIENCE-INTERFACE-02" / "scripts"


def lp04_corpus() -> Path:
    override = os.environ.get("EI03_CORPUS_DIR") or os.environ.get("EI02_CORPUS_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "corpus_dev" / "dialogues"


def app_checkout() -> Path:
    return Path(os.environ["MENTAURY_APP_CHECKOUT"]).expanduser().resolve()


def observation_lab() -> Path:
    return Path(os.environ["OBSLAB_ROOT"]).expanduser().resolve()


def offline_dir() -> Path:
    d = pkg_root() / "offline"
    d.mkdir(parents=True, exist_ok=True)
    return d
