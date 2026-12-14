#!/usr/bin/env bash
# ==============================================================================
# 02_run_audits.sh - Run GATE-01..06 audits and render proof sheets
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"${SCRIPT_DIR}/epd_font.sh" proofs "$@"
