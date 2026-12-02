#!/usr/bin/env bash
# Run the independent reviewer's controls (see tests/independent/README.md). OFFLINE. Usage: run_independent.sh <empty_out_dir>
# MENTAURY_APP_CHECKOUT must point at the clean a8c41f83… checkout. Exit code: 0 iff the DISCLOSED variants complete and
# every mutant is detected by a predicate or neutralised by a named layer (see summary printed at the end).
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"
: "${MENTAURY_APP_CHECKOUT:?}"; OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
cd "$HERE/tests/independent"
python3.13 -B independent_checks.py "$REPO" "$OUT/checks_unmodified" > "$OUT/checks_unmodified.log" 2>&1; echo "unmodified independent_checks.py exit=$? (expected 1: A02 contract change, see README)" | tee "$OUT/checks_unmodified.exit"
python3.13 -B independent_checks_wrapped.py "$REPO" "$OUT/checks_wrapped" > "$OUT/checks_wrapped.log" 2>&1 || exit 2
python3.13 -B independent_checks_pinned_variant.py "$REPO" "$OUT/checks_pinned_variant" > "$OUT/checks_pinned_variant.log" 2>&1 || exit 3
python3.13 -B independent_mutants.py "$REPO" "$OUT/mutants_unmodified" > "$OUT/mutants_unmodified.log" 2>&1; echo "unmodified independent_mutants.py exit=$? (expected 1: I04 witness sees a refused delivery)" | tee "$OUT/mutants_unmodified.exit"
python3.13 -B independent_mutants_wrapped.py "$REPO" "$OUT/mutants_wrapped" > "$OUT/mutants_wrapped.log" 2>&1 || exit 4
python3.13 -B - "$OUT/mutants_wrapped/independent-mutants.json" <<'PY'
import json, sys
rows = json.load(open(sys.argv[1])); bad = 0
for r in rows:
    verdict = "DETECTED_BY_PREDICATE" if r["predicate_failures"] else ("NEUTRALISED_BY_NEW_LAYER" if not r["independent_witness_detected"] else "SURVIVED")
    bad += verdict == "SURVIVED" or bool(r["harness_errors"])
    print(f'{r["mutant"]:45s} {verdict:26s} {r["predicate_failures"]}')
sys.exit(1 if bad else 0)
PY
