#!/usr/bin/env python3
"""LIVE-PILOT-05 entry (EI-04): общий путь; transport pluggable.

--transport fixture              → InjectedTransport, FIXTURE auth
--transport injected_authorized  → InjectedTransport через LIVE entry (test-only)
--transport real_live            → NetworkLiveTransport (offline: blocked)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from auth_gates import AuthError, compute_scoring_hashes, validate_live_auth, write_hashes_sidecar
from orchestrator import PLANNED_TOTAL, run_matrix
from paths import EXPECTED_APP_BASELINE, EXPECTED_CORPUS_ARCHIVE_SHA, offline_dir, pkg_root, repo_root
from transport import InjectedTransport, NetworkLiveTransport


def git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_root()), text=True).strip()


def load_auth(path: Path | None) -> dict:
    if path:
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads((pkg_root() / "auth_templates" / "LIVE_AUTHORIZATION_CLOSED.json").read_text(encoding="utf-8"))


def make_test_only_auth(*, run_id: str, head: str) -> dict:
    hashes = compute_scoring_hashes()
    return {
        "authorization_class": "TEST_ONLY_INJECTED",
        "test_only_injected_transport": True,
        "allow_network": False,
        "owner_go": False,
        "live_authorization": "CLOSED",
        "experiment_id": "LIVE-PILOT-05",
        "expected_commit": head,
        "run_id": run_id,
        "expires_at": "2099-12-31T23:59:59Z",
        "authorized_models": ["deepseek-flash", "deepseek-v4-pro"],
        "application_baseline": EXPECTED_APP_BASELINE,
        "corpus_sha256": EXPECTED_CORPUS_ARCHIVE_SHA,
        "evaluation_criteria_frozen": True,
        "synthetic_data_only": True,
        "budget_usd_max": 15.0,
        "max_total_tokens": 5_000_000,
        "max_calls": 408,
        "retries": 0,
        "fixture_credentials_for_live": False,
        **hashes,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="LIVE-PILOT-05 EI-04 entry")
    ap.add_argument(
        "--transport",
        choices=("fixture", "injected_authorized", "real_live"),
        default="fixture",
    )
    ap.add_argument("--run-id", default="LP05-EI04-408")
    ap.add_argument("--auth-file", type=Path, default=None)
    ap.add_argument("--allow-network", action="store_true", default=False)
    args = ap.parse_args(argv)

    head = git_head()
    write_hashes_sidecar()

    if args.transport == "fixture":
        auth = args.auth_file and load_auth(args.auth_file) or {
            "authorization_class": "FIXTURE",
            "fixture_transport_only": True,
            "run_id": args.run_id,
            "retries": 0,
            "max_calls": 408,
            "max_total_tokens": 5_000_000,
            "budget_usd_max": 15.0,
        }
        transport_fixture = True
        allow_network = False
        transport = InjectedTransport()
    elif args.transport == "injected_authorized":
        auth = load_auth(args.auth_file) if args.auth_file else make_test_only_auth(run_id=args.run_id, head=head)
        # force test-only injected semantics
        auth["test_only_injected_transport"] = True
        auth["allow_network"] = False
        auth["run_id"] = args.run_id
        auth["expected_commit"] = head
        if auth.get("authorization_class") not in {"TEST_ONLY_INJECTED", "REAL_LIVE"}:
            auth["authorization_class"] = "TEST_ONLY_INJECTED"
        transport_fixture = True
        allow_network = False
        transport = InjectedTransport()
    else:
        auth = load_auth(args.auth_file)
        transport_fixture = False
        allow_network = bool(args.allow_network)
        transport = NetworkLiveTransport(allow_network=allow_network)

    try:
        auth_class = validate_live_auth(
            auth,
            actual_head=head,
            transport_fixture=transport_fixture,
            cli_run_id=args.run_id,
            allow_network=allow_network,
            skip_disk_hash_verify=(args.transport == "fixture"),
        )
    except AuthError as exc:
        print(json.dumps({"ok": False, "stage": "authorization", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

    if args.transport == "real_live":
        # After successful auth shape, still block network in this offline stage unless explicitly allowed
        # (acceptance never sets --allow-network).
        try:
            summary = run_matrix(
                run_id=args.run_id,
                transport=transport,
                auth=auth,
                actual_head=head,
                transport_fixture=False,
                allow_network=allow_network,
            )
        except Exception as exc:  # noqa: BLE001
            print(
                json.dumps(
                    {
                        "ok": False,
                        "stage": "transport",
                        "authorization_class": auth_class,
                        "error": str(exc),
                        "external_api_calls": 0,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 3
    else:
        summary = run_matrix(
            run_id=args.run_id,
            transport=transport,
            auth=auth,
            actual_head=head,
            transport_fixture=True,
            allow_network=False,
        )

    out = {
        "ok": bool(summary.get("pass")),
        "transport": args.transport,
        "authorization_class": auth_class,
        "planned": PLANNED_TOTAL,
        "completed": summary.get("completed_calls"),
        "external_api_calls": summary.get("external_api_calls"),
        "captured_transport_requests": summary.get("captured_transport_requests"),
        "artifacts": {
            "matrix": str(pkg_root() / "FULL_MATRIX_RESULTS.json"),
            "offline": str(offline_dir()),
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
