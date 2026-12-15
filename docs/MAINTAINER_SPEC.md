# `epd-font` v4.1.0 — Maintainer Specification

## 1. Core Contracts
- **Hybrid Solver (`runner/binpack_engine.py`):** Tier 1 (`< 20 px`) uses OR-Tools CP-SAT with `2x2` ink-box and `2x2` counter-box constraints; Tier 2 (`>= 20 px`) uses ridge-calibrated SDF thresholding and 3-pass deterministic polish (`_polish_display`).
- **9-Gate Auditor (`runner/epd_audit.py`):** `CHK`, `ISO`, `HLN`, `CNT`, `BASE`, `FG_LOSS`, `HOLE_DRIFT`, `SPURIOUS_HOLE`, and `CONFUSE`.
- **Dense Micro-Symbol Policy:** Every glyph attempts strict 2 px Profile A first. Only genuinely dense multi-stroke symbols (`PROFILE_B_DENSE_MICRO_CHARS`) at `< 16 px` may pass under Profile B when strict 2 px is mathematically infeasible.
- **Homoglyphs & Scope:** Cross-script homoglyphs share a single `glyph_id` via `config/homoglyph_aliases.yaml`; unused codepoints are excluded in `config/unicode_scope.json`.
- **LVGL v9+ Contract (`tools/emit_lvgl.py`):** Reserved `glyph_dsc[0]`, FP4 `adv_w`, continuous MSB-first 1-bpp packing, `uint16_t` PUA cmap chunking, and `LV_FONT_FMT_TXT_CMAP_SPARSE_FULL` homoglyph aliasing.

## 2. Verification Gates Before Release
1. `python tools/lint_configs.py` — 0 config or master inventory errors.
2. `ruff check runner/ tests/ tools/` — 0 lint errors.
3. `pytest -q` — all unit, pipeline, firmware vault emitter, and `gcc -fsyntax-only` C checks pass.
4. `build/audit_report.json` — `failure_count == 0` and `flash_budget_ok == true`.
