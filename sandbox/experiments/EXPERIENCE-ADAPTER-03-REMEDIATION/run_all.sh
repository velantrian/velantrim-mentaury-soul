#!/usr/bin/env bash
# Reproduce the whole remediation evidence set (OFFLINE: no network, no LLM, no API key).
# Exit status is NON-ZERO if any regression verdict is bad, any mutant is not as declared, or a gate self-test fails (set -e).
# Requires: python3.13, git; MENTAURY_APP_CHECKOUT = clean checkout at a8c41f83697fb281c051012260319b921cf2bde8.
# Usage: MENTAURY_APP_CHECKOUT=<path> bash run_all.sh <empty_out_dir>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${MENTAURY_APP_CHECKOUT:?}"
test "$(git -C "$MENTAURY_APP_CHECKOUT" rev-parse HEAD)" = a8c41f83697fb281c051012260319b921cf2bde8
test -z "$(git -C "$MENTAURY_APP_CHECKOUT" status --porcelain)"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
test -z "$(ls -A "$OUT")" || { echo "out dir must be empty"; exit 2; }
unset DEEPSEEK_API_KEY OBSLAB_DEEPSEEK_API_KEY || true
export PYTHONDONTWRITEBYTECODE=1
cd "$HERE/tests"
python3.13 -B regression.py "$OUT/regression" --route both
python3.13 -B mutation_audit.py "$OUT/mutation"
python3.13 -B gate_selftest.py "$OUT/gate_selftest" > /dev/null   # T01/T02: the drivers' exit codes really reflect verdicts
python3.13 -B causal_compat.py "$OUT/causal_compat" > /dev/null
python3.13 -B - "$OUT" <<'PY'
import json, subprocess, sys, platform, hashlib
from pathlib import Path
out = Path(sys.argv[1]); here = Path.cwd().parents[3]
g = lambda *a: subprocess.run(["git", "-C", str(here), *a], capture_output=True, text=True).stdout.strip()
meta = {"repo_head": g("rev-parse", "HEAD"), "repo_dirty_files": g("status", "--porcelain").splitlines(), "python": platform.python_version(),
        "obslab_zip_sha256": hashlib.sha256((here / "sandbox/observation-lab/OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip").read_bytes()).hexdigest()}
(out / "META.json").write_text(json.dumps(meta, indent=1) + "\n")
print(meta)
PY
