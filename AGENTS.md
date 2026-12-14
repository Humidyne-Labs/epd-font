# `epd-font` v4.0.0 — Master Engineering Specification & Agent Invariants

This file constitutes the authoritative, always-active engineering and behavioral specification for autonomous agents and maintainers working on **`epd-font` v4.0.0 (`SPEC-EPD-TILE-001` v2.0 — Tile-Grammar Fonts / "Movable Sub-Cells")** targeting 1-bit Electrophoretic Displays (EPD) on ESP32-S3 (`Waveshare 1.54" V2 / SSD1681`, `200 x 200 px`, `188.15 DPI`).

---

## 1. Core Engineering Philosophy

1. **Movable Sub-Cells ($\Sigma_{14}$ Tile-Grammar Architecture):**
   - Instead of unconstrained pixel rasterization or vector-to-MSDF approximations, glyphs are synthesized on discrete $H_m \times W_m$ macro-grids from **14 legal $2\times 2$ sub-pixel tiles ($\Sigma_{14}$)** (`tools/tile_compiler.py`), strictly banning the two $2\times 2$ diagonal checkerboards (`[[1,0],[0,1]]` and `[[0,1],[1,0]]`).
   - **CP-SAT Combinatorial Synthesis + Deterministic Morphology + Bounded Decision Agents:** OR-Tools CP-SAT (`solve_tile_glyph`) solves tile placement against high-resolution UFO 3 donor silhouettes (`runner/reference.py`), `validate_glyph_topology` enforces physical pixel invariants, and locally hosted VLM/LLM decision agents (`tools/decision_agents.py`) act strictly as bounded repair routers under Zero-Trust verification (max 3 attempts) into `config/tile_overrides.yaml` or `config/review_queue.yaml`.
2. **Top-Down Architectural Integrity & Two-Strike Law:**
   - Never layer ad-hoc post-solve pixel mutators or per-codepoint special cases inside `runner/`.
   - When a build stage or validation gate fails repeatedly (**Two-Strike Rule**), **STOP IMMEDIATELY**, isolate the root cause at the architectural level, and revise the plan rather than applying fragile workarounds.
3. **Fix the Source or Override Config (`SOURCE-OVER-PIPELINE`):**
   - Verified manual or agent-proposed tile fixes belong declaratively in `config/tile_overrides.yaml` (or donor `.glif` outlines in `masters/`), never hardcoded inside `runner/` or `tools/tile_compiler.py`.

---

## 2. Rigid Hardware & LVGL v9 Runtime Constraints (`H1OS-STD-001`)

1. **188.15 DPI 1-Bit Electrophoretic Display (`Waveshare 1.54" V2 / SSD1681`):**
   - **Geometry & Margins:** `200 x 200 px` (`0.135 mm` pixel pitch, `188.15 DPI`), `6 px` left/right margins (`<= 188.0 px` usable string width).
   - **Strict 1-Bit Bi-Level (`LV_COLOR_FORMAT_I1`, `LV_FONT_FMT_TXT_PLAIN`):** `100%` opacity (`LV_OPA_COVER`); zero grayscale anti-aliasing, alpha blending, or dithering.
2. **Direct LVGL v9+ C Emitter Contract (`tools/emit_lvgl.py`):**
   - `glyph_dsc[0]` MUST always be reserved as `{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0}`.
   - `adv_w` is stored in FP4 (1/16th pixel) units: `adv_w = advance_px * 16`.
   - Bitmaps are packed MSB-first row-by-row as a continuous bitstream with no per-row padding, padded to a byte boundary only at the end of each glyph.
   - 32-bit PUA cmaps (`U+E000–U+102BB`) MUST be partitioned so every subtable satisfies `cp - range_start <= 0xFFFF` (`uint16_t` offsets).
   - Homoglyph aliases (`config/homoglyph_aliases.yaml`) share a single canonical `glyph_id` via `LV_FONT_FMT_TXT_CMAP_SPARSE_FULL` (`glyph_id_ofs_list`).
3. **Icon Flash ROM Budget (`config/icon_tiers.yaml` & `config/icon_fallback_map.yaml`):**
   - Partition the 1,660 PUA icons into **Tier 1 (Core UI, ~150 icons)** compiled across all sizes (`12, 16, 20, 24, 32 px`) within `<= 192 KB` and **Tier 2 (Extended Catalog, ~1,510 icons)** compiled only at explicitly requested manifest sizes to respect the `3 MByte` (`3,145,728` bytes) hardware flash partition.

---

## 3. `SPEC-EPD-TILE-001` v2.0 Metric Box, Profiles, Expansion & Styles

1. **Unified Line Box (`config/font_metrics.yaml`):**
   - `1x` (`10 px` cap height / 5 macro-rows, `8 px` x-height, `2 px` descender `ofs_y = -2`, `4 px` diacritic headroom, `14 px` telemetry / `16 px` Latin-1 line height).
   - `1.5x` (`15 px` cap, `12 px` x-height, `3 px` descender, `6 px` headroom, `21 / 24 px` line height) via deterministic 14-entry `TILE_LUT_3X3`.
   - `2x` (`20 px` cap, `16 px` x-height, `4 px` descender, `8 px` headroom, `28 / 32 px` line height) via exact $2\times$ nearest-neighbor repeat.
