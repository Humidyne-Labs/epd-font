# `epd-font` v4.0.0 — Movable Sub-Cells (`SPEC-EPD-TILE-001` v2.0)

A 1-bit bi-level **Tile-Grammar ("Movable Sub-Cells")** font compiler, topology gatekeeper, and direct LVGL v9+ C emitter for `200 x 200 px` (`188.15 DPI`) Monochrome Electrophoretic Displays (ESP32-S3 / Waveshare 1.54" V2 SSD1681).

---

## Architecture Overview

Instead of unconstrained pixel rasterization, `epd-font` v4.0.0 synthesizes glyphs on discrete $H_m \times W_m$ macro-grids from **14 legal $2\times 2$ sub-pixel tiles ($\Sigma_{14}$)**—strictly banning the two $2\times 2$ diagonal checkerboards:

1. **Reference & Inventory (`runner/config.py`, `runner/reference.py`):**
   - Parses [GLYPH_MANIFEST.md](docs/GLYPH_MANIFEST.md) (580 active non-icon codepoints after `config/unicode_scope.json` exclusions) and [ICON_MANIFEST.md](docs/ICON_MANIFEST.md) (1,660 named PUA icons).
   - Deduplicates homoglyph aliases (`config/homoglyph_aliases.yaml`) and renders high-resolution donor silhouettes from preserved UFO 3 outlines in `masters/`.
2. **CP-SAT Tile-Grammar Solver (`tools/tile_compiler.py`):**
   - Solves optimal $\Sigma_{14}$ macro-cell grids via OR-Tools CP-SAT (`solve_tile_glyph`) with class-balanced overlap (`fg_weight=3, bg_weight=2`), horizontal/vertical seam validation, and Tiered Constraint Profiles (`A`, `B`, `C`).
3. **Multi-Strike Expansion & Style Derivation (`tools/tile_compiler.py`, `runner/pipeline.py`):**
   - Expands `1x` (`10 px` cap), `1.5x` (`15 px` cap via deterministic 14-entry `TILE_LUT_3X3`), and `2x` (`20 px` cap).
   - Derives `condensed`, `bold` (preserving tabular $10\text{ px}$ advance via $6\text{ px}$ centered `normal` numerals), and `italic` ($16^\circ$ shear + $2\text{ px}$ horizontal run repair).
4. **Deterministic Topology Gate & Bounded Decision Agents (`tools/decision_agents.py`):**
   - Audits every bitmap for $2\times 2$ checkerboards, isolated $1\times 1$ pixels, $1\text{ px}$ hairlines (`HAIRLINE_LT_2PX`), clogged counters (`COUNTER_LT_2X2`), and $\ge 4\text{ px}$ anti-confusable separation.
   - Provides JSON Schema / llama.cpp GBNF $\Sigma_{14}$ grammars and `ZeroTrustGatekeeper` (max 3 repair attempts) writing verified patches to `config/tile_overrides.yaml` or escalating to `config/review_queue.yaml`.
5. **Direct LVGL v9+ Emitter & Packager (`tools/emit_lvgl.py`, `runner/pack_dist.py`):**
   - Emits bit-exact LVGL `>= 9.6.0` `.c`/`.h` arrays (`glyph_dsc[0]` reserved, FP4 `adv_w`, continuous MSB-first 1-bpp packing, 32-bit PUA `uint16_t` cmap chunking, `SPARSE_FULL` homoglyph sharing), Strike Vault (`build/dist/humid1_epd_vault.json.gz`), CSV metrics, and `dist/` firmware packages.

---

## Quick Start (Python 3.12 `.venv`)

```powershell
# Verify isolated Python 3.12 environment
scripts\epd_font.bat --check-env

# Targeted build & topology audit (example: 1x sans normal for ASCII digits)
scripts\epd_font.bat build --scales 1x --modifiers sans --styles normal --codepoints 0x30,0x31,0x38,0x41,0x4F

# Run full verification suite
$env:PYTHONNOUSERSITE='1'
.\.venv\Scripts\python.exe -m ruff check runner/ tests/ scripts/ tools/
.\.venv\Scripts\python.exe -m mypy runner/ tests/ tools/tile_compiler.py tools/emit_lvgl.py tools/decision_agents.py
.\.venv\Scripts\python.exe -m pytest -q
```
