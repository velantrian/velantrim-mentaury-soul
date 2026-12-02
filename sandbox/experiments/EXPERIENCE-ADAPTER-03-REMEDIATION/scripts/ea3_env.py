"""Import environment for EXPERIENCE-ADAPTER-03 (offline).

Reuses the EXISTING track modules without modifying them (same sys.path order as the EI-04 orchestrator):
  EI-04 scripts (prompt_build, budget, transport) → EI-03 (durable_cycle) → EI-02 → LP04 (experience_adapter_02)
and the Observation Lab bridge (extracted from the repo zip, sha256-verified, if OBSLAB_ROOT is not set).

Required environment:
  MENTAURY_APP_CHECKOUT  checkout of the application at a8c41f83697fb281c051012260319b921cf2bde8
Optional:
  MENTAURY_SOUL_REPO     research checkout (default: the repository containing this file)
  OBSLAB_ROOT            extracted OBSERVATION-LAB-01 (default: extracted into a temp dir from the repo zip)
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import zipfile
from pathlib import Path

OBSLAB_ZIP_SHA256 = "8e700f26bdc2a4166a37127c54dddcaa7af780da50c395e15b5cd23420f27678"
APP_BASELINE = "a8c41f83697fb281c051012260319b921cf2bde8"


def repo_root() -> Path:
    env = os.environ.get("MENTAURY_SOUL_REPO")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).resolve().parents[4]


REPO = repo_root()
EXP = REPO / "sandbox" / "experiments"
LEGACY_SCRIPT_DIRS = (EXP / "EXPERIENCE-INTERFACE-04" / "scripts", EXP / "EXPERIENCE-INTERFACE-03" / "scripts",
                      EXP / "EXPERIENCE-INTERFACE-02" / "scripts", EXP / "LIVE-PILOT-04" / "scripts")


def _ensure_obslab() -> Path:
    env = os.environ.get("OBSLAB_ROOT")
    if env:
        return Path(env).resolve()
    z = REPO / "sandbox" / "observation-lab" / "OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip"
    digest = hashlib.sha256(z.read_bytes()).hexdigest()
    if digest != OBSLAB_ZIP_SHA256:
        raise RuntimeError(f"observation lab zip sha256 mismatch: {digest}")
    target = Path(tempfile.gettempdir()) / f"ea3-obslab-{digest[:12]}"
    root = target / "OBSERVATION-LAB-01"
    if not (root / "obslab").is_dir():
        target.mkdir(parents=True, exist_ok=True)
        zipfile.ZipFile(z).extractall(target)
    os.environ["OBSLAB_ROOT"] = str(root)
    return root


def setup() -> None:
    obs = _ensure_obslab()
    for p in (str(obs), ):
        if p not in sys.path:
            sys.path.insert(0, p)
    # EI-04 first (its own `paths`), others appended — identical to orchestrator.py:37-39 + prompt_build.py
    if str(LEGACY_SCRIPT_DIRS[0]) not in sys.path:
        sys.path.insert(0, str(LEGACY_SCRIPT_DIRS[0]))
    for extra in LEGACY_SCRIPT_DIRS[1:]:
        if str(extra) not in sys.path:
            sys.path.append(str(extra))
    if "MENTAURY_APP_CHECKOUT" not in os.environ:
        raise RuntimeError("MENTAURY_APP_CHECKOUT is required (application checkout at a8c41f83…)")


setup()
APP = Path(os.environ["MENTAURY_APP_CHECKOUT"]).resolve()
