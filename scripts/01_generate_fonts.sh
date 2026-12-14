#!/usr/bin/env bash
# ==============================================================================
# 01_generate_fonts.sh - Generate all epd-font v4.0.0 Tile-Grammar font assets
# Runs: build (SPEC-EPD-TILE-001 v2.0, forwards any extra CLI flags)
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"${SCRIPT_DIR}/epd_font.sh" build "$@"
