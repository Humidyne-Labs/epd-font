# `epd-font` v5.0.0

Deterministic 1-bpp bitmap font synthesis, LVGL `>= 9.6.0` C/H exporter, and ESP32-S3 on-device font benchmark suite targeting `200 x 200 px` (`188.15 DPI`) monochrome e-paper displays.

## Font Pack (`dist/h1os_epd_v5/`)

- **`EPDSans23` (`Normal / Bold / Italic`, `14 px` floor):** `14, 16, 20 px` (`Normal / Bold / Italic`) and `24, 32 px` (`Normal / Bold`) using **Anisotropic Hybrid SDF + Surgical CP-SAT Repair** (`>= 2 px` vertical stems on Normal/Italic, `>= 3 px` on Bold, `1 px` horizontal crossbars).
- **`Terminus 12 px Bold`:** Bit-exact `12 px` micro-label strike (`masters/terminus/ter-u12b.bdf`).
- **Tier-1 UI Icons (`14, 16, 20, 24 px`):** Native Font Awesome 7 Solid (`masters/icons/fa7_solid.otf`, 53 core icons) + Lucide Regular (`masters/icons/lucide.ttf`, 37 core icons) with UTF-8 C string macros in `h1os_fonts.h`.
- **Total Flash Footprint:** `70,355` bytes (`2.24%` of the `3 MiB` ESP32-S3 partition budget) across 22 strikes.

## Quick Commands

```bash
# 1. Build full H1OS v5.0.0 LVGL font pack into dist/h1os_epd_v5/
python -m epd_v5 build-pack --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted"

# 2. Render 14px 2px/3px full charset proof & 200x200 EPD mockup
python -m epd_v5 sheets \
  --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
  --out-dir "build/epd_v5_14px_23" \
  --sizes 14 \
  --mode hybrid_23

# 3. Lint and test
ruff check epd_v5/
pytest -q epd_v5/tests/
```

## ESP-IDF Integration

Drop both components into your ESP-IDF project's `components/` directory:
1. `dist/h1os_epd_v5/` (`h1os_fonts.h` + 22 LVGL v9.6+ font `.c`/`.h` files + `CMakeLists.txt`)
2. `firmware/esp32s3_font_bench/` (`epd_font_bench.h` — 5-screen `200 x 200` test bench with `epd_font_bench_btn_next_cb` / `epd_font_bench_btn_prev_cb` and LVGL button event callbacks)
