#!/usr/bin/env bash
# ==============================================================================
# 02_run_audits.sh - Run Topology & Anti-Confusable audits and 4x proofs
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"${SCRIPT_DIR}/epd_font.sh" proofs "$@"
