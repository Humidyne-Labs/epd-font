# `epd-font` v4.1.0 — Hybrid SDF + Dual-Bin CP-SAT 1-Bit EPD Typography System

A deterministic 1-bit bi-level font compiler, 9-gate topology auditor, and direct LVGL v9+ C/H firmware emitter targeting `200 x 200 px` (`188.15 DPI`) monochrome Electrophoretic Displays (ESP32-S3 / Waveshare 1.54" V2 SSD1681).

## Architecture Overview

`epd-font` v4.1.0 compiles UFO 3 vector masters (`.ufoz` in `masters/`) directly into crisp, verified 1-bit monochrome bitmap strikes (`12, 16, 20, 24, 32, 40 px`) with zero manual pixel overrides (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)):

1. **Configuration & Manifests (`runner/config.py`, `config/`):**
   - Loads `config/project.toml`, `config/unicode_scope.json` (slim embedded telemetry & UI scope), `config/homoglyph_aliases.yaml` (shared `glyph_id` aliases + anti-confusable pairs), and `config/h1os_epd_v4.scheme.json`.
2. **Two-Tier Hybrid Extraction Engine (`runner/binpack_engine.py`):**
   - **High-Res Euclidean SDF Front End (`HighResDonorAligner`):** Skia `8x`/`4x` supersampling, stroke width calibration across the size ladder, horizontal affine alignment, baseline floor lock, and un-dilated aperture protection.
   - **Tier 1 (`< 20 px`):** OR-Tools CP-SAT Dual-Bin solver enforcing `2x2` ink cores, `2x2` counters, no checkerboards, no isolated pixels, and lazy topological cuts. Dense multi-stroke symbols at `< 16 px` attempt strict 2 px Profile A first and only relax to Profile B when 2 px is mathematically infeasible.
   - **Tier 2 (`>= 20 px`):** Medial-axis ridge-calibrated SDF thresholding with 3-pass deterministic topology polish.
3. **9-Gate Topology & Recognition Auditor (`runner/epd_audit.py`):**
   - Checks `CHK`, `ISO`, `HLN`, `CNT`, `BASE`, `FG_LOSS`, `HOLE_DRIFT`, `SPURIOUS_HOLE`, and `CONFUSE` across every glyph.
4. **LVGL v9+ Emitter, On-Device Test App & Firmware Packager (`tools/emit_lvgl.py`, `tools/fw/`, `runner/pack_dist.py`):**
   - Emits bit-exact LVGL `>= 9.6.0` `.c`/`.h` arrays, `humid1_fonts.h`, `h1os_fonts.h`, the interactive on-device hardware test screen (`humid1_epd_font_test.{c,h}`), Strike Vault (`humid1_epd_vault.json.gz`), CSV metrics, `4x` contact proof sheets, and a drop-in ESP-IDF CMake bundle in `dist/epd-font_v4.1.0_distro/`.

## Quick Start (Python 3.12 `.venv`)

```powershell
# Verify isolated Python 3.12 environment
scripts\epd_font.bat --check-env

# Build core strikes, umbrella headers, on-device test app, proofs, and Strike Vault
scripts\01_generate_fonts.bat

# Package drop-in ESP-IDF / CMake distribution (dist/epd-font_v4.1.0_distro/)
scripts\03_pack_dist.bat

# Run lint & verification suite
.\.venv\Scripts\python.exe -m ruff check runner/ tests/ tools/
.\.venv\Scripts\python.exe -m pytest -q
```
