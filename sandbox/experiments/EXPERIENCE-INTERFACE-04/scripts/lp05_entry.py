#!/usr/bin/env python3
"""LIVE-PILOT-05 entry (EI-04): общий путь; transport pluggable.

--transport fixture              → InjectedTransport, FIXTURE auth
--transport injected_authorized  → InjectedTransport через LIVE entry (test-only)
--transport real_live            → NetworkLiveTransport (offline: blocked без Owner GO)

B01–B03: ключ из окружения; nonce до HTTP; без мутации предоставленной авторизации.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from api_key import ApiKeyError, resolve_api_key
from auth_gates import AuthError, compute_scoring_hashes, validate_live_auth, write_hashes_sidecar
from evidence import EvidenceJournal
from orchestrator import PLANNED_TOTAL, run_matrix
from paths import EXPECTED_APP_BASELINE, EXPECTED_CORPUS_ARCHIVE_SHA, offline_dir, pkg_root, repo_root
from run_lock import RunIdentityError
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


def _run_dir_for(run_id: str, *, live_mode: bool) -> Path:
    return offline_dir() / ("live_runs" if live_mode else "fixture_runs") / run_id


def _crash_report(*, run_id: str, live_mode: bool, auth_class: str, exc: BaseException) -> dict:
    """Восстановить счётчики из журнала; не объявлять неизвестное как 0 вызовов."""
    root = _run_dir_for(run_id, live_mode=live_mode)
    journal_path = root / "EVIDENCE.jsonl"
    if journal_path.exists():
        counts = EvidenceJournal(journal_path).call_counters()
        return {
            "ok": False,
            "stage": "run_matrix",
            "authorization_class": auth_class,
            "error": str(exc),
            "error_class": type(exc).__name__,
            "run_id": run_id,
            "run_dir": str(root),
            "journal_recovered": True,
            "journal_counters": counts,
            "external_api_calls": "UNKNOWN_IF_AMBIGUOUS"
            if counts.get("ambiguous")
            else counts.get("external_api_attempted", 0),
            "attempted_calls": counts.get("attempted"),
            "completed_calls": counts.get("completed"),
            "failed_calls": counts.get("failed"),
            "ambiguous_calls": counts.get("ambiguous"),
        }
    return {
        "ok": False,
        "stage": "run_matrix",
        "authorization_class": auth_class,
        "error": str(exc),
        "error_class": type(exc).__name__,
        "run_id": run_id,
        "journal_recovered": False,
        "external_api_calls": "UNKNOWN_NO_JOURNAL",
        "note": "crash before durable journal — do not treat as zero external calls",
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
        live_mode = False
        transport = InjectedTransport()
    elif args.transport == "injected_authorized":
        # B03: не мутировать предоставленные поля авторизации для прохождения проверки
        if args.auth_file:
            auth = load_auth(args.auth_file)
        else:
            auth = make_test_only_auth(run_id=args.run_id, head=head)
        transport_fixture = True
        allow_network = False
        live_mode = False
        transport = InjectedTransport()
    else:
        auth = load_auth(args.auth_file)
        transport_fixture = False
        allow_network = bool(args.allow_network)
        live_mode = True
        # B01: ключ из окружения до HTTP; отсутствие/placeholder → exit до транспорта
        try:
            key = resolve_api_key(explicit=None, allow_synthetic_offline=False)
        except ApiKeyError as exc:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "stage": "api_key",
                        "error": str(exc),
                        "external_api_calls": 0,
                        "http_attempted": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2
        try:
            # Thinking mode: long completions; no auto-retries
            transport = NetworkLiveTransport(allow_network=allow_network, api_key=key, timeout=300.0)
        except ApiKeyError as exc:
            print(
                json.dumps(
                    {"ok": False, "stage": "api_key", "error": str(exc), "external_api_calls": 0, "http_attempted": False},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2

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

    try:
        summary = run_matrix(
            run_id=args.run_id,
            transport=transport,
            auth=auth,
            actual_head=head,
            transport_fixture=transport_fixture,
            allow_network=allow_network,
            live_mode=live_mode,
            clean_tree_required=live_mode,
        )
    except (RunIdentityError, ApiKeyError) as exc:
        print(json.dumps(_crash_report(run_id=args.run_id, live_mode=live_mode, auth_class=auth_class, exc=exc), ensure_ascii=False, indent=2))
        return 2
    except Exception as exc:  # noqa: BLE001
        print(json.dumps(_crash_report(run_id=args.run_id, live_mode=live_mode, auth_class=auth_class, exc=exc), ensure_ascii=False, indent=2))
        return 3 if live_mode else 1

    out = {
        "ok": bool(summary.get("pass")),
        "transport": args.transport,
        "authorization_class": auth_class,
        "planned": PLANNED_TOTAL,
        "completed": summary.get("completed_calls"),
        "attempted": summary.get("attempted_calls"),
        "failed": summary.get("failed_calls"),
        "ambiguous": summary.get("ambiguous_calls"),
        "external_api_calls": summary.get("external_api_calls"),
        "journal_counters": summary.get("journal_counters"),
        "captured_transport_requests": summary.get("captured_transport_requests"),
        "artifacts": {
            "run_dir": summary.get("run_dir"),
            "matrix": str(Path(str(summary.get("run_dir") or "")) / "FULL_MATRIX_RESULTS.json"),
            "evidence": summary.get("evidence_journal"),
            "offline": str(offline_dir()),
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
