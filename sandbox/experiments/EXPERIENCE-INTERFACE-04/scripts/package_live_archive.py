#!/usr/bin/env python3
"""Portable archive of a LIVE run + SHA256SUMS (not VM-only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tarfile
from datetime import datetime, timezone
from pathlib import Path

from paths import offline_dir, pkg_root


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    run_dir = offline_dir() / "live_runs" / args.run_id
    if not run_dir.exists():
        raise SystemExit(f"missing run_dir {run_dir}")

    out_root = offline_dir() / "portable_archives" / args.run_id
    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True)

    # copy critical artifacts
    for name in (
        "RUN_RESERVED.json",
        "EVIDENCE.jsonl",
        "FULL_MATRIX_RESULTS.json",
        "METRICS.json",
        "SMOKE_RESULTS.json",
    ):
        src = run_dir / name
        if src.exists():
            shutil.copy2(src, out_root / name)

    # speed metrics
    matrix = run_dir / "FULL_MATRIX_RESULTS.json"
    speed = {"run_id": args.run_id, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if matrix.exists():
        data = json.loads(matrix.read_text())
        rows = data.get("rows") or []
        lat = [int(r.get("latency_ms") or 0) for r in rows if r.get("latency_ms") is not None]
        speed.update(
            {
                "n_latency": len(lat),
                "latency_ms_sum": sum(lat),
                "latency_ms_avg": (sum(lat) / len(lat)) if lat else None,
                "latency_ms_max": max(lat) if lat else None,
                "latency_ms_min": min(lat) if lat else None,
                "summary": data.get("summary"),
            }
        )
    (out_root / "SPEED_METRICS.json").write_text(json.dumps(speed, ensure_ascii=False, indent=2) + "\n")

    # SHA256SUMS of archive contents
    lines = []
    for p in sorted(out_root.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS":
            lines.append(f"{sha256_file(p)}  {p.name}")
    (out_root / "SHA256SUMS").write_text("\n".join(lines) + "\n")

    tar_path = offline_dir() / "portable_archives" / f"{args.run_id}.tar.gz"
    if tar_path.exists():
        tar_path.unlink()
    with tarfile.open(tar_path, "w:gz") as tar:
        tar.add(out_root, arcname=args.run_id)
    manifest = {
        "run_id": args.run_id,
        "archive": str(tar_path),
        "archive_sha256": sha256_file(tar_path),
        "bytes": tar_path.stat().st_size,
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": lines,
    }
    (offline_dir() / "portable_archives" / f"{args.run_id}.MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    # also copy into project store path hint
    store = Path("/cursor/stores/bc-1fa2c3c6-b192-45f8-820d-48f34328e6af/media")
    store.mkdir(parents=True, exist_ok=True)
    shutil.copy2(tar_path, store / tar_path.name)
    shutil.copy2(
        offline_dir() / "portable_archives" / f"{args.run_id}.MANIFEST.json",
        store / f"{args.run_id}.MANIFEST.json",
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
