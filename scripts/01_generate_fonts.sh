#!/usr/bin/env bash
# ==============================================================================
# 01_generate_fonts.sh - Generate all epd-font v3.0.0 font assets from masters/
# Runs: precondition -> designspaces -> build (forwards any extra CLI flags)
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"${SCRIPT_DIR}/epd_font.sh" precondition "$@"
"${SCRIPT_DIR}/epd_font.sh" designspaces "$@"
"${SCRIPT_DIR}/epd_font.sh" build "$@"
