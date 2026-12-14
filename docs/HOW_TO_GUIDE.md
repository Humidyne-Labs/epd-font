# `epd-font` v3.0.0 — How-To & Integration Guide

**Repository:** `https://github.com/Humidyne-Labs/epd-font`  
**Author:** Humiditron (`https://github.com/humiditron`)  
**Target Firmware:** ESP-IDF / CMake + LVGL `>= 9.6.0` (`LV_COLOR_FORMAT_I1`)

---

## 1. Environment Setup

`epd-font` enforces strict environment isolation:
1. **Host Font Compiler (`runner/`):** Requires Python 3.12 inside `<repo>/.venv` (`PYTHONNOUSERSITE=1`). Provision with `uv`:
   - **Windows:** `scripts\setup_venv.bat` (or `powershell -ExecutionPolicy Bypass -File scripts\setup_venv.ps1`)
   - **Linux:** `./scripts/setup_venv.sh`
   - **Verify:** `scripts\epd_font.bat --check-env` or `./scripts/epd_font.sh --check-env`
2. **Firmware Build-Time Emitter (`tools/fw/`):** Requires **only the Python 3 standard library** (`0` third-party packages, `< 0.15 s` runtime during `idf.py build`).

---

## 2. Core Workflows (Three Runnable Scripts)

All build, audit, and packaging steps are exposed as paired Windows (`.bat`) and Linux (`.sh`) launchers under `scripts/`:

### Step 1 — Generate Font Assets (`01_generate_fonts`)
Runs `precondition` -> `designspaces` -> `build` directly from the UFO 3 golden masters in `masters/`:
```bash
# Full build (14–40 px vector + 12–40 px Terminus + 14–40 px PUA Icons)
./scripts/01_generate_fonts.sh

# Fast subset build for iteration
./scripts/01_generate_fonts.sh --ppem 14,16,24 --modifiers sans,mono --styles normal,bold
```
Generated build outputs (all git-ignored under `build/`):
- `build/c_arrays/*.{c,h}` — LVGL `>= 9.6.0` 1-bpp font tables, `epd_fonts.h`, `humid1_fonts.h`, `h1os_fonts.h`, and `humid1_epd_font_test.{c,h}`
- `build/dist/humid1_epd_vault.json.gz` — Compressed Strike Vault (glyph bitmaps, metrics, and kerning pairs)
- `build/metrics/*.csv` — Per-strike character width and kerning CSV tables
- `build/bdf/*.{bdf,afm}` — Supplemental Adobe BDF 2.1 + AFM kerning sidecars (not included in firmware distributions)
- `build/pbm/*` — Verbose visual debug PBM/BPM dumps when `--pbm-per-glyph` is passed (not included in firmware distributions)

### Step 2 — Run Verification Gates & Visual Proofs (`02_run_audits`)
Evaluates `GATE-01` through `GATE-06`, renders `1x`, `8x` metric-annotated grids, and EPD Gaussian PSF proof sheets, and collects all full contact sheets into `build/proofs/all_full_sheets/`:
```bash
./scripts/02_run_audits.sh
# Or subset:
./scripts/02_run_audits.sh --ppem 14,16,24
```
Review `build/proofs/AUDIT.md` and `build/proofs/audit_report.json` to confirm passing status.

### Step 3 — Pack the Firmware Distribution (`03_pack_dist`)
Assembles a clean, self-contained firmware package in `dist/epd-font_v3.0.0_distro/` and `dist/epd-font_v3.0.0_distro.zip`:
```bash
# Default: both Strike Vault and pre-generated LVGL .c/.h pairs
./scripts/03_pack_dist.sh

# Strike Vault only (smallest archive; CMake emits .c/.h at configure time)
./scripts/03_pack_dist.sh --dist-mode vault

# Pre-generated LVGL .c/.h pairs only (zero Python needed at firmware build time)
./scripts/03_pack_dist.sh --dist-mode c_arrays
```
Every packed distribution includes `CMakeLists.txt`, `cmake/epd_font_esp_idf.cmake`, `tools/*.py`, `schemes/h1os_epd_v3.scheme.json`, hardware scheme JSONs, `licenses/*`, and `MANIFEST.json`, and strictly excludes `.bdf`, `.afm`, `.pbm`, `.bpm`, and debug proof PNGs.

---

## 3. ESP-IDF & CMake Integration (H1OS / LVGL `>= 9.6.0`)

### Option A — ESP-IDF Component (Recommended)
1. Copy the extracted distribution directory to `components/epd_fonts/` in your ESP-IDF project.
2. `components/epd_fonts/CMakeLists.txt` automatically detects `ESP_PLATFORM` and either:
   - Generates `.c`/`.h` files from `humid1_epd_vault.json.gz` + `schemes/h1os_epd_v3.scheme.json` into `${CMAKE_CURRENT_BINARY_DIR}/generated_fonts` using `tools/humid1_cmake_font_builder.py` (default), **or**
   - Compiles pre-generated `fonts/*.c` directly if `-DEPD_FONT_USE_PREGENERATED=ON` is set (or if no vault is present).
