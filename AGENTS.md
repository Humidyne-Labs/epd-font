# `epd-font` v4.1.0 — Engineering Specification & Maintainer Invariants

Authoritative specification for **`epd-font` v4.1.0 (Hybrid SDF + Dual-Bin CP-SAT)** targeting 1-bit Electrophoretic Displays (ESP32-S3 / `Waveshare 1.54" V2 / SSD1681`, `200 x 200 px`, `188.15 DPI`, LVGL `>= 9.6.0`).

## 1. Core Architecture & Invariants

1. **Hybrid SDF + Dual-Bin CP-SAT (`runner/binpack_engine.py`):**
   - Vector masters (`.ufoz` in `masters/`) are rasterized via Skia at `8x` (`< 20 px`) or `4x` (`>= 20 px`) into an exact Euclidean SDF (`HighResDonorAligner`).
   - **Tier 1 (`< 20 px`):** OR-Tools CP-SAT enforces `2x2` ink cores (`HLN`), `2x2` enclosed counters (`CNT`), no checkerboards (`CHK`), no isolated pixels (`ISO`), and lazy cuts for `SPURIOUS_HOLE` and `FG_LOSS`. Dense symbols at `< 16 px` attempt strict 2 px Profile A first and only relax to Profile B when strict 2 px is mathematically infeasible.
   - **Tier 2 (`>= 20 px`):** Medial-axis ridge-calibrated SDF thresholding + 3-pass deterministic polish (`_polish_display`).
2. **Zero Per-Codepoint Pixel Hacks (`SOURCE-OVER-PIPELINE`):**
   - Never add ad-hoc per-codepoint bitmap mutators in `runner/`. Fix donor geometry in `masters/`, declarative aliasing in `config/homoglyph_aliases.yaml`, or scope in `config/unicode_scope.json`.
3. **9-Gate Auditor (`runner/epd_audit.py`):**
   - Every compiled glyph is audited for `CHK`, `ISO`, `HLN`, `CNT`, `BASE`, `FG_LOSS`, `HOLE_DRIFT`, `SPURIOUS_HOLE`, and `CONFUSE`.

## 2. Hardware & LVGL v9+ Runtime Contract (`H1OS-STD-001`)

- **Display:** `200 x 200 px`, `188.15 DPI` (`0.135 mm` pitch), `6 px` safe margin (`188 px` usable width), strict 1-bit bi-level (`LV_COLOR_FORMAT_I1`, `LV_FONT_FMT_TXT_PLAIN`, `LV_OPA_COVER`).
- **Flash Budget:** Total font rodata must fit within the `3 MByte` (`3,145,728` bytes) hardware partition (`esp32s3-N8R8-hw_scheme.json`).
- **LVGL Emitter (`tools/emit_lvgl.py`):**
  - `glyph_dsc[0]` reserved as `{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0}`.
  - `adv_w` stored in FP4 (`advance_px * 16`); continuous MSB-first 1-bpp bitstream per glyph; 32-bit PUA cmaps chunked to `uint16_t` offsets; homoglyph aliases share `glyph_id` via `LV_FONT_FMT_TXT_CMAP_SPARSE_FULL`.
- **Drop-In Firmware Package (`runner/pack_dist.py`, `tools/fw/`):**
  - Stages `humid1_epd_vault.json.gz`, `fonts/*.{c,h}`, `fonts/humid1_fonts.h`, `fonts/h1os_fonts.h`, `fonts/humid1_epd_font_test.{c,h}`, `schemes/h1os_epd_v4.scheme.json`, `metrics/*.csv`, `CMakeLists.txt`, `cmake/epd_font_esp_idf.cmake`, `tools/*.py`, hardware schemes, and `licenses/`.

## 3. Repository Compartments

1. **Font Engine & Auditor:** `runner/binpack_engine.py`, `runner/epd_audit.py`, `runner/ufo_utils.py`, `masters/`.
2. **Configuration:** `config/project.toml`, `config/h1os_epd_v4.scheme.json`, `config/homoglyph_aliases.yaml`, `config/unicode_scope.json`, `config/icon_tiers.yaml`, `config/icon_fallback_map.yaml`, `config/icons.yaml`.
3. **Pipeline & Scripts:** `runner/config.py`, `runner/pipeline.py`, `runner/epd_font_cli.py`, `scripts/`.
4. **Firmware & Tests:** `tools/emit_lvgl.py`, `tools/fw/`, `tests/`.
5. **Distribution Packaging:** `runner/pack_dist.py`, `build/`, `dist/`.

## 4. Verification Suite

```bash
ruff check runner/ tests/ tools/
pytest -q
```
