#!/usr/bin/env bash
# ==============================================================================
# 03_pack_dist.sh — Pack clean ESP-IDF/CMake firmware distribution into dist/
# Default: --dist-mode both (Strike Vault + LVGL C/H + Test API + CMake + Licenses)
# Pass e.g. `--dist-mode vault` or `--dist-mode c_arrays` to override.
# ==============================================================================
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"${SCRIPT_DIR}/epd_font.sh" pack "$@"
