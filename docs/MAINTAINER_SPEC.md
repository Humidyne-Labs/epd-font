# `epd-font` v4.0.0 — Maintainer Specification (`SPEC-EPD-TILE-001` v2.0)

## 1. Core Contracts
- **Tile Grammar ($\Sigma_{14}$):** 14 legal $2\times 2$ macro-cells in `tools/tile_compiler.py` (`0..13`); both $2\times 2$ diagonal checkerboards are banned across all scales (`1x`, `1.5x`, `2x`).
- **Tiered Constraint Profiles:**
  - **Profile A:** `0–9`, `A–Z`, primary SI units (`°`, `%`, `Ω`, `Δ`, `Σ`), basic operators (`+ - = < > ± × ÷`), 8-way arrows (`U+2190–U+2199`). Requires every foreground pixel inside a $2\times 2$ solid block and $\ge 2\times 2$ empty kernel in every enclosed hole.
  - **Profile B:** Lowercase `a–z`, Latin-1 accented letters, remaining Greek, and math operators (`U+2200–U+22FF`). Requires $\ge 2\text{ px}$ primary stem when height $\ge 4$ and width $\ge 3$; permits $1\text{ px}$ secondary crossbars/counters.
  - **Profile C:** $6\times 6\text{ px}$ ($3\times 3$ macro-cell) super/subscripts and small punctuation.
- **Line Box (`config/font_metrics.yaml`):**
  - `1x`: `10 px` cap, `8 px` x-height, `2 px` descender (`ofs_y = -2`), `4 px` diacritic headroom, `14 / 16 px` line height.
  - `1.5x`: `15 px` cap, `12 px` x-height, `3 px` descender, `6 px` headroom, `21 / 24 px` line height (`TILE_LUT_3X3`).
  - `2x`: `20 px` cap, `16 px` x-height, `4 px` descender, `8 px` headroom, `28 / 32 px` line height.
- **LVGL v9+ Emitter (`tools/emit_lvgl.py`):**
  - `glyph_dsc[0]` reserved all zeros; `adv_w = advance_px * 16`; continuous MSB-first 1-bpp packing; 32-bit PUA `uint16_t` cmap chunking; `LV_FONT_FMT_TXT_CMAP_SPARSE_FULL` for homoglyph aliases (`config/homoglyph_aliases.yaml`).
- **Zero-Trust Decision Agents (`tools/decision_agents.py`):**
  - Bounded local VLM/LLM repair loop (max 3 attempts) constrained to $\Sigma_{14}$ JSON Schema / GBNF grammar; only patches passing `validate_glyph_topology()` and anti-confusable Hamming checks persist to `config/tile_overrides.yaml`.
