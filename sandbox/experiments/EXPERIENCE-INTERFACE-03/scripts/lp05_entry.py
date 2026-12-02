#!/usr/bin/env python3
"""LIVE-PILOT-05 experimental entry — reuses LP04 execution machinery; transport pluggable.

FIXTURE path: matrix_runner (default).
REAL_LIVE path: gated by auth_gates; not activated in this offline package.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from auth_gates import AuthError, validate_live_auth
from matrix_runner import PLANNED_TOTAL, run_matrix
from paths import offline_dir, pkg_root, repo_root


def load_auth_template() -> dict:
    p = pkg_root() / "auth_templates" / "LIVE_AUTHORIZATION_CLOSED.json"
    return json.loads(p.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="LIVE-PILOT-05 entry (offline fixture default)")
    ap.add_argument("--transport", choices=("fixture", "real_live"), default="fixture")
    ap.add_argument("--run-id", default="LP05-FIX-408")
    ap.add_argument("--auth-file", type=Path, default=None)
    args = ap.parse_args(argv)

    head = __import__("subprocess").check_output(
        ["git", "rev-parse", "HEAD"], cwd=str(repo_root()), text=True
    ).strip()

    auth = json.loads(args.auth_file.read_text()) if args.auth_file else load_auth_template()
    try:
        auth_class = validate_live_auth(
            auth,
            actual_head=head,
            transport_fixture=(args.transport == "fixture"),
        )
    except AuthError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2

    if args.transport == "real_live":
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "REAL_LIVE transport not activated in EXPERIENCE-INTERFACE-03 offline package",
                    "authorization_class": auth_class,
                    "live_authorization": "CLOSED",
                },
                ensure_ascii=False,
            )
        )
        return 3

    summary = run_matrix(run_id=args.run_id)
    out = {
        "ok": bool(summary.get("pass")),
        "transport": "fixture",
        "authorization_class": auth_class,
        "planned": PLANNED_TOTAL,
        "completed": summary.get("completed_calls"),
        "external_api_calls": summary.get("external_api_calls"),
        "artifacts": {
            "matrix": str(pkg_root() / "FULL_MATRIX_FIXTURE_RESULTS.json"),
            "metrics": str(pkg_root() / "METRICS.json"),
            "offline": str(offline_dir()),
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
