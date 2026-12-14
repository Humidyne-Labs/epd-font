#!/usr/bin/env bash
# ==============================================================================
# setup_venv.sh — Provision isolated Python 3.12 .venv via uv (Linux/POSIX)
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${REPO_ROOT}"

if ! command -v uv >/dev/null 2>&1; then
    echo "[!] uv is required to provision the Python 3.12 .venv." >&2
    echo "    Install uv: https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 2
fi

uv venv .venv --python 3.12
VENV_PY="${REPO_ROOT}/.venv/bin/python"
uv pip install --python "${VENV_PY}" -r requirements.txt
"${VENV_PY}" --version
echo "[+] .venv provisioned successfully at ${REPO_ROOT}/.venv"
