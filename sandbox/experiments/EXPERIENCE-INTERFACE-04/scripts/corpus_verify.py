#!/usr/bin/env python3
"""Фактическая целостность корпуса (содержимое файлов), не только SHA в манифесте."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from paths import EXPECTED_APP_BASELINE, app_checkout, lp04_corpus, repo_root

EXPECTED_ARCHIVE_SHA = "138dd01c04cfbac06674aab7c69f9f623913846b5b30f9b53d178c8e7d58284c"
EXPECTED_SEQS = [f"D{i:02d}" for i in range(1, 13)] + ["M01", "M02"]


def assert_clean_checkout(path: Path, *, label: str) -> str:
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=str(path), text=True)
    if dirty.strip():
        raise RuntimeError(f"{label} tree not clean:\n{dirty[:500]}")
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(path), text=True).strip()


def verify_application_baseline_clean() -> dict[str, Any]:
    checkout = app_checkout()
    head = assert_clean_checkout(checkout, label="application baseline")
    if head != EXPECTED_APP_BASELINE:
        raise RuntimeError(f"application HEAD {head} != pinned {EXPECTED_APP_BASELINE}")
    return {"application_baseline": head, "clean": True}


def hash_corpus_tree(corpus_dir: Path | None = None) -> dict[str, Any]:
    root = corpus_dir or lp04_corpus()
    h = hashlib.sha256()
    files = []
    for sid in EXPECTED_SEQS:
        p = root / f"{sid}.jsonl"
        if not p.is_file():
            raise FileNotFoundError(f"missing corpus file: {p}")
        data = p.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        h.update(sid.encode())
        h.update(digest.encode())
        h.update(data)
        files.append({"id": sid, "sha256": digest, "bytes": len(data)})
    return {
        "corpus_content_sha256": h.hexdigest(),
        "files": files,
        "n_files": len(files),
        "archive_sha_declared": EXPECTED_ARCHIVE_SHA,
    }


def verify_corpus_integrity(*, declared_archive_sha: str) -> dict[str, Any]:
    if declared_archive_sha != EXPECTED_ARCHIVE_SHA:
        raise ValueError("declared archive sha mismatch")
    manifest = repo_root() / "sandbox" / "experiments" / "LIVE-PILOT-04" / "CORPUS_MANIFEST.json"
    man = json.loads(manifest.read_text(encoding="utf-8"))
    if man.get("archive_sha256") != EXPECTED_ARCHIVE_SHA:
        raise ValueError("CORPUS_MANIFEST archive_sha256 mismatch")
    content = hash_corpus_tree()
    # pin content hash into offline sidecar expectation if present
    pin_path = repo_root() / "sandbox" / "experiments" / "EXPERIENCE-INTERFACE-04" / "offline" / "CORPUS_CONTENT_PIN.json"
    if pin_path.exists():
        pin = json.loads(pin_path.read_text(encoding="utf-8"))
        if pin.get("corpus_content_sha256") != content["corpus_content_sha256"]:
            raise ValueError("corpus content sha changed vs pin")
    else:
        # first verification writes pin
        pin_path.parent.mkdir(parents=True, exist_ok=True)
        pin_path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    content["manifest_archive_sha256"] = man.get("archive_sha256")
    content["ok"] = True
    return content
