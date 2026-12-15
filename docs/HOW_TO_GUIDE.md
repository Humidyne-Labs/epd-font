# `epd-font` v4.1.0 — How-To Guide

## 1. Environment Setup (Python 3.12 `.venv`)

```powershell
scripts\setup_venv.bat
scripts\epd_font.bat --check-env
```

On Linux:
```bash
./scripts/setup_venv.sh
./scripts/epd_font.sh --check-env
```

## 2. Build Fonts, Proof Sheets, Headers & On-Device Test App

```powershell
# Compile all default strikes (12px normal/bold/italic + 16/20/24/32/40px normal)
scripts\01_generate_fonts.bat

# Targeted build example (specific sizes and styles)
scripts\epd_font.bat build --sizes 12,16,24 --styles normal,bold
```

Outputs are written to `build/`:
- `build/c_arrays/`: Individual LVGL v9 `.c`/`.h` font strikes, `humid1_fonts.h`, `h1os_fonts.h`, and `humid1_epd_font_test.{c,h}`.
- `build/dist/humid1_epd_vault.json.gz`: Compressed Strike Vault for zero-dependency CMake builds.
- `build/metrics/`: Per-strike `char_widths_*.csv` and `kern_pairs_*.csv`.
- `build/proofs/`: `4x` contact proof sheets (`*_4x.png`) with red borders on any failed glyphs.
- `build/audit_report.json`: Complete pass/fail and flash-budget summary.

## 3. Package & Deploy to ESP-IDF (H1OS / Waveshare 1.54" V2)

```powershell
scripts\03_pack_dist.bat
```

Copy `dist/epd-font_v4.1.0_distro/` into your ESP-IDF component directory (e.g., `components/h1os/tools/fonts/`):
- **Strike Vault mode (default):** CMake invokes `tools/humid1_cmake_font_builder.py` using `schemes/h1os_epd_v4.scheme.json` and `humid1_epd_vault.json.gz` (pure Python stdlib, `< 0.15 s`).
- **Pre-generated mode:** Pass `-DEPD_FONT_USE_PREGENERATED=ON` to compile `fonts/*.c` directly with zero Python dependency.
- **Hardware visual test:** Include `"humid1_epd_font_test.h"` and call `humid1_epd_font_test_render_page(0, NULL)` or `humid1_epd_font_test_step(+1, false, NULL)` to cycle through all strikes on your `200 x 200` panel.
