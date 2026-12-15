#!/usr/bin/env bash
# ==============================================================================
# epd_font.sh — Isolated Python 3.12 CLI wrapper for epd-font v4.1.0
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV_PY="${REPO_ROOT}/.venv/bin/python"

if [[ ! -x "${VENV_PY}" ]]; then
    echo "[!] Missing .venv Python 3.12 environment at '${VENV_PY}'." >&2
    echo "    Run: ./scripts/setup_venv.sh" >&2
    exit 2
fi

export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1

exec "${VENV_PY}" "${REPO_ROOT}/runner/epd_font_cli.py" "$@"
