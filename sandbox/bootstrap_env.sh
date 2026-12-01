#!/usr/bin/env bash
# Portable Sandbox 01 — воспроизводимая подготовка хоста.
# Не трогает main. Не подключает Crystal/Titan. Не делает LIVE API-запросов.
set -euo pipefail

export PATH="${HOME}/.local/bin:${PATH}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SANDBOX="${ROOT}/sandbox"
WORKROOT="${MENTAURY_SANDBOX_WORKROOT:-${HOME}/mentaury-portable-sandbox-01}"
PINNED_SHA="a8c41f83697fb281c051012260319b921cf2bde8"
PINNED_DIR="${MENTAURY_APP_CHECKOUT:-${HOME}/repos/velantrim-mentaury-soul-pinned-a8c41f83}"

echo "== Portable Sandbox bootstrap =="
echo "sandbox=${SANDBOX}"
echo "workroot=${WORKROOT}"

mkdir -p \
  "${WORKROOT}/venvs" \
  "${WORKROOT}/tmp-db" \
  "${WORKROOT}/logs" \
  "${WORKROOT}/results" \
  "${WORKROOT}/restores" \
  "${WORKROOT}/snapshots" \
  "${WORKROOT}/archives" \
  "${WORKROOT}/pinned-refs" \
  "${WORKROOT}/secrets-never-commit"
chmod 700 "${WORKROOT}/secrets-never-commit"

if ! command -v python3.13 >/dev/null 2>&1; then
  if command -v uv >/dev/null 2>&1; then
    uv python install 3.13.18
  else
    echo "ERROR: python3.13 отсутствует; установите uv или системный Python 3.13" >&2
    exit 1
  fi
fi

PYVER="$(python3.13 --version)"
echo "python=${PYVER}"
git --version
sqlite3 --version | head -n1

if [[ ! -d "${PINNED_DIR}/.git" ]]; then
  mkdir -p "$(dirname "${PINNED_DIR}")"
  git clone --no-checkout https://github.com/velantrian/velantrim-mentaury-soul.git "${PINNED_DIR}"
  git -C "${PINNED_DIR}" checkout --detach "${PINNED_SHA}"
fi

HEAD="$(git -C "${PINNED_DIR}" rev-parse HEAD)"
if [[ "${HEAD}" != "${PINNED_SHA}" ]]; then
  echo "ERROR: pinned checkout HEAD=${HEAD}, expected ${PINNED_SHA}" >&2
  exit 1
fi
if [[ -n "$(git -C "${PINNED_DIR}" status --porcelain)" ]]; then
  echo "ERROR: pinned checkout dirty; требуется чистое дерево" >&2
  exit 1
fi
echo "MENTAURY_APP_CHECKOUT=${PINNED_DIR}"
echo "pinned_sha=${HEAD}"

if [[ ! -x "${WORKROOT}/venvs/obslab-py313/bin/python" ]]; then
  python3.13 -m venv "${WORKROOT}/venvs/obslab-py313"
fi

mkdir -p "${SANDBOX}/state/runtime-pointers"
printf '%s\n' "${PINNED_DIR}" > "${SANDBOX}/state/runtime-pointers/MENTAURY_APP_CHECKOUT.path"
printf '%s\n' "${WORKROOT}" > "${SANDBOX}/state/runtime-pointers/WORKROOT.path"

# DeepSeek: только факт наличия, без печати значения.
if [[ -n "${DEEPSEEK_API_KEY:-}" ]]; then
  echo "DEEPSEEK_API_KEY_PRESENT=yes"
else
  echo "DEEPSEEK_API_KEY_PRESENT=no"
fi
echo "DEEPSEEK_LIVE_CALLS=forbidden_without_owner_auth"

# Архивы
EXPECTED_RUNNER_SHA="28e8eb7b44083c1800f6c06594b3be4c1671dc8df0e9bd14dcd5e9ca63fcbac6"
RUNNER_ZIP="${SANDBOX}/runner-lab/MENTAURY-CURSOR-RUNNER-LAB-01.zip"
if [[ -f "${RUNNER_ZIP}" ]]; then
  GOT="$(sha256sum "${RUNNER_ZIP}" | awk '{print $1}')"
  if [[ "${GOT}" == "${EXPECTED_RUNNER_SHA}" ]]; then
    echo "RUNNER_ARCHIVE=VERIFIED sha256=${GOT}"
    cp --update=none "${RUNNER_ZIP}" "${WORKROOT}/archives/"
  else
    echo "RUNNER_ARCHIVE=SHA_MISMATCH got=${GOT} expected=${EXPECTED_RUNNER_SHA}" >&2
    exit 1
  fi
else
  echo "RUNNER_ARCHIVE=MISSING"
fi

check_archive() {
  local name="$1"
  local expected="$2"
  local path=""
  for cand in \
    "${SANDBOX}/observation-lab/${name}" \
    "${SANDBOX}/runner-lab/${name}" \
    "${WORKROOT}/archives/${name}"
  do
    if [[ -f "${cand}" ]]; then
      path="${cand}"
      break
    fi
  done
  if [[ -z "${path}" ]]; then
    echo "ARCHIVE_MISSING=${name}"
    return
  fi
  if [[ -n "${expected}" ]]; then
    local got
    got="$(sha256sum "${path}" | awk '{print $1}')"
    if [[ "${got}" == "${expected}" ]]; then
      echo "ARCHIVE_VERIFIED=${name} sha256=${got}"
    else
      echo "ARCHIVE_PRESENT_SHA_DIFFERS=${name} got=${got} expected=${expected}"
    fi
  else
    echo "ARCHIVE_PRESENT=${name}"
  fi
}

check_archive "OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip" "8e700f26bdc2a4166a37127c54dddcaa7af780da50c395e15b5cd23420f27678"
check_archive "OBSERVATION-LAB-01.zip" ""
check_archive "EXP-MENTAURY-CONTINUITY-01-PREFLIGHT-v0.4.4.tar.gz" "2a46cfb2d862974cc3b7c741aecfe4d4f1a58cdb554503014a28d6b452593cb6"
check_archive "Preflight-v0.4.4.zip" "9626b287d29a86d640ac203e857d9f1787faa489a8aae493eaca54ba7f402d02"
check_archive "Preflight v0.4.4.zip" "9626b287d29a86d640ac203e857d9f1787faa489a8aae493eaca54ba7f402d02"
check_archive "OBSERVATION-LAB-01-HANDOFF.zip" "24c7c028d3f7b6d4e1bb25885d4fdaa63a351046e84c83df16619feca90bb323"

echo "NEXT: FIXTURE restore via HANDOFF_RUNBOOK; no LIVE/C0-C6 without owner auth"

cat > "${WORKROOT}/pinned-refs/CRYSTAL_TITAN_REFS.json" <<'JSON'
{
  "crystal": {
    "url": "https://github.com/velantrian/velantrim-exocortex-crystal",
    "sha": "383926ec7981462e60bad62c8334f1d5a5ede4e0",
    "connected": false
  },
  "titan": {
    "url": "https://github.com/velantrian/Velantrim-ExoCortex-Titan",
    "sha": "155f20ddecdadca3591cdcbcfcbe6c216ac77ab1",
    "connected": false
  }
}
JSON

echo "BOOTSTRAP_OK"
echo "NEXT: разместить OBSERVATION-LAB-01-CONTEXT-CONTINUITY.zip и выполнить HANDOFF_RUNBOOK.md"