3. In `sdkconfig` / `lv_conf.h`, you may safely configure:
   ```c
   #define LV_FONT_CUSTOM_INCLUDE "h1os_fonts.h"
   ```
   `humid1_fonts.h` and `h1os_fonts.h` guard `#include "lvgl.h"` with `#if !defined(LV_CONF_INTERNAL_H)` and forward-declare `struct _lv_font_t` to prevent circular include errors.

### Option B — Standalone CMake Target
```cmake
include("${CMAKE_CURRENT_LIST_DIR}/components/epd_fonts/cmake/epd_font_esp_idf.cmake")

epd_font_generate_lvgl_target(
    TARGET_NAME humid1_epd_fonts
    SCHEME      "${CMAKE_CURRENT_LIST_DIR}/components/epd_fonts/schemes/h1os_epd_v3.scheme.json"
    VAULT       "${CMAKE_CURRENT_LIST_DIR}/components/epd_fonts/humid1_epd_vault.json.gz"
    OUT_DIR     "${CMAKE_CURRENT_BINARY_DIR}/generated_fonts"
)
target_link_libraries(my_firmware PRIVATE humid1_epd_fonts)
```

---

## 4. Using the On-Device LVGL Font Test API

Both `runner/serializers.py` and `tools/fw/humid1_fw_emit.py` automatically generate `humid1_epd_font_test.h` and `humid1_epd_font_test.c`, calibrated to the display geometry in `esp32s3-N8R8-hw_scheme.json` (`200 × 200 px`, `6 px` safe margin, `188 px` usable width).

### Public C API
| Function | Description |
| :--- | :--- |
| `humid1_epd_font_test_get_count()` | Returns total compiled font & icon strikes in the registry. |
| `humid1_epd_font_test_get_overview_page_count()` | Returns number of 4-row overview pages. |
| `humid1_epd_font_test_get_entry(index)` | Returns metadata struct (`symbol_name`, `family`, `style`, `size_px`, `line_height_px`, `glyph_count`, `is_icon`, `font`, `sample_utf8`). |
| `humid1_epd_font_test_render_page(index, event_cb)` | Renders a single strike with telemetry specimen lines (`Status`, `hPa`, `g/m³`, `ΔT`, trouble chars) or wrapped PUA icon grid. |
| `humid1_epd_font_test_render_overview(page_index, event_cb)` | Renders a 4-strike comparison page. |
| `humid1_epd_font_test_step(delta, overview_mode, event_cb)` | Steps forward/backward (`+1` / `-1`) with wrap-around for button or encoder navigation. |

Define `#define HUMID1_DISABLE_FONT_TEST_HARNESS 1` before including `humid1_fonts.h` if you want to exclude the test harness header in production builds.

---

## 5. Hardware & Firmware Scheme Configuration

Hardware profiles live at the repository root (`esp32s3-N8R8-hw_scheme.json` and `generic_hw.json`):
```json
{
  "schema_version": "3.0.0",
  "hw_scheme_id": "esp32s3-N8R8",
  "description": "Target hardware specification for ESP32-S3-N8R8 with 3 MByte Flash partition.",
  "chip_name": "ESP32-S3-N8R8",
  "soc_vendor": "Espressif Systems",
  "partition_bytes": 3145728,
  "display": {
    "panel": "Waveshare 1.54in V2 Monochrome EPD (SSD1681)",
    "width_px": 200,
    "height_px": 200,
    "dpi": 188.15,
    "safe_margin_px": 6,
    "color_depth_bpp": 1,
    "lvgl_color_format": "LV_COLOR_FORMAT_I1"
  }
}
```
The firmware emitter (`tools/fw/humid1_fw_emit.py`) validates `partition_bytes == 3145728` (`3 MBytes`) and `color_depth_bpp == 1` with zero silent defaults.

---

## 6. Agent & CLI Inspection Tools (`tools/agent/tools/`)

All agent tools use pure Python 3 stdlib and inspect compiled Strike Vaults, CSV metrics, supplemental BDFs, and debug PBMs:

```bash
# Inspect character width & bounding box
python3 tools/agent/tools/char_info.py --strike humid1_font_epd_sans_normal_14 --char "Δ"

# Check kerning-aware string width against the 188 px display budget
python3 tools/agent/tools/string_info.py --strike humid1_font_epd_sans_normal_16 --text "Vapor Pressure 11.9 hPa"

# Audit C/C++ LVGL screen files for label overflows
python3 tools/agent/tools/string_info.py --audit-screens --screen-dir ../h1os/main/ui

# Search PUA icons across FA7, Lucide, Phosphor, and Tabler
python3 tools/agent/tools/icon_search.py --query battery

# Inspect supplemental BDF or debug PBM files
python3 tools/agent/tools/bdf_info.py build/bdf/humid1_font_epd_sans_normal_14.bdf
python3 tools/agent/tools/pbm_info.py build/pbm/humid1_font_epd_sans_normal_14/0041_A.pbm
```
