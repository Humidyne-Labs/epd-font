# `epd-font` v5.0.0 — Engineering Specification & Maintainer Invariants

Authoritative specification for **`epd-font` v5.0.0 (Anisotropic Hybrid SDF + Surgical CP-SAT)** targeting 1-bit Electrophoretic Displays (ESP32-S3 / Waveshare 1.54" V2 SSD1681, `200 x 200 px`, `188.15 DPI`, LVGL `>= 9.6.0`).

## 1. Core Architecture & Stem Contract

1. **Anisotropic Hybrid SDF + Surgical CP-SAT (`epd_v5/align.py`, `epd_v5/sdf_direct.py`):**
   - Parametric Iosevka TTFs (`EPDSans23`: `width=650`, `Regular=600`, `Bold=900`, `xHeight=620`, `eight="two-circles"`) are rasterized at `8x` with 1D horizontal dilation (`kx=5` Regular, `kx=9` Bold, `kx=7` Italic at `14 px`; `0` vertical growth), followed by bicubic `8x` affine grid-fit and even center-stem parity (`<= 14 px`).
   - **Hard Stem Contract (`>= 14 px` floor):** Vertical stems `>= 2 px` (Normal & Italic) and `>= 3 px` (Bold); horizontal crossbars `>= 1 px`.
   - **3-Layer Onion Rasterizer:** Pure SDF threshold (`0.44` Normal/Italic, `0.42` Bold) + 8-connected ISO filter -> deterministic skin-tag polish -> OpenCV topology gate (`REJECTED_COUNTER`, `REJECTED_ISLAND`, `SPURIOUS_HOLE`) triggering minimal-Hamming surgical CP-SAT repair only on failing glyphs.
2. **Terminus 12 px Bold & Tier-1 UI Icons (`epd_v5/bitmap_source.py`):**
   - `masters/terminus/ter-u12b.bdf` parsed bit-exact at `12 px` Bold for micro UI labels.
   - `masters/icons/fa7_solid.otf` (53 core icons) and `masters/icons/lucide.ttf` (37 core icons) compiled via 8x Pillow/FreeType at `14, 16, 20, 24 px` (zero UFO/Skia dependencies).
3. **Post-Raster Registration & Kerning (`epd_v5/register.py`):**
   - Locked integer `MetricLines` calibrated from solved `H`, `x`, `p`; `Q` registered as a tall descender.
   - 1-bpp silhouette kerning (`compute_silhouette_kern`) with anti-checkerboard guard.

## 2. Hardware & LVGL v9.6+ Runtime Contract

- **Display:** `200 x 200 px`, `188.15 DPI`, `6 px` safe margin (`188 x 188 px` usable), strict 1-bpp (`LV_COLOR_FORMAT_I1`, `LV_FONT_FMT_TXT_PLAIN`, `LV_OPA_COVER`).
- **Flash Budget:** Total `.rodata` must fit within `3,145,728` bytes (`config/esp32s3_n8r8_hw.json`).
- **LVGL Emitter (`epd_v5/export_lvgl.py`):** `glyph_dsc[0]` reserved zero sentinel; FP4 `adv_w = advance_px * 16`; continuous MSB-first 1-bpp bitstream; `uint16_t`-safe `FORMAT0_TINY` / `SPARSE_TINY` cmaps; sorted `lv_font_fmt_txt_kern_pair_t`; umbrella `h1os_fonts.h` + `CMakeLists.txt`.
- **ESP32-S3 Font Bench Component (`firmware/esp32s3_font_bench/`):** 5-screen `200 x 200` on-device benchmark with deterministic `epd_font_bench_btn_next_cb` / `epd_font_bench_btn_prev_cb` and LVGL event adapters.

## 3. Repository Compartments

1. **Configs:** `config/epd_font_v5.json`, `config/esp32s3_n8r8_hw.json`, `config/icons_tier1.json`.
2. **Synthesis & Export Engine:** `epd_v5/` (`align.py`, `topology.py`, `sdf_direct.py`, `solver.py`, `register.py`, `bitmap_source.py`, `export_lvgl.py`, `pack.py`, `iosevka.py`, `render.py`, `cli.py`).
3. **ESP32-S3 Firmware Component:** `firmware/esp32s3_font_bench/` (`CMakeLists.txt`, `include/epd_font_bench.h`, `src/epd_font_bench.c`).
4. **Native Font Masters & Licenses:** `masters/terminus/ter-u12b.bdf`, `masters/icons/fa7_solid.otf`, `masters/icons/lucide.ttf`, `masters/licenses/`.
5. **Specs & Checkpoints:** `docs/specs/SPEC-EPD-FONT-001.md`, `docs/specs/HYBRID_SDF_CHECKPOINT.md`.

## 4. Verification Suite

```bash
ruff check epd_v5/
pytest -q epd_v5/tests/
```
