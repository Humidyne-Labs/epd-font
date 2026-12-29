# `epd-font` Architecture (`epd_v5`)

`epd_v5` compiles parametric Iosevka TTFs, native Terminus BDF bitmaps, and Tier-1 UI icon fonts into strict 1-bpp LVGL `>= 9.6.0` C font arrays targeting `200 x 200 px` (`188.15 DPI`) 1-bit electrophoretic displays (ESP32-S3 / Waveshare 1.54" V2 SSD1681). See [`docs/decisions/0001-hybrid-sdf-cpsat-pipeline.md`](docs/decisions/0001-hybrid-sdf-cpsat-pipeline.md) for the rationale behind the Hybrid SDF + Surgical CP-SAT design and [`docs/specs/SPEC-EPD-FONT-001.md`](docs/specs/SPEC-EPD-FONT-001.md) for the formal specification.

## Repository Layout

- `config/` — Declarative JSON manifests (`epd_font_v5.json`, `esp32s3_n8r8_hw.json`, `icons_tier1.json`)
- `epd_v5/` — Python synthesis, verification, proof-rendering, and LVGL v9.6+ C export engine (plus `epd_v5/tests/`)
- `firmware/esp32s3_font_bench/` — 5-screen `200 x 200` ESP-IDF/LVGL on-device benchmark component (`CMakeLists.txt`, `include/epd_font_bench.h`, `src/epd_font_bench.c`)
- `masters/` — Native bitmap/icon masters and upstream SPDX licenses (see [`masters/README.md`](masters/README.md))
- `docs/decisions/` — MADR 4.0.0 architecture decision records
- `docs/specs/` — Formal technical specifications and research checkpoints

## Pipeline Stages & Module Map

1. **Configuration & Fail-Fast Validation (`epd_v5/config.py`, `epd_v5/pack_config.py`)**
   - `config.py` defines style specs (`StyleSpec`, `DEFAULT_STYLES`), glyph classification sets, telemetry Unicode ranges, and `IosevkaPlanSpec` TOML generation.
   - `pack_config.py` parses `epd_font_v5.json`, `esp32s3_n8r8_hw.json`, and `icons_tier1.json` into frozen, slotted dataclasses (`PackConfig`, `HardwareConfig`, `IconsManifestConfig`), raising `ConfigFileNotFoundError` or `ConfigError` on invalid input.
2. **Iosevka Donor Build & Loading (`epd_v5/iosevka.py`)**
   - Loads pre-built unhinted 3-style TTF bundles (`StyleBundle`: Regular, Bold, Italic) or triggers bounded-timeout in-place `npm run build` runs (`build_in_place`).
3. **Stage 1 — 8x Anisotropic Alignment (`epd_v5/align.py`)**
   - Renders Iosevka TTFs at `8x` supersampling with optional 1D horizontal dilation (`anisotropic_kx_8x`, zero vertical growth), bicubic `8x` affine grid-fit (`affine_grid_fit_8x`), and symmetric center-stem parity (`<= 14 px`).
   - Produces `AlignedDonor` with `cov_lo`, unbiased SDF/coverage weights (`w_obj`), concave open-bay protection (`aperture_mask`), and donor topological invariants (`donor_fg`, `donor_bg`, `donor_hole_masks`).
4. **Stage 2 + Stage C — Hybrid SDF, CP-SAT & Topology Gate (`epd_v5/sdf_direct.py`, `epd_v5/solver.py`, `epd_v5/topology.py`, `epd_v5/bitmap_ops.py`)**
   - `bitmap_ops.py` provides shared 1-bpp isolated-pixel stripping, trimming, and clipped RGB blitting.
   - `sdf_direct.py` implements the 3-layer rasterizer: coverage threshold + 8-connected ISO filter -> deterministic skin-tag polish -> OpenCV topology gate (`evaluate_topology`) triggering minimal-Hamming CP-SAT repair only on failing glyphs.
   - `topology.py` verifies `C_fg`, `C_bg`, and counter area invariants and emits polarity-aware `LazyCut` (`EXCLUSION` / `INCLUSION`) constraints.
   - `solver.py` provides full pixel-direct CP-SAT synthesis (`solve_glyph`, `solve_once`) used for proof sheets and canary floor discovery (`epd_v5/sweep.py`).
5. **Native Bitmap & Icon Sources (`epd_v5/bitmap_source.py`)**
   - `rasterize_terminus_bdf` decodes `masters/terminus/ter-u12b.bdf` bit-exact with zero resampling.
   - `rasterize_icon_ttf` rasterizes `masters/icons/fa7_solid.otf` and `masters/icons/lucide.ttf` at `8x` via Pillow/FreeType.
6. **Stage 3 — Registration & Silhouette Kerning (`epd_v5/register.py`)**
   - Calibrates locked integer `MetricLines` from solved `H`, `x`, and `p`, registers glyphs to zero vertical jitter (`register_glyph`), and computes 1-bpp silhouette kerning pairs (`compute_silhouette_kern`) with anti-checkerboard protection.
7. **LVGL v9.6+ C Emission & Pack Assembly (`epd_v5/export_lvgl.py`, `epd_v5/pack.py`)**
   - `export_lvgl.py` packs continuous MSB-first 1-bpp bitstreams (`pack_1bpp_msb`), builds `uint16_t`-safe `FORMAT0_TINY` / `SPARSE_TINY` cmaps (`build_lvgl_cmaps`), and emits per-strike `.c`/`.h` files plus umbrella headers (`h1os_fonts.h`, `humid1_fonts.h`) and `CMakeLists.txt`.
   - `pack.py` orchestrates all configured strikes, wires `.fallback` chains (Text -> FA7 Solid -> Lucide Regular), copies SPDX licenses + `NOTICE.txt`, and enforces the hardware flash `.rodata` budget (`FlashBudgetExceededError`).
8. **Proof Rendering, Sweeps & CLI (`epd_v5/render.py`, `epd_v5/sweep.py`, `epd_v5/cli.py`, `epd_v5/__main__.py`)**
   - `render.py` renders 1x/3x/4x canary sheets, full charset sheets, and `200 x 200` EPD mockups using exhaustive `RenderMode` dispatch.
   - `cli.py` exposes subcommands `build-font`, `proof`, `sheets`, `sweep`, and `build-pack`.

## Module Dependency Direction

```text
cli.py -> pack.py, render.py, sweep.py, iosevka.py
pack.py -> pack_config.py, iosevka.py, align.py, sdf_direct.py, register.py, bitmap_source.py, export_lvgl.py
render.py -> align.py, sdf_direct.py, solver.py, register.py, bitmap_ops.py, config.py
sdf_direct.py -> solver.py, topology.py, bitmap_ops.py, config.py
solver.py -> topology.py, config.py
align.py -> topology.py, config.py
register.py -> bitmap_ops.py, config.py
bitmap_source.py -> bitmap_ops.py, pack_config.py
export_lvgl.py -> pack_config.py
```

## Runtime & Hardware Invariants

- **Display:** `200 x 200 px`, `188.15 DPI`, `6 px` safe margin (`188 x 188 px` usable), strict 1-bpp (`LV_COLOR_FORMAT_I1`, `LV_FONT_FMT_TXT_PLAIN`, `LV_OPA_COVER`).
- **Hard Stem Contract (`>= 14 px` floor):** Vertical stems `>= 2 px` (Normal & Italic) and `>= 3 px` (Bold); horizontal crossbars `>= 1 px`.
- **Flash Budget:** Total compiled `.rodata` must stay within `3,145,728` bytes (`config/esp32s3_n8r8_hw.json`).
- **LVGL Emitter Contract:** `glyph_dsc[0]` reserved zero sentinel; FP4 `adv_w = advance_px * 16`; continuous MSB-first 1-bpp bitstream; sorted `lv_font_fmt_txt_kern_pair_t`; circular-include-safe `h1os_fonts.h` / `humid1_fonts.h`.

## Local Verification

See [`CONTRIBUTING.md#required-local-gates`](CONTRIBUTING.md#required-local-gates) for the canonical lint, format, strict type-check, and test commands.