2. **Tiered Constraint Profiles:**
   - **Profile A:** `0–9`, `A–Z`, primary SI units (`°`, `%`, `Ω`, `Δ`, `Σ`), basic operators (`+ - = < > ± × ÷`), 8-way arrows (`U+2190–U+2199`). Enforces $\ge 2\text{ px}$ orthogonal foreground strokes (every foreground pixel inside a $2\times 2$ solid block) and $\ge 2\times 2$ empty counter kernels.
   - **Profile B:** Lowercase `a–z`, Latin-1 accented letters, remaining Greek, and dense math operators (`U+2200–U+22FF`). Keeps $\ge 2\text{ px}$ primary stem while allowing $1\text{ px}$ secondary crossbars/counters; forbids checkerboards and isolated $1\times 1$ pixels.
   - **Profile C:** $6\times 6\text{ px}$ ($3\times 3$ macro-cell) super/subscripts (`U+1D62–U+1D65`, `U+2070–U+209C`, `² ³ ¹ ª º`) and small punctuation. Allows $1\text{ px}$ strokes/counters; forbids checkerboards and isolated $1\times 1$ pixels.
3. **Conflict-Free Style Derivation & Anti-Confusables:**
   - Tabular glyphs (`0–9, + - = < >`) draw `normal` in `6 px` (3 macro-cols) centered inside an `8 px` box (`10 px` advance) so `bold` expands to `8 px` inside the identical `10 px` advance without collapsing counters.
   - `italic` applies a $16^\circ$ row-shear followed by a $2\text{ px}$ horizontal run-length repair pass and checkerboard cleanup.
   - Non-aliased confusable pairs (`0` vs `O`, `1` vs `I`/`l`/`|`, `5` vs `S`, `8` vs `B`) MUST maintain $\ge 4\text{ px}$ aligned Hamming distance.
4. **Zero-Trust Constrained Agent Guardrails (`tools/decision_agents.py`):**
   - Local VLMs/LLMs MUST use strict JSON Schema or llama.cpp GBNF grammar restricting outputs to $\Sigma_{14}$, and every candidate patch MUST pass `validate_glyph_topology()` + Hamming checks (max 3 attempts) before persistence to `config/tile_overrides.yaml`.

---

## 4. Engineering Nomenclature & Technical Lexicon Policy

Strictly adhere to professional **Embedded Systems Hardware and Software Engineering** standards in all persisted repository content (code, comments, git commits, documentation, and test ledgers).

| Prohibited Jargon / Slang | Required Engineering Term | Technical Context |
| :--- | :--- | :--- |
| **stand-down / stand down** | **sleep transition / power down / suspend** | Low-power or inactive state transition. |
| **sentinel / sentry / bouncer** | **monitor / supervisor / watchdog / gate** | Automated gate, verifier, or audit check. |
| **tripwire** | **threshold / limit trigger** | Quantitative boundary triggering a gate failure. |
| **sprint / sortie / mission** | **pass / build run / audit pass** | Execution pass of a compiler or verification stage. |
| **recon / reconnaissance** | **probing / inspection / querying** | Inspecting BDF, PBM, or tile-grid structures. |
| **payload** | **data buffer / artifact / bitmap table** | Serialized glyph data or JSON report. |
| **scaffold purge / purge** | **removal / erase / clear / pruning** | Deleting obsolete code, caches, or stale artifacts. |
| **neutralize** | **clear / reset / disable** | Clearing buffers or disabling an obsolete path. |
| **kill / terminate (non-POSIX)** | **halt / disable / abort** | Graceful shutdown or process stop. |
| **fallback / fall back** | **default / recovery mode** | Recovery logic *(Exception: `fallback` is permitted for LVGL `.fallback` / `fallback_symbol` and `SPEC-EPD-TILE-001` `icon_fallback_map.yaml` / `fallbacks` identifiers).* |
| **doctrine / dogma** | **standard / architecture / specification** | Engineering rules and design specifications. |

---

## 5. Pipeline Architecture, Environment Isolation & Verification Suite

1. **Five-Stage v4 Pipeline (`config/recipe.yaml`):**
   - `reference_inventory` (`runner/config.py`, `runner/reference.py`): Parses `docs/GLYPH_MANIFEST.md` (580 active codepoints) + `docs/ICON_MANIFEST.md` (1,660 icons), deduplicates `config/homoglyph_aliases.yaml`, and renders donor silhouettes from `masters/`.
   - `solve_tile_grammar` (`tools/tile_compiler.py`, `runner/pipeline.py`): OR-Tools CP-SAT $\Sigma_{14}$ synthesis on $1\times$ macro-grids.
   - `topology_and_uniqueness_gate` (`tools/tile_compiler.py`, `runner/pipeline.py`): $1\times / 1.5\times / 2\times$ expansion, style derivation, `validate_glyph_topology()`, and `validate_anti_confusables()`.
   - `decision_agent_repair` (`tools/decision_agents.py`): Bounded local VLM/LLM repair with Zero-Trust validation.
   - `emit_lvgl_and_pack` (`tools/emit_lvgl.py`, `runner/pack_dist.py`): LVGL v9+ `.c`/`.h`, Strike Vault, CSV metrics, $4\times$ proofs, and `dist/` packaging.
2. **Python 3.12 Isolation:**
   - All Python commands MUST execute inside `<repo>/.venv` (`scripts/epd_font.bat` or `./scripts/epd_font.sh`) with `PYTHONNOUSERSITE=1`.
3. **Agent Tool Routing:**
   - Use `tools/agent/tools/` (`char_info.py`, `string_info.py`, `icon_search.py`, `bdf_info.py`, `pbm_info.py`, `font_catalog_info.py`) or `embedded-ops` MCP tools before writing ad-hoc parsing scripts.
4. **Mandatory Verification Suite:**
   - `ruff check runner/ tests/ scripts/ tools/`
   - `mypy runner/ tests/ tools/tile_compiler.py tools/emit_lvgl.py tools/decision_agents.py`
   - `pytest -q`
