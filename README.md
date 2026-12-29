# `epd-font` v5.0.0

Deterministic 1-bpp bitmap font synthesis, LVGL `>= 9.6.0` C/H exporter, and ESP32-S3 on-device font benchmark suite targeting `200 x 200 px` (`188.15 DPI`) monochrome e-paper displays.

## Font Pack (`dist/h1os_epd_v5/`)

- **`EPDSans23` (`Normal / Bold / Italic`, `14 px` floor):** `14, 16, 20 px` (`Normal / Bold / Italic`) and `24, 32 px` (`Normal / Bold`) compiled with **Anisotropic Hybrid SDF + Surgical CP-SAT Repair**.
- **`Terminus 12 px Bold`:** Bit-exact `12 px` micro-label strike (`masters/terminus/ter-u12b.bdf`).
- **Tier-1 UI Icons (`14, 16, 20, 24 px`):** Font Awesome 7 Solid (53 core icons) + Lucide Regular (37 core icons) with UTF-8 C string macros in `h1os_fonts.h`.
- **Flash Footprint:** `70,355` bytes (`2.24%` of the `3 MiB` ESP32-S3 partition budget) across 22 strikes.

## Install

See [`CONTRIBUTING.md`](CONTRIBUTING.md#toolchain-prerequisites) for Python and optional Iosevka prerequisites, then install in editable mode:

```bash
pip install -e ".[dev]"
```

## Quickstart

```bash
# Build full H1OS v5.0.0 LVGL font pack into dist/h1os_epd_v5/
python -m epd_v5 build-pack --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted"

# Render 14 px 2px/3px full charset proof and 200x200 EPD mockup
python -m epd_v5 sheets \
  --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
  --out-dir "build/epd_v5_14px_23" \
  --sizes 14 \
  --mode hybrid_23
```

## ESP-IDF Integration

Drop both components into your ESP-IDF project's `components/` directory:

1. `dist/h1os_epd_v5/` (`h1os_fonts.h`, `humid1_fonts.h`, 22 LVGL v9.6+ `.c`/`.h` font files, `CMakeLists.txt`, and `licenses/`).
2. `firmware/esp32s3_font_bench/` (`epd_font_bench.h` — 5-screen `200 x 200` on-device test bench).

## Documentation

- [`REMEDIAL.md`](REMEDIAL.md) — Plain-English onboarding guide and operator workbook (`REM-SPEC-001`)
- [`REMEDIAL.html`](REMEDIAL.html) — Illustrated, zero-JavaScript visual companion with inline SVG diagrams
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — Pipeline stages, module map, repository layout, and hardware/LVGL invariants
- [`CONTRIBUTING.md`](CONTRIBUTING.md#required-local-gates) — Prerequisites, required local lint/type/test gates, and review rubric
- [`CHANGELOG.md`](CHANGELOG.md) — Chronological technical release history
- [`masters/README.md`](masters/README.md) — Native bitmap/icon masters and upstream SPDX license archive
- [`docs/decisions/0001-hybrid-sdf-cpsat-pipeline.md`](docs/decisions/0001-hybrid-sdf-cpsat-pipeline.md) — Architecture Decision Record (MADR 4.0.0)
- [`docs/specs/SPEC-EPD-FONT-001.md`](docs/specs/SPEC-EPD-FONT-001.md) — Formal technical specification

## Contributing

Run the checks in [`CONTRIBUTING.md#required-local-gates`](CONTRIBUTING.md#required-local-gates) before submitting changes.

## License

MIT — see [`LICENSE`](LICENSE). Third-party font licenses are archived in [`masters/licenses/`](masters/README.md).
