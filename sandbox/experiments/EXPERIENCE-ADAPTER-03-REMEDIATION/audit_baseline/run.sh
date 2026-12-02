#!/usr/bin/env bash
# Audit (ETR-01) harness, unchanged except for the SHA pin being a parameter.
# Usage: MENTAURY_SOUL_REPO=<checkout at $ETR_RESEARCH_SHA> MENTAURY_APP_CHECKOUT=<checkout at a8c41f83…> \
#        ETR_RESEARCH_SHA=<sha> bash run.sh <empty_out_dir> [b f r ctx d]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${MENTAURY_SOUL_REPO:?}"; : "${MENTAURY_APP_CHECKOUT:?}"; : "${ETR_RESEARCH_SHA:?}"
test "$(git -C "$MENTAURY_SOUL_REPO" rev-parse HEAD)" = "$ETR_RESEARCH_SHA"
test "$(git -C "$MENTAURY_APP_CHECKOUT" rev-parse HEAD)" = a8c41f83697fb281c051012260319b921cf2bde8
LABZIP="$MENTAURY_SOUL_REPO/sandbox/observation-lab/OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip"
echo "8e700f26bdc2a4166a37127c54dddcaa7af780da50c395e15b5cd23420f27678  $LABZIP" | sha256sum -c -
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; shift
test -z "$(ls -A "$OUT")" || { echo "out dir must be empty"; exit 2; }
LAB="$OUT/_obslab"; mkdir -p "$LAB"
python3.13 -I -c "import zipfile,sys;zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$LABZIP" "$LAB"
export OBSLAB_ROOT="$LAB/OBSERVATION-LAB-01" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$LAB/OBSERVATION-LAB-01"
unset DEEPSEEK_API_KEY OBSLAB_DEEPSEEK_API_KEY || true
cd "$HERE/harness" && python3.13 -B run_all.py "$OUT" "$@"
