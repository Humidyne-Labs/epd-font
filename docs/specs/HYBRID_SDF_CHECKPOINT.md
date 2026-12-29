# `epd_v5` Hybrid SDF + Surgical CP-SAT Revert Checkpoint

**Status:** Verified baseline (`927/927` on `14`/`16 px`, `308/309` on `12 px` with unified `EPDSansSdf`).
**Purpose:** Exact parameter and pipeline snapshot enabling deterministic revert if experimental `raw8x` / `raw8x_cpsat` modes regress.

## 1. Unified Iosevka Build Parameters (`EPDSansSdf`)

| Parameter | Value | Notes |
| :--- | :--- | :--- |
| `plan_name` | `EPDSansSdf` | Built in-place (`ttf-unhinted::EPDSansSdf`) |
| `spacing` | `quasi-proportional-extension-only` | Prevents Bold `m`/`w` collapse |
| `width_shape` | `620` | Preserves diagonal coverage at `12 px` |
| `regular_weight` | `500` | Medium; solid `1–2 px` stems at `12–16 px` |
| `bold_weight` | `900` | Heavy; unmistakable contrast across `12–16 px` |
| `italic_angle` | `8.5` (`oblique`) | Clean slant without stroke breakage |
| `cap` / `ascender` | `810` / `810` | Maximizes usable vertical pixel budget |
| `x_height` | `600` | Keeps 3-bar glyphs (`e`, `a`, `s`, `8`) open |
| `leading` | `1140` | Compact telemetry line height |
| `var_zero` | `slashed` | Disambiguates `0` vs `O` |
| `var_eight` | `two-circles` | Two balanced open loops at `12–16 px` |
| `var_a` | `double-storey-serifless` | Distinct from `o` |
| `var_g` | `single-storey-flat-hook-serifless` | Open descender hook |
| `var_w` / `capital-w` | `rounded-vertical-sides-serifless` | Three clean vertical stems |
| `var_percent` | `dots` | Clean 1-bpp `%` at `12 px` |

## 2. Pipeline Architecture (`--mode hybrid`)

1. **Stage 1 — `8x` Affine Grid-Fit (`epd_v5/align.py:align_donor_glyph`):**
   - Renders TTF at `8x` (`size_px * 8`), thresholds `< 128`, extracts tight ink bounds.
   - Resamples via bicubic interpolation (`affine_grid_fit_8x`) to exact integer pixel bounds (`target_w * 8 x target_h * 8`) with `pad_px = 2`.
   - Enforces `min_w_px = 3 * w_stem_min + 2` for `THREE_STEM_GLYPHS` (`m, w, M, W`).
   - Enforces **even** width parity (`0`) for `SYMMETRIC_CENTER_STEM_GLYPHS` (`T, Y, I, W, w, M, m`) at `size_px <= 14` (and `w_stem_min % 2` at `>= 16 px`).
   - Computes `cov_lo` (exact `8x8` area coverage) and Euclidean SDF (`w_obj`).
2. **Stage 2 — Onion Hybrid Rasterization (`epd_v5/sdf_direct.py:rasterize_hybrid_sdf_cpsat`):**
   - **Layer 1 (Pure SDF):** `cov_lo >= cov_cutoff` (`0.44` Regular/Italic, `0.42` Bold) + **8-connected** `_remove_isolated_pixels`.
   - **Layer 2 (Skin-Tag Polish):** `_polish_skin_tags` removes lone 1-px orthogonal spurs protruding from flat 3-px bars when `cov_lo < 0.62`.
   - **Layer 3 (Surgical Minimal-Hamming CP-SAT Repair):** Runs OpenCV `evaluate_topology(..., min_counter_area_px=1, max_bg_holes=donor.donor_bg)`.
     - If `ADMITTED` (~98–99% of glyphs): returns Layer 2 bitmap verbatim (zero CP-SAT edits).
     - If rejected (`REJECTED_COUNTER`, `REJECTED_ISLAND`, or `SPURIOUS_HOLE`): invokes `_repair_sdf_with_cpsat` anchored to `base_bmp` with flip cost `max(25, round(abs(cov_lo - cov_cutoff) * 1000))`, 8-connected ISO constraint, and up to `MAX_LAZY_CUTS = 5` OpenCV cuts.
3. **Stage 3 — Post-Raster Registration & Kerning (`epd_v5/register.py`):**
   - Calibrates locked integer `MetricLines` from solved `H`, `x`, `p`.
   - Applies 1-bpp silhouette kerning (`compute_silhouette_kern`, `layout_line_positions`) with anti-CHK guard.

## 3. Exact Revert Command

```bash
python -m epd_v5 sheets \
  --ttf-dir "<IOSEVKA_REPO>/dist/EPDSansSdf/TTF-Unhinted" \
  --out-dir "build/epd_v5_hybrid_test" \
  --sizes 12 14 16 \
  --mode hybrid
```

## 4. Verified Baseline Metrics (`build/epd_v5_hybrid_test`)

- `12 px`: Regular `103/103`, Bold `103/103`, Italic `102/103` (Italic `G` only)
- `14 px`: Regular `103/103`, Bold `103/103`, Italic `103/103` (`309/309`)
- `16 px`: Regular `103/103`, Bold `103/103`, Italic `103/103` (`309/309`)
- Test suite: `ruff check epd_v5/` (exit `0`), `pytest -q epd_v5/tests/` (`7 passed`).
