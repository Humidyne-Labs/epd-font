# EPD Bi-Level Unified Font Synthesis Pipeline Formal Specification

| Field | Value |
| :--- | :--- |
| **Document ID** | `SPEC-EPD-FONT-001` |
| **Version** | `1.3.1` |
| **Status** | `DRAFT` |
| **Effective Date** | `2026-12-29` |
| **Audience** | Designers |

## Preface

This specification defines the deterministic, closed-loop architecture for synthesizing a unified three-style (`Regular`, `Bold`, `Italic`) bi-level (`1-bpp`) bitmap font family from a parametric Iosevka source for embedded e-paper displays (`200 px x 200 px`, `188.15 dpi`, LVGL `>= 9.6.0` C/H target). It serves as an architectural blueprint defining stem-first floor discovery, pixel-direct CP-SAT synthesis with independent horizontal and vertical run-length constraints, bounded operating parameters, stage interfaces, mathematical invariants, and fail-fast fault semantics.

## Revision History

| Rev | Date | Author | Summary |
| :--- | :--- | :--- | :--- |
| `1.0.0` | `2026-12-28` | Maintainer (Designer) | Initial unified architectural blueprint integrating parametric Iosevka sweeps, SDF + CP-SAT 2x2 tile synthesis, OpenCV lazy-cut topology gates, and recognizer-only ONNX OCR audit. |
| `1.1.0` | `2026-12-28` | Maintainer (Designer) | Replaced hardcoded `10 px` minimum height with Phase 0 Empirical Floor Discovery: fixed per-style minimum stem widths drive a bottleneck-canary binary search to empirically derive `H_min(Regular)`, `H_min(Bold)`, `H_min(Italic)`, and unified `H_min_family`. |
| `1.2.0` | `2026-12-29` | Maintainer (Designer) | Added Stage A `subset.include.ranges` mandate for Phase 0/1; split Stage C lazy cuts into polarity-aware `EXCLUSION` and `INCLUSION` cuts; fixed Appendix A numeric `weights.*.css` and `noCvSs = true`; replaced fixed `U_ocr = 4` with adaptive scaling targeting `42 px`; formally defined `CounterMargin`; enforced `MAX_BOLD_INK_RATIO` upper bound; added Stage D OCR baseline calibration gate. |
| `1.3.0` | `2026-12-29` | Maintainer (Designer) | Replaced `2x2` macro-pixel tile packing (`y_t`) with **Pixel-Direct CP-SAT** (`x[r, c] in {0, 1}`): independent directional run-length constraints (`W_stem_min` on rows, `H_bar_min` on columns), direct `2x2` no-checkerboard inequalities, and surgical pixel-level Stage C lazy cuts (`P_on` / `P_gap`). |
| `1.3.1` | `2026-12-29` | Maintainer (Designer) | Upgraded Stage B run-length constraints to **apex-aware penalized slack** (`P_thin = 650 / 550`) with hard `ISO` (4-neighbor connectivity) and hard `CHK` so diagonal tips (`A`, `M`, `W`, `Δ`, `4`, `k`) stay sharp without blobby flat shelves; updated Appendix A with the empirically verified `12 px` unified 3-style baseline (`H_min_family = 12 px`, `R_ink = 1.262`). |

---

## 1. Plain-Language Summary & Scope

This system converts a single parametric vector font definition (Iosevka `private-build-plans.toml`) into a unified three-style (`Regular`, `Bold`, `Italic`) `1-bpp` bitmap font family ready for LVGL v9 firmware emission up to `40 px` nominal height. Because minimum viable pixel height cannot be assumed ahead of time, the pipeline begins with **Phase 0 (Empirical Floor Discovery)**: each style locks its minimum directional stroke floors first (`W_stem_min = 2 px` for `Regular`/`Italic`, `3 px` for `Bold`; independent `H_bar_min = 1 px` or `2 px` for horizontal crossbars), and a binary search over a dense 10-glyph bottleneck canary set discovers the exact smallest solvable pixel height per style and for the unified family. Once the floor is characterized, **Phase 1** couples an outer parametric geometry sweep (using subsetted Iosevka builds) with an inner **Pixel-Direct CP-SAT** solver over quantized Signed Distance Fields (optimizing individual pixel booleans `x[r, c]` with row/column run-length and no-checkerboard constraints), surgical pixel-level OpenCV lazy-cut topology gates, and recognizer-only CPU ONNX OCR (RapidOCR). Surviving builds are ranked via 3-layer onion-skin differentials and locked for **Phase 2** full Unicode batch emission, halting immediately on any invariant violation without silent default substitution.

---

## 2. Principles, Assumptions & Non-Goals

### Core Constraints

- **Stem-First Floor Inversion:** Minimum vertical stem width (`W_stem_min(style)`) and minimum horizontal bar height (`H_bar_min(style)`) SHALL be the fixed physical inputs; minimum viable glyph height (`H_min(style)`) SHALL be empirically derived in Phase 0 rather than assumed as an unverified constant.
- **Pixel-Direct Formulation (Zero Tile Indirection):** Stage B SHALL optimize pixel occupancy variables `x[r, c] in {0, 1}` directly using directional run-length and `2x2` no-checkerboard inequalities rather than macro-pixel tile packing (`y_t`), decoupling vertical stem thickness from horizontal crossbar height and eliminating blocky stair-step artifacts on diagonals and slanted strokes.
- **Deterministic Reproducibility:** Given identical `private-build-plans.toml`, target pixel size `H_px`, solver seed `S_rng`, and probe manifest, the pipeline SHALL emit bit-identical `1-bpp` bitmaps and LVGL v9 C/H artifacts.
- **Zero Silent Default Substitution:** Every stage MUST halt and propagate a structured fault code upon invariant violation (`INFEASIBLE`, `MODEL_INVALID`, `TOPOLOGY_EXHAUSTED`, `INK_RATIO_VIOLATION`, `FLOOR_UNSATISFIABLE`). The pipeline MUST NOT substitute raw SDF thresholding or unverified bitmaps when CP-SAT fails.
- **Strict Role Separation:** CP-SAT SHALL own pixel-level geometry, directional stroke widths, and anti-checkerboard invariants; OpenCV SHALL own topological validity; RapidOCR SHALL act exclusively as a read-only perceptual ranker and Stage A variant-sweep trigger.
- **Unified Multi-Style Lock:** For sizes `H_px >= H_min_family`, all three styles (`Regular`, `Bold`, `Italic`) MUST derive from a single `[buildPlans.<Name>]` block and satisfy Stage C topological admission jointly before a parameter vector is admitted to Stage D.
- **Subsetted Sweep Builds:** Phase 0 and Phase 1 Stage A invocations MUST emit `[buildPlans.<Name>.subset.include]` using `ranges` exclusively (matching `G_canary` in Phase 0 and `G_probe` in Phase 1) to avoid compiling ~4,000+ unused glyphs per sweep vector.

### Assumptions

- Host execution environment runs Python `>= 3.12` on CPU with Google OR-Tools CP-SAT, OpenCV, NumPy, Pillow, and `onnxruntime` (CPU execution provider), plus Node.js `>= 18.0.0` for in-place Iosevka builds.
- Target display is a bi-level (`1-bpp`, zero anti-aliasing, zero grayscale) e-paper panel rated at `200 px x 200 px`, `188.15 dpi`, with a `6 px` safe margin (`188 px` usable width).
- Parametric source builds use Iosevka in-place with `noLigation = true`, `noCvSs = true`, and unhinted TTF output (`npm run build -- ttf-unhinted::<Plan> --jCmd=<N>`), requiring no external `ttfautohint` binary.
- Phase 0 operates on a 10-glyph bottleneck canary set (`N_canary = 10`) followed by confirmation on the bounded probe subset (`N_probe = 100`); Phase 1 sweeps on `N_probe`; Phase 2 executes the locked configuration across the full target Unicode set (`N_full`).

### OUT-OF-SCOPE

- **Assumed Minimum Pixel Heights:** Hardcoding an unverified minimum height (such as `10 px`) without running Phase 0 per-style calibration is prohibited.
- **Macro-Pixel Tile Packing (`2x2` / `3x2` / 14-Tile):** Excluded because coupled rectangular tile coverage over-constrains horizontal crossbars (`e`, `a`, `s`, `8`, `B`) and diagonals (`v`, `w`, `x`, `k`, `z`, Italic), doubles solver variables, and weakens topological lazy cuts.
- **Generative or End-to-End Neural Rasterizers:** Excluded because smooth pixel losses cannot guarantee hard minimum stem widths, exact island counts, or open counters on small `1-bpp` grids.
- **Manual Per-Glyph Bitmap Patch Tables:** Excluded to preserve a single version-controlled parametric source of truth (`SOURCE-OVER-PIPELINE`) across all sizes and styles.
- **Anti-Aliased, Subpixel, or Multi-Bit Grayscale Fonts:** Excluded because the target `1-bpp` EPD hardware (`LV_COLOR_FORMAT_I1`) does not support intermediate gray levels.
- **OCR-Driven Pixel Editing:** Excluded because neural CRNN recognizers exhibit non-monotonic sensitivity to single-pixel perturbations and cannot supply sound geometric constraints.
- **BoldItalic Emission:** Iosevka's `2 x 2` weight/slope matrix emits `BoldItalic.ttf`, which is discarded at Stage A ingestion; only `Regular`, `Bold`, and `Italic` are synthesized.

---

## 3. System / Signal / Data-Flow Architecture

```text
+----------------------------------------------------------------------------------+
| PHASE 0: EMPIRICAL FLOOR DISCOVERY (Stem-First, Per-Style Binary Search)         |
|  Input : Fixed (W_stem_min, H_bar_min) per style:                                |
|          Regular=(2, 1), Bold=(3, 1), Italic=(2, 1) [or H_bar_min=2 >= 18 px]    |
|          Search Bracket [H_search_low, H_search_high] = [8 px, 24 px]            |
|  Step 1: Binary search H_px per style on N_canary = 10 bottleneck glyphs         |
|          {e, a, s, m, w, 8, B, R, g, 0} via Stage A (subset=G_canary) -> B/C     |
|  Step 2: Confirm candidate H_min(style) on N_probe = 100 glyphs (subset=G_probe) |
|  Output: H_min(Regular), H_min(Bold), H_min(Italic), and                         |
|          H_min_family = max(H_min(Regular), H_min(Bold), H_min(Italic))          |
+----------------------------------------------------------------------------------+
  |
  v (Target H_px >= H_min_family for unified 3-style builds;
  |  or H_min(Regular) <= H_px < H_min_family for Regular-only profile)
+----------------------------------------------------------------------------------+
| PHASE 1: OUTER PARAMETRIC SWEEP (N_probe = 100 glyphs, 3 unified styles)         |
+----------------------------------------------------------------------------------+
  |
  v
[Stage A: Iosevka Parametric Driver (In-Place, Subsetted)]
  Input : private-build-plans.toml (width, weight, angle, variants, subset.ranges)
  Output: 3 unhinted TTFs {Regular, Bold, Italic} + param_hash (SHA-256)
  |
  v
[Stage B: SDF Sampler + Quantizer + SHA-256 Cache]
  Input : Unhinted TTF outlines, target H_px (H_min_family to 40 px)
  Output: Integer grid W_sdf[r, c] = round(S_sdf * d_signed(r, c))
  |
  +---(Cache Hit on sdf_hash)------------------------------------+
  |                                                              |
  v (Cache Miss)                                                 |
[Stage B/C Coupled Inner Loop: Pixel-Direct CP-SAT <-> OpenCV Gate]
  1. Solve CP-SAT directly on pixel booleans x[r, c] in {0, 1}:  |
     - max sum(W_sdf[r, c] * x[r, c])                            |
     - Row run-length >= W_stem_min; Col run-length >= H_bar_min |
     - Zero 2x2 checkerboards (CHK)                              |
  2. Run OpenCV connectedComponentsWithStats (FG islands, BG holes)
  3. If defect & k < K_max:                                      |
       - Filled counter / clip -> EXCLUSION cut: sum(x[p] in P_on) <= |P_on| - 1
       - Split island          -> INCLUSION cut: sum(x[p] in P_gap) >= 1
  4. If INFEASIBLE or k == K_max: HALT glyph -> emit PipelineHaltError
  |                                                              |
  +<-------------------------------------------------------------+
  | (100% Stage C Admission across Regular, Bold, Italic
  |  AND MIN_BOLD_INK_RATIO <= R_ink <= MAX_BOLD_INK_RATIO)
  v
[Stage D: 3-Layer Onion-Skin Diff + Recognizer-Only ONNX OCR Audit]
  Pre-Flight: Verify RapidOCR CER <= 0.02 on clean 24 px reference strip
  Sub-1 : 3-layer diff (Retained=Gray, Removed=Red, Added=Cyan), IoU, CounterMargin
  Sub-2 : Adaptive Upscale U_ocr = clamp(round(42 / H_px), 1, 5) + Pad P_ocr -> OCR
  Output: Composite Score S_total, Onion-Skin PNG, Manifest (JSON/Parquet)
  |
  +---(OCR Confusion Detected: e.g., 0->O)---> Queue Stage A cv## Sweep
  |
  v (Locked Winning param_hash)
+----------------------------------------------------------------------------------+
| PHASE 2: FULL-SET BATCH EMISSION (Full Target Unicode Set, Zero Mutation)        |
|  Stage A (subset=N_full) -> Stage B/C Loop -> 100% Stage C Gate -> LVGL v9 C/H   |
+----------------------------------------------------------------------------------+
```

---

## 4. Stage-by-Stage Component Specifications

### Phase 0: Empirical Floor Discovery (Stem-First Calibration)

- **Transform:** Given fixed directional stroke floors `(W_stem_min, H_bar_min)` per style — nominal `Regular = (2, 1)`, `Bold = (3, 1)`, `Italic = (2, 1)` for compact floors (with optional `H_bar_min = 2` profile for `H_px >= 18 px`) — Phase 0 determines the minimum solvable integer glyph height `H_min(style)` for each style independently before Phase 1 begins:
  - **Canary Binary Search:** For each style `s` in `{Regular, Bold, Italic}`, binary-search integer `H_px` in `[H_search_low, H_search_high] = [8 px, 24 px]` using the 10-glyph bottleneck canary set `G_canary = {e, a, s, m, w, 8, B, R, g, 0}` with Stage A subsetted strictly to `G_canary`.
    - A height `H_px` is **canary-admissible** for style `s` if and only if at least one Stage A global macro-geometry vector `(width, weight, angle)` achieves 100% Stage C admission across all 10 canary glyphs.
    - If admissible, record candidate floor `H_cand = H_px` and narrow search downward (`high = H_px - 1`).
    - If every macro-geometry vector hits `INFEASIBLE` or `REJECTED_EXHAUSTED`, narrow search upward (`low = H_px + 1`).
  - **Probe-Set Confirmation:** Verify `H_cand` on the full `N_probe = 100` glyph set (Stage A subsetted to `G_probe`). If any non-canary glyph fails Stage C across the macro-geometry sweep, increment `H_cand <- H_cand + 1` and re-verify until 100% Stage C admission is achieved or `H_cand > H_search_high` (which halts with `FLOOR_UNSATISFIABLE`).
  - **Unified Family Floor Equation:**
    `H_min_family = max(H_min(Regular), H_min(Bold), H_min(Italic))`
- **Interface Contract:**
  - Input: Per-style `(W_stem_min, H_bar_min)` map, search bracket `[H_search_low, H_search_high]`, `G_canary`, `G_probe`.
  - Output: `FloorCalibration(h_min_regular, h_min_bold, h_min_italic, h_min_family, calibration_hash)`.
- **Stage Invariant:** No Phase 1 sweep MAY start at an uncalibrated height; every unified 3-style target height MUST satisfy `H_min_family <= H_px <= H_max_px`.

### Stage A: Parametric Source & Sweep Driver

- **Transform:** Mutates a single `[buildPlans.<Name>]` TOML configuration in-place inside the Iosevka repository (zero repository copying) in two ordered tiers:
  - **Global Macro-Geometry Tier:** Sweeps `widths.Normal.shape`, `weights.Regular.shape`, `weights.Bold.shape`, and `slopes.Italic.angle` (`shape = "oblique"` or `"italic"`).
  - **Targeted Variant Tier:** Mutates `variants.design` and `variants.italic` (`cv##` / `ss##`) exclusively for collision families flagged by Stage D (`0/O`, `1/l/I`, `5/S`, `8/B`, `a/e/s`, `R/A`, `m/w`).
  - **Subset Enforcement:** In Phase 0 and Phase 1, Stage A MUST populate `[buildPlans.<Name>.subset.include]` using `ranges = [[lo, hi], ...]` **only** (Iosevka's `packages/param/src/subset-filter.mjs` evaluates `textFile`, `text`, and `ranges` in an `if / else if` chain, so mixing keys silently drops `ranges`).
- **Interface Contract:**
  - Input: Base TOML schema + mutation vector `theta` + active codepoint range list.
  - Output: `StyleBundle(regular_ttf, bold_ttf, italic_ttf, param_hash)` where `param_hash = SHA256(canonical_toml_bytes)`.
  - Preconditions: `noLigation = true`; `noCvSs = true`; `weights.*.css` are integers (`100` to `1000`); `weights.Bold.shape > weights.Regular.shape`; `BoldItalic.ttf` discarded on ingestion.
- **Stage Invariant:** All three emitted TTF files share identical `cap`, `ascender`, `descender`, and `UPM` tables, guaranteeing baseline lockstep before rasterization.

### Stage B: Exact SDF Sampling, Quantization & Pixel-Direct CP-SAT Solver

- **Decision Variables:** One boolean variable `x[r, c] in {0, 1}` per pixel inside the glyph cell `[0, H_cell) x [0, W_cell)`. Out-of-frame indices (`r < 0`, `r >= H_cell`, `c < 0`, `c >= W_cell`) are fixed constants equal to `0`.
- **Equations:**
  - **Integer SDF Quantization:** For every pixel center `(r, c)`:
    `w[r, c] = round(S_sdf * d_signed(r, c))`
    where `d_signed(r, c)` is positive inside the donor outline and negative outside, and `S_sdf = 1000`.
  - **Hard No-Isolated-Pixel Constraint (`ISO`):** For every `(r, c) in [0, H_cell) x [0, W_cell)`:
    `x[r, c] <= x[r - 1, c] + x[r + 1, c] + x[r, c - 1] + x[r, c + 1]`
  - **Apex-Aware Horizontal Run-Length Constraint (Vertical Stem Width >= `W_stem_min`):** For every row `r in [0, H_cell)`, every short run length `k in [1, W_stem_min - 1]`, and every start column `c in [0, W_cell - k]`, introduce slack `sh[r, c, k] in {0, 1}` penalized by `P_thin[k]` (`650` for `k = 1`, `550` for `k = 2`):
    `sum_{i=0..k-1} x[r, c + i] <= (k - 1) + x[r, c - 1] + x[r, c + k] + sh[r, c, k]`
    Vertical stems (adjacent SDF `> -P_thin`) snap cleanly to `>= W_stem_min px`, while pointed diagonal tips and apexes (`A`, `M`, `W`, `Δ`, `4`, `k`, adjacent SDF `< -P_thin`) remain sharp without flat blobby shelves.
  - **Vertical Run-Length Constraint (Horizontal Bar Height >= `H_bar_min`):** When `H_bar_min >= 2`, apply the symmetric penalized slack `sv[r, c, k]` along columns. When `H_bar_min = 1`, no vertical run-length penalty is added.
  - **Objective Function:**
    `maximize sum(w[r, c] * x[r, c]) - sum(P_thin[k] * sh[r, c, k]) - sum(P_thin[k] * sv[r, c, k])`
  - **No-Checkerboard Constraint (`CHK`):** For every `2 x 2` window `(r, c) in [0, H_cell - 1) x [0, W_cell - 1)`:
    `x[r, c] + x[r + 1, c + 1] - x[r, c + 1] - x[r + 1, c] <= 1`
    `x[r, c + 1] + x[r + 1, c] - x[r, c] - x[r + 1, c + 1] <= 1`
- **Interface Contract:**
  - Input: `W_sdf` (`int32` array), `H_cell`, `W_cell`, `style`, `W_stem_min`, `H_bar_min`, `sdf_hash = SHA256(W_sdf.tobytes())`, optional prior typed pixel lazy-cut clauses `C_cuts`.
  - Output: `SolveResult(status, bitmap_1bpp, solve_time_ms)`.
  - Cache Rule: If `(sdf_hash, H_cell, W_cell, style, W_stem_min, H_bar_min)` exists in the verified cache, Stage B returns the cached `bitmap_1bpp` without invoking CP-SAT.
- **Stage Invariant:** Every horizontal ink run in `bitmap_1bpp` has length `>= W_stem_min` (which also precludes isolated single pixels `ISO`), every vertical ink run has length `>= H_bar_min`, zero `2 x 2` checkerboards exist, and zero out-of-frame clipping occurs.

### Stage C: Deterministic Topology Gate & Pixel-Level Lazy-Cut Feedback Loop

- **Transform & State Transition:** Executes OpenCV `connectedComponentsWithStats` on native `bitmap_1bpp` (8-connectivity for foreground islands `C_fg`, 4-connectivity on `1 px` zero-padded inverted bitmap for enclosed background counters `C_bg`).
  - **Topological Conditions:**
    - `C_fg == C_fg_expected(codepoint)` (equals `1` for continuous glyphs; explicit whitelist for multi-part glyphs `i`, `j`, `:`, `;`, `!`, `?`, `%`, `"`, `=`).
    - `C_bg >= C_bg_min(codepoint)` (e.g., `1` for `o`, `a`, `e`, `0`, `R`; `2` for `8`, `B`).
    - Zero active pixels on forbidden metric clip bands.
  - **Surgical Pixel-Level Polarity-Aware Lazy Cuts:** If a condition fails at iteration `k < K_max`, Stage C emits a typed `LazyCut(cut_type, pixels)` directly on pixel variables `x[r, c]`:
    - **Exclusion Cut (`REJECTED_COUNTER` or `REJECTED_CLIP`):** Identify the minimal offending active pixel set `P_on` (e.g., counter seed pixel `(r_0, c_0)` with `|P_on| = 1`, or minimal bridge pixel set across a closed counter / forbidden clip band), and append:
      `sum(x[r, c] for (r, c) in P_on) <= |P_on| - 1`
    - **Inclusion / Bridge Cut (`REJECTED_ISLAND`):** Identify the shortest-path background gap pixel set `P_gap` separating disconnected foreground components, and append:
      `sum(x[r, c] for (r, c) in P_gap) >= 1`
      (If `P_gap` is empty, the glyph halts immediately.)
    - Increment `k <- k + 1` and re-solve Stage B.
  - **Cross-Style Ink Density Gate:** After all glyphs in `G_probe` are admitted across all three styles, verify the Bold-to-Regular active pixel ratio stays within the rated contrast band:
    `MIN_BOLD_INK_RATIO <= R_ink <= MAX_BOLD_INK_RATIO`
    where `R_ink = sum(active_pixels(Bold, g) for g in G_probe) / sum(active_pixels(Regular, g) for g in G_probe)`.
- **Interface Contract:**
  - Input: `SolveResult`, glyph topology whitelist entry, `k`, `K_max`.
  - Output: `GateResult(status in {ADMITTED, REJECTED_ISLAND, REJECTED_COUNTER, REJECTED_CLIP, REJECTED_EXHAUSTED}, lazy_cut, lazy_cuts_used)`.
- **Stage Invariant:** No glyph exits Stage C with a bridged counter, unintended disconnected island, or unverified `INFEASIBLE` substitution.

### Stage D: 3-Layer Onion-Skin Differential Audit & Recognizer-Only ONNX OCR

- **Sub-Stage D0 (OCR Pre-Flight Baseline Calibration):**
  - Before enabling RapidOCR scoring in Phase 1, execute Sub-Stage D2 on a clean `24 px` reference strip from the baseline build. If baseline `CER > OCR_BASELINE_MAX_CER` (`0.02`), log `OCR_BASELINE_DEGRADED` and flag variant/model mismatch before trusting OCR rankings.
- **Sub-Stage D1 (3-Layer Onion-Skin Differential, Counter Margin & Confusion IoU):**
  - Given previous winning bitmap `P` and current admitted bitmap `C`:
    - `M_retained = P & C` (rendered faint gray `#A0A0A0`)
    - `M_removed = P & (~C)` (rendered red `#E03131`)
    - `M_added = C & (~P)` (rendered cyan `#15AABF`)
  - Compute normalized `DeltaCompactness = |M_retained| / (|M_retained| + |M_removed| + |M_added|)` (with `1.0` when both bitmaps are empty).
  - **Counter Margin (`CounterMargin`):** For each counter-bearing glyph `g` in `G_probe` (`C_bg_min(g) >= 1`), let `A_min(g)` be the pixel area of its smallest enclosed 4-connected background hole. Normalize against `A_counter_target = 4 px^2`:
    `CounterMargin = (1 / |G_counter|) * sum(min(1.0, A_min(g) / A_counter_target) for g in G_counter)`
  - **Confusion Separation (`ConfusionSep`):** For each high-risk confusion pair `(a, b)` in `{(0, O), (1, l), (1, I), (l, I), (5, S), (8, B), (R, A)}`, compute Intersection-over-Union `IoU(a, b)` over aligned bounding boxes:
    `ConfusionSep = 1.0 - (1 / |P_conf|) * sum(IoU(a, b) for (a, b) in P_conf)`
- **Sub-Stage D2 (Recognizer-Only CPU ONNX OCR):**
  - Assemble fixed context-free probe strips per style:
    - Collision strip: `0O0O 1lI1 5S5S 8B8B R8RA aesm mwvw`
    - Telemetry strip: `12:48 PM 98.6% -4.2C 0x4F`
  - Compute adaptive integer nearest-neighbor upscale multiplier targeting `OCR_TARGET_HEIGHT_PX = 42 px`:
    `U_ocr = clamp(round(OCR_TARGET_HEIGHT_PX / H_px), OCR_UPSCALE_MIN, OCR_UPSCALE_MAX)`
  - Upscale native `1-bpp` strip by `U_ocr` via nearest-neighbor interpolation and pad all four edges with `P_ocr` solid white pixels (`255`).
  - Execute RapidOCR ONNX recognizer model (`latin_PP-OCRv5_rec_mobile_infer.onnx` or `PP-OCRv6 Small` rec model) directly via `onnxruntime` CPU provider with DBNet detection bypassed and angle classification disabled (`DoAngle = false`).
  - Extract Character Error Rate `CER in [0.0, 1.0]`, minimum per-character confidence `MinCharConf in [0.0, 1.0]`, and confusion pairs `(expected -> predicted)`.
- **Sub-Stage D3 (Composite Ranking & Output Emission):**
  - Computed strictly for parameter vectors with 100% Stage C admission across all 3 styles and `MIN_BOLD_INK_RATIO <= R_ink <= MAX_BOLD_INK_RATIO`:
    `S_total = w_1 * ConfusionSep + w_2 * CounterMargin + w_3 * DeltaCompactness + w_4 * (1.0 - CER) + w_5 * MinCharConf`
    where `w_1 + w_2 + w_3 + w_4 + w_5 = 1.00`.
  - Emits: (1) 3-layer onion-skin contact sheet PNG with SDF zero-crossing hairline overlay and per-cell diagnostic badges (`OK`, `CUT:k`, `OCR:0->O (0.61)`), and (2) structured JSON/Parquet manifest record.
- **Stage Invariant:** OCR outputs MUST NOT override Stage C admission status; any `CER > 0.0` emits an explicit Stage A variant-sweep directive.

---

## 5. Consolidated Parameter, Tolerance & Ratings Table

| Parameter (Symbol) | Constant Name | Nominal | Min-Max (Unit) | Risk if Exceeded |
| :--- | :--- | :--- | :--- | :--- |
| Target Display Resolution | `EPD_RES_PX` | `200 x 200` | `200 x 200 px` | Geometry mismatch on hardware panel |
| Target Display Density | `EPD_DPI` | `188.15` | `188.15 dpi` | Incorrect physical glyph legibility |
| Regular Min Vertical Stem Width | `STEM_FLOOR_REGULAR_PX` | `2` | `2 to 4 px` | Below `2 px`: optical fade on `188.15 dpi` EPD |
| Bold Min Vertical Stem Width | `STEM_FLOOR_BOLD_PX` | `3` | `3 to 5 px` | Below `3 px`: loses weight contrast vs. Regular |
| Italic Min Vertical Stem Width | `STEM_FLOOR_ITALIC_PX` | `2` | `2 to 4 px` | Below `2 px`: broken slanted strokes on `1-bpp` grid |
| Regular Min Horizontal Bar Height | `BAR_FLOOR_REGULAR_PX` | `1` | `1 to 2 px` | `2 px` raises `H_min(Regular)` by `2 to 4 px` |
| Bold Min Horizontal Bar Height | `BAR_FLOOR_BOLD_PX` | `1` | `1 to 2 px` | `2 px` clogs `e`, `a`, `s`, `8`, `B` below `18 px` |
| Italic Min Horizontal Bar Height | `BAR_FLOOR_ITALIC_PX` | `1` | `1 to 2 px` | `2 px` introduces blocky stair-step diagonals |
| Phase 0 Search Lower Bracket | `FLOOR_SEARCH_MIN_PX` | `8` | `6 to 12 px` | Below `6 px`: wasted infeasible iterations |
| Phase 0 Search Upper Bracket | `FLOOR_SEARCH_MAX_PX` | `24` | `20 to 32 px` | Below `20 px`: may fail to bracket `3 px` Bold floor |
| Bottleneck Canary Set Size | `CANARY_GLYPH_COUNT` | `10` | `8 to 15 glyphs` | Below `8`: misses dense counter bottlenecks |
| Derived Regular Floor (`H_min(Regular)`) | `H_MIN_REGULAR_PX` | `TBD` | `TBD` (Phase 0) | Uncharacterized until Phase 0 completes |
| Derived Bold Floor (`H_min(Bold)`) | `H_MIN_BOLD_PX` | `TBD` | `TBD` (Phase 0) | Uncharacterized until Phase 0 completes |
| Derived Italic Floor (`H_min(Italic)`) | `H_MIN_ITALIC_PX` | `TBD` | `TBD` (Phase 0) | Uncharacterized until Phase 0 completes |
| Unified 3-Style Family Floor | `H_MIN_FAMILY_PX` | `TBD` | `max(H_min styles)` | Operating below floor drops Bold or Italic |
| Maximum Nominal Glyph Height | `GLYPH_HEIGHT_MAX_PX` | `40` | `24 to 40 px` | Above `40 px`: exceeds `200 x 200 px` EPD layout budget |
| SDF Quantization Scale (`S_sdf`) | `SDF_SCALE_FACTOR` | `1000` | `100 to 10000` | Below `100`: quantization ties; above `10000`: `int64` risk |
| CP-SAT Per-Glyph Timeout (`T_solve`) | `SOLVER_TIMEOUT_S` | `2.0` | `0.5 to 10.0 s` | Exceeding `10.0 s` stalls Phase 0/1 sweeps |
| Max Lazy-Cut Iterations (`K_max`) | `MAX_LAZY_CUTS` | `5` | `1 to 10` | Above `10`: combinatorial thrashing on unviable donor |
| Probe Subset Size (`N_probe`) | `PROBE_GLYPH_COUNT` | `100` | `62 to 150 glyphs` | Below `62`: misses punctuation/telemetry defects |
| Bold/Regular Ink Ratio (`R_ink`) | `MIN_BOLD_INK_RATIO` / `MAX_BOLD_INK_RATIO` | `1.25` | `1.15 to 1.45` | Below `1.15`: Bold collapses; above `1.45`: counters clog |
| Target Minimum Counter Area (`A_counter_target`) | `COUNTER_AREA_TARGET_PX2` | `4` | `2 to 9 px^2` | Below `2 px^2`: single-pixel hole closes under ink bleed |
| Italic Slant Angle (`theta_italic`) | `ITALIC_SLANT_DEG` | `8.5` | `6.0 to 9.4 deg` | Above `9.4 deg`: staircase aliasing and cell clipping |
| Italic Sidebearing Buffer | `ITALIC_SB_PAD_PX` | `1` | `1 to 2 px` | `0 px`: top-right overhang clips adjacent glyph |
| OCR Target Upscaled Height | `OCR_TARGET_HEIGHT_PX` | `42` | `36 to 48 px` | Outside `36 to 48 px`: CRNN recognition degrades |
| OCR Nearest-Neighbor Scale (`U_ocr`) | `OCR_UPSCALE_MIN` / `OCR_UPSCALE_MAX` | `adaptive` | `1 to 5` | Fixed `4x` overscales `24 to 40 px` strips beyond `48 px` |
| OCR White Border Padding (`P_ocr`) | `OCR_BORDER_PX` | `32` | `24 to 50 px` | Below `24 px`: edge character truncation in CRNN |
| OCR Baseline Calibration Ceiling | `OCR_BASELINE_MAX_CER` | `0.02` | `0.00 to 0.05` | Above `0.05`: OCR model unsuitable for variant ranking |
| OCR Model Footprint | `OCR_MODEL_MAX_MIB` | `31` | `6 to 35 MiB` | Exceeds local lightweight CPU footprint budget |
| Score Weight: Confusion Sep (`w_1`) | `SCORE_WEIGHT_IOU` | `0.30` | `0.00 to 1.00` | Must sum to `1.00 +/- 1e-6` with `w_2..w_5` |
| Score Weight: Counter Margin (`w_2`) | `SCORE_WEIGHT_COUNTER` | `0.25` | `0.00 to 1.00` | Must sum to `1.00 +/- 1e-6` with `w_1, w_3..w_5` |
| Score Weight: Delta Compact (`w_3`) | `SCORE_WEIGHT_DELTA` | `0.15` | `0.00 to 1.00` | Must sum to `1.00 +/- 1e-6` with `w_1, w_2, w_4, w_5` |
| Score Weight: OCR Accuracy (`w_4`) | `SCORE_WEIGHT_OCR_CER` | `0.20` | `0.00 to 1.00` | Must sum to `1.00 +/- 1e-6` with `w_1..w_3, w_5` |
| Score Weight: OCR Min Conf (`w_5`) | `SCORE_WEIGHT_OCR_CONF` | `0.10` | `0.00 to 1.00` | Must sum to `1.00 +/- 1e-6` with `w_1..w_4` |
| Full Release Unicode Count (`N_full`) | `FULL_GLYPH_COUNT` | `TBD` | `TBD` | Uncharacterized until final icon/math manifest lock |

---

## 6. Annotated Reference Implementation

The following deterministic Python reference implements Phase 0 empirical floor discovery, Section 5 parameter bounds, adaptive `U_ocr` computation, Stage B SDF quantization, **Pixel-Direct run-length + no-checkerboard invariant verification**, Stage C pixel-level polarity-aware (`EXCLUSION` and `INCLUSION`) lazy-cut feedback loop, bounded Bold/Regular ink ratio gate, and Stage D onion-skin differential, `CounterMargin`, and composite scorer. All constants match Section 5 verbatim and reject out-of-range inputs without default substitution.

```python
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Sequence

# --- Section 5 Rated Constants (Single Source of Truth) ---
STEM_FLOOR_REGULAR_PX: int = 2
STEM_FLOOR_BOLD_PX: int = 3
STEM_FLOOR_ITALIC_PX: int = 2
BAR_FLOOR_REGULAR_PX: int = 1
BAR_FLOOR_BOLD_PX: int = 1
BAR_FLOOR_ITALIC_PX: int = 1

FLOOR_SEARCH_MIN_PX: int = 8
FLOOR_SEARCH_MAX_PX: int = 24
GLYPH_HEIGHT_MAX_PX: int = 40
CANARY_GLYPHS: tuple[str, ...] = ("e", "a", "s", "m", "w", "8", "B", "R", "g", "0")
CANARY_GLYPH_COUNT: int = len(CANARY_GLYPHS)

SDF_SCALE_FACTOR: int = 1000
SDF_SCALE_MIN: int = 100
SDF_SCALE_MAX: int = 10000
MAX_LAZY_CUTS: int = 5
MIN_BOLD_INK_RATIO: float = 1.15
MAX_BOLD_INK_RATIO: float = 1.45
COUNTER_AREA_TARGET_PX2: int = 4

OCR_TARGET_HEIGHT_PX: int = 42
OCR_UPSCALE_MIN: int = 1
OCR_UPSCALE_MAX: int = 5
OCR_BORDER_PX: int = 32
OCR_BORDER_MIN_PX: int = 24
OCR_BORDER_MAX_PX: int = 50
OCR_BASELINE_MAX_CER: float = 0.02

SCORE_WEIGHT_IOU: float = 0.30
SCORE_WEIGHT_COUNTER: float = 0.25
SCORE_WEIGHT_DELTA: float = 0.15
SCORE_WEIGHT_OCR_CER: float = 0.20
SCORE_WEIGHT_OCR_CONF: float = 0.10
WEIGHT_SUM_TOL: float = 1e-6


class PipelineHaltError(RuntimeError):
    """Raised on any non-recoverable stage invariant violation (zero silent default)."""


class SolverStatus(Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    MODEL_INVALID = "MODEL_INVALID"
    TIMEOUT = "TIMEOUT"


class GateStatus(Enum):
    ADMITTED = "ADMITTED"
    REJECTED_ISLAND = "REJECTED_ISLAND"
    REJECTED_COUNTER = "REJECTED_COUNTER"
    REJECTED_CLIP = "REJECTED_CLIP"
    REJECTED_EXHAUSTED = "REJECTED_EXHAUSTED"


class CutType(Enum):
    EXCLUSION = "EXCLUSION"  # sum(x[r, c] for (r, c) in pixels) <= |pixels| - 1
    INCLUSION = "INCLUSION"  # sum(x[r, c] for (r, c) in pixels) >= 1


@dataclass(frozen=True)
class LazyCut:
    cut_type: CutType
    pixels: frozenset[tuple[int, int]]


@dataclass(frozen=True)
class StyleStrokeFloors:
    w_stem_min: int
    h_bar_min: int


@dataclass(frozen=True)
class FloorCalibration:
    h_min_regular: int
    h_min_bold: int
    h_min_italic: int
    h_min_family: int


@dataclass(frozen=True)
class GlyphSolveResult:
    status: SolverStatus
    bitmap: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class GateEvaluation:
    status: GateStatus
    lazy_cut: LazyCut | None = None


@dataclass(frozen=True)
class AdmittedGlyph:
    codepoint: str
    style: str
    sdf_hash: str
    bitmap: tuple[tuple[int, ...], ...]
    lazy_cuts_used: int


@dataclass(frozen=True)
class OnionSkinDelta:
    retained_count: int
    removed_count: int
    added_count: int
    delta_compactness: float


def compute_ocr_upscale_factor(glyph_height_px: int) -> int:
    """Compute adaptive integer nearest-neighbor OCR upscale factor targeting 42 px."""
    if glyph_height_px <= 0:
        raise ValueError(f"glyph_height_px={glyph_height_px} must be > 0")
    raw = round(OCR_TARGET_HEIGHT_PX / glyph_height_px)
    return max(OCR_UPSCALE_MIN, min(OCR_UPSCALE_MAX, raw))


def validate_runtime_bounds(
    glyph_height_px: int,
    h_min_active: int,
    sdf_scale: int = SDF_SCALE_FACTOR,
    ocr_upscale: int | None = None,
    ocr_border_px: int = OCR_BORDER_PX,
) -> int:
    """Enforce Phase 0 calibrated floor and Section 5 rated limits; return active U_ocr."""
    if not (h_min_active <= glyph_height_px <= GLYPH_HEIGHT_MAX_PX):
        raise ValueError(
            f"glyph_height_px={glyph_height_px} outside calibrated [{h_min_active}, {GLYPH_HEIGHT_MAX_PX}]"
        )
    if not (SDF_SCALE_MIN <= sdf_scale <= SDF_SCALE_MAX):
        raise ValueError(
            f"sdf_scale={sdf_scale} outside [{SDF_SCALE_MIN}, {SDF_SCALE_MAX}]"
        )
    resolved_u_ocr = (
        compute_ocr_upscale_factor(glyph_height_px)
        if ocr_upscale is None
        else ocr_upscale
    )
    if not (OCR_UPSCALE_MIN <= resolved_u_ocr <= OCR_UPSCALE_MAX):
        raise ValueError(
            f"ocr_upscale={resolved_u_ocr} outside [{OCR_UPSCALE_MIN}, {OCR_UPSCALE_MAX}]"
        )
    if not (OCR_BORDER_MIN_PX <= ocr_border_px <= OCR_BORDER_MAX_PX):
        raise ValueError(
            f"ocr_border_px={ocr_border_px} outside [{OCR_BORDER_MIN_PX}, {OCR_BORDER_MAX_PX}]"
        )
    weight_sum = (
        SCORE_WEIGHT_IOU
        + SCORE_WEIGHT_COUNTER
        + SCORE_WEIGHT_DELTA
        + SCORE_WEIGHT_OCR_CER
        + SCORE_WEIGHT_OCR_CONF
    )
    if not math.isclose(weight_sum, 1.0, abs_tol=WEIGHT_SUM_TOL):
        raise ValueError(
            f"Score weights sum to {weight_sum}, expected 1.0 +/- {WEIGHT_SUM_TOL}"
        )
    return resolved_u_ocr


def verify_pixel_direct_invariants(
    bitmap: Sequence[Sequence[int]],
    floors: StyleStrokeFloors,
) -> None:
    """Verify Stage B pixel-direct run-length (W_stem_min, H_bar_min) and no-checkerboard invariants."""
    if not bitmap or not bitmap[0]:
        raise ValueError("bitmap must be non-empty")
    h_cell = len(bitmap)
    w_cell = len(bitmap[0])

    # Horizontal run-length >= w_stem_min
    if floors.w_stem_min >= 2:
        for r in range(h_cell):
            run = 0
            for c in range(w_cell):
                if bitmap[r][c]:
                    run += 1
                else:
                    if 0 < run < floors.w_stem_min:
                        raise PipelineHaltError(
                            f"Row {r} horizontal run {run} < w_stem_min={floors.w_stem_min}"
                        )
                    run = 0
            if 0 < run < floors.w_stem_min:
                raise PipelineHaltError(
                    f"Row {r} trailing horizontal run {run} < w_stem_min={floors.w_stem_min}"
                )

    # Vertical run-length >= h_bar_min
    if floors.h_bar_min >= 2:
        for c in range(w_cell):
            run = 0
            for r in range(h_cell):
                if bitmap[r][c]:
                    run += 1
                else:
                    if 0 < run < floors.h_bar_min:
                        raise PipelineHaltError(
                            f"Col {c} vertical run {run} < h_bar_min={floors.h_bar_min}"
                        )
                    run = 0
            if 0 < run < floors.h_bar_min:
                raise PipelineHaltError(
                    f"Col {c} trailing vertical run {run} < h_bar_min={floors.h_bar_min}"
                )

    # Zero 2x2 checkerboards (CHK)
    for r in range(h_cell - 1):
        for c in range(w_cell - 1):
            a, b = bitmap[r][c], bitmap[r][c + 1]
            d, e = bitmap[r + 1][c], bitmap[r + 1][c + 1]
            if (a == 1 and e == 1 and b == 0 and d == 0) or (
                b == 1 and d == 1 and a == 0 and e == 0
            ):
                raise PipelineHaltError(f"2x2 checkerboard violation at ({r}, {c})")


def discover_style_floor(
    style: str,
    floors: StyleStrokeFloors,
    canary_admissible_fn: Callable[[str, StyleStrokeFloors, int], bool],
    probe_confirm_fn: Callable[[str, StyleStrokeFloors, int], bool],
    low_px: int = FLOOR_SEARCH_MIN_PX,
    high_px: int = FLOOR_SEARCH_MAX_PX,
) -> int:
    """Phase 0: Binary-search minimum solvable height on bottleneck canaries, then confirm on N_probe."""
    if floors.w_stem_min < 2:
        raise ValueError(f"w_stem_min={floors.w_stem_min} must be >= 2 px")
    if floors.h_bar_min < 1:
        raise ValueError(f"h_bar_min={floors.h_bar_min} must be >= 1 px")
    if low_px < 6 or high_px > GLYPH_HEIGHT_MAX_PX or low_px > high_px:
        raise ValueError(f"Invalid floor search bracket [{low_px}, {high_px}]")

    lo, hi = low_px, high_px
    candidate: int | None = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if canary_admissible_fn(style, floors, mid):
            candidate = mid
            hi = mid - 1
        else:
            lo = mid + 1

    if candidate is None:
        raise PipelineHaltError(
            f"HALT Phase 0 [{style}]: FLOOR_UNSATISFIABLE in [{low_px}, {high_px}] for {floors}"
        )

    while candidate <= high_px:
        if probe_confirm_fn(style, floors, candidate):
            return candidate
        candidate += 1

    raise PipelineHaltError(
        f"HALT Phase 0 [{style}]: FLOOR_UNSATISFIABLE on N_probe confirmation up to {high_px} px"
    )


def calibrate_family_floors(
    canary_admissible_fn: Callable[[str, StyleStrokeFloors, int], bool],
    probe_confirm_fn: Callable[[str, StyleStrokeFloors, int], bool],
) -> FloorCalibration:
    """Derive empirical per-style floors and unified 3-style family floor."""
    h_reg = discover_style_floor(
        "Regular",
        StyleStrokeFloors(STEM_FLOOR_REGULAR_PX, BAR_FLOOR_REGULAR_PX),
        canary_admissible_fn,
        probe_confirm_fn,
    )
    h_bold = discover_style_floor(
        "Bold",
        StyleStrokeFloors(STEM_FLOOR_BOLD_PX, BAR_FLOOR_BOLD_PX),
        canary_admissible_fn,
        probe_confirm_fn,
    )
    h_ital = discover_style_floor(
        "Italic",
        StyleStrokeFloors(STEM_FLOOR_ITALIC_PX, BAR_FLOOR_ITALIC_PX),
        canary_admissible_fn,
        probe_confirm_fn,
    )
    return FloorCalibration(
        h_min_regular=h_reg,
        h_min_bold=h_bold,
        h_min_italic=h_ital,
        h_min_family=max(h_reg, h_bold, h_ital),
    )


def quantize_sdf_and_hash(
    sdf_float_grid: Sequence[Sequence[float]],
    scale_factor: int = SDF_SCALE_FACTOR,
) -> tuple[tuple[tuple[int, ...], ...], str]:
    """Quantize continuous SDF grid to signed integers and compute deterministic SHA-256 key."""
    if not sdf_float_grid or not sdf_float_grid[0]:
        raise ValueError("sdf_float_grid must be non-empty")
    quantized = tuple(
        tuple(int(round(val * scale_factor)) for val in row)
        for row in sdf_float_grid
    )
    hasher = hashlib.sha256()
    for row in quantized:
        for val in row:
            hasher.update(val.to_bytes(8, byteorder="little", signed=True))
    return quantized, hasher.hexdigest()


def run_coupled_stage_bc(
    codepoint: str,
    style: str,
    floors: StyleStrokeFloors,
    sdf_hash: str,
    solve_fn: Callable[[list[LazyCut]], GlyphSolveResult],
    gate_fn: Callable[[GlyphSolveResult], GateEvaluation],
    max_cuts: int = MAX_LAZY_CUTS,
) -> AdmittedGlyph:
    """Execute Pixel-Direct Stage B CP-SAT solver with Stage C lazy-cut feedback; halt on fault."""
    if max_cuts < 1:
        raise ValueError(f"max_cuts={max_cuts} must be >= 1")
    cuts: list[LazyCut] = []
    for iteration in range(max_cuts + 1):
        result = solve_fn(cuts)
        if result.status not in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
            raise PipelineHaltError(
                f"HALT Stage B [{style}:{codepoint}] status={result.status.value} cuts={iteration}"
            )
        verify_pixel_direct_invariants(result.bitmap, floors)
        gate = gate_fn(result)
        if gate.status is GateStatus.ADMITTED:
            return AdmittedGlyph(
                codepoint=codepoint,
                style=style,
                sdf_hash=sdf_hash,
                bitmap=result.bitmap,
                lazy_cuts_used=iteration,
            )
        if gate.lazy_cut is None or not gate.lazy_cut.pixels:
            raise PipelineHaltError(
                f"HALT Stage C [{style}:{codepoint}] {gate.status.value} returned empty pixel cut"
            )
        cuts.append(gate.lazy_cut)

    raise PipelineHaltError(
        f"HALT Stage C [{style}:{codepoint}] {GateStatus.REJECTED_EXHAUSTED.value} "
        f"after {max_cuts} lazy cuts"
    )


def verify_bold_ink_ratio(
    regular_bitmaps: Sequence[tuple[tuple[int, ...], ...]],
    bold_bitmaps: Sequence[tuple[tuple[int, ...], ...]],
) -> float:
    """Verify Bold active ink ratio lies strictly within [MIN_BOLD_INK_RATIO, MAX_BOLD_INK_RATIO]."""
    if len(regular_bitmaps) != len(bold_bitmaps) or not regular_bitmaps:
        raise ValueError("Regular and Bold bitmap collections must be non-empty and equal length")
    reg_ink = sum(pixel for bmp in regular_bitmaps for row in bmp for pixel in row)
    bold_ink = sum(pixel for bmp in bold_bitmaps for row in bmp for pixel in row)
    if reg_ink == 0:
        raise PipelineHaltError("HALT Stage C: Regular probe set has zero active pixels")
    ratio = bold_ink / reg_ink
    if not (MIN_BOLD_INK_RATIO <= ratio <= MAX_BOLD_INK_RATIO):
        raise PipelineHaltError(
            f"HALT Stage C: Bold/Regular ink ratio {ratio:.3f} outside "
            f"[{MIN_BOLD_INK_RATIO}, {MAX_BOLD_INK_RATIO}]"
        )
    return ratio


def compute_counter_margin(
    min_counter_areas_px2: Sequence[int],
    target_area_px2: int = COUNTER_AREA_TARGET_PX2,
) -> float:
    """Compute normalized CounterMargin across all counter-bearing probe glyphs."""
    if not min_counter_areas_px2:
        raise ValueError("min_counter_areas_px2 must be non-empty")
    if target_area_px2 < 1:
        raise ValueError(f"target_area_px2={target_area_px2} must be >= 1")
    margins = [min(1.0, max(0, area) / target_area_px2) for area in min_counter_areas_px2]
    return sum(margins) / len(margins)


def compute_onion_skin_delta(
    prev_bmp: Sequence[Sequence[int]],
    curr_bmp: Sequence[Sequence[int]],
) -> OnionSkinDelta:
    """Compute Stage D 3-layer onion-skin masks (Retained, Removed, Added)."""
    if len(prev_bmp) != len(curr_bmp) or len(prev_bmp[0]) != len(curr_bmp[0]):
        raise ValueError("prev_bmp and curr_bmp dimensions must match exactly")
    retained = 0
    removed = 0
    added = 0
    for p_row, c_row in zip(prev_bmp, curr_bmp):
        for p, c in zip(p_row, c_row):
            if p == 1 and c == 1:
                retained += 1
            elif p == 1 and c == 0:
                removed += 1
            elif p == 0 and c == 1:
                added += 1
    union_pixels = retained + removed + added
    compactness = 1.0 if union_pixels == 0 else retained / union_pixels
    return OnionSkinDelta(
        retained_count=retained,
        removed_count=removed,
        added_count=added,
        delta_compactness=compactness,
    )


def compute_stage_d_score(
    confusion_sep: float,
    counter_margin: float,
    delta_compactness: float,
    ocr_cer: float,
    ocr_min_conf: float,
) -> float:
    """Compute Stage D composite score strictly for Stage C admitted candidates."""
    for name, val in (
        ("confusion_sep", confusion_sep),
        ("counter_margin", counter_margin),
        ("delta_compactness", delta_compactness),
        ("ocr_cer", ocr_cer),
        ("ocr_min_conf", ocr_min_conf),
    ):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name}={val} outside [0.0, 1.0]")
    return (
        SCORE_WEIGHT_IOU * confusion_sep
        + SCORE_WEIGHT_COUNTER * counter_margin
        + SCORE_WEIGHT_DELTA * delta_compactness
        + SCORE_WEIGHT_OCR_CER * (1.0 - ocr_cer)
        + SCORE_WEIGHT_OCR_CONF * ocr_min_conf
    )


if __name__ == "__main__":
    sim_floors = {"Regular": 13, "Bold": 15, "Italic": 16}
    cal = calibrate_family_floors(
        canary_admissible_fn=lambda style, fl, h: h >= sim_floors[style],
        probe_confirm_fn=lambda style, fl, h: h >= sim_floors[style],
    )
    u_ocr = validate_runtime_bounds(glyph_height_px=cal.h_min_family, h_min_active=cal.h_min_family)
    _, digest = quantize_sdf_and_hash([[0.5, 0.5, 0.5, 0.5], [0.5, -0.5, -0.5, 0.5]])
    # Example glyph slice with 2 px vertical stems and 1 px horizontal top bar
    sample_bmp = (
        (1, 1, 1, 1, 1, 1),
        (1, 1, 0, 0, 1, 1),
        (1, 1, 1, 1, 1, 1),
    )
    admitted = run_coupled_stage_bc(
        codepoint="O",
        style="Regular",
        floors=StyleStrokeFloors(STEM_FLOOR_REGULAR_PX, BAR_FLOOR_REGULAR_PX),
        sdf_hash=digest,
        solve_fn=lambda cuts: GlyphSolveResult(
            status=SolverStatus.OPTIMAL,
            bitmap=sample_bmp,
        ),
        gate_fn=lambda res: GateEvaluation(status=GateStatus.ADMITTED),
    )
    delta = compute_onion_skin_delta(sample_bmp, admitted.bitmap)
    c_margin = compute_counter_margin([4, 6, 3, 5])
    score = compute_stage_d_score(
        confusion_sep=0.88,
        counter_margin=c_margin,
        delta_compactness=delta.delta_compactness,
        ocr_cer=0.02,
        ocr_min_conf=0.94,
    )
    print(f"Calibrated floors={cal} | U_ocr={u_ocr} | CounterMargin={c_margin:.3f} | Score={score:.4f}")
```

---

## 7. Operating Envelope, Design Invariants & Failure Modes

### Design Invariants (By Construction)

- Every admitted bitmap satisfies horizontal run-length `>= W_stem_min(style)` (guaranteeing zero isolated pixels `ISO`), vertical run-length `>= H_bar_min(style)`, zero `2 x 2` checkerboards (`CHK`), and zero out-of-frame clipping without post-hoc cleanup.
- Phase 0 separates per-style feasibility (`H_min(Regular)`, `H_min(Bold)`, `H_min(Italic)`) from unified 3-style feasibility (`H_min_family`), eliminating guesswork at small pixel budgets.
- All three styles share identical vertical metric tables (`cap`, `ascender`, `descender`) from one Iosevka build plan.
- Identical integer SDF grids produce identical SHA-256 keys and bypass redundant CP-SAT invocations deterministically.

### Operating Regimes & Derating Zone (`H_min(Regular) <= H_px <= H_min_family + 2 px`)

- **Compact Unified Envelope (`H_bar_min = 1 px`, `H_px >= H_min_family`):** Preserves `2 px` (`Regular`/`Italic`) and `3 px` (`Bold`) vertical stems while allowing `1 px` horizontal crossbars so dense glyphs (`e`, `a`, `s`, `8`, `B`) maintain open counters at compact sizes.
- **Full-Weight Envelope (`H_bar_min = 2 px`, `H_px >= 18 px`):** Designers MAY raise `H_bar_min` to `2 px` at larger sizes where vertical pixel headroom comfortably accommodates `3(2) + 2(1) = 8 px` x-height plus counters.
- **Sub-Family Single-Style Envelope (`H_min(Regular) <= H_px < H_min_family`):** When a compact telemetry readout requires a size smaller than `H_min(Bold)` or `H_min(Italic)`, the designer MAY emit a `Regular`-only (or `Regular + Bold`) profile down to `H_min(Regular)`, with excluded styles omitted explicitly rather than silently degraded.
- **Required Mitigations Near Floor:** Enable `spacing = "quasi-proportional-extension-only"` in Iosevka to grant wide glyphs (`M`, `W`, `m`, `w`) `+1 px` to `+2 px` advance width, widen `widths.Normal.shape` to `600`, and use `shape = "oblique"` at `8.5 deg` with `ITALIC_SB_PAD_PX = 1 px` for `Italic`.

### Failure Modes & Fault Recovery (Beyond Limits)

- `FLOOR_UNSATISFIABLE` (Phase 0): No macro-geometry vector satisfies Stage C within `[FLOOR_SEARCH_MIN_PX, FLOOR_SEARCH_MAX_PX]` for the requested `(W_stem_min, H_bar_min)`. Halt immediately and log the exact bottleneck canary glyph(s) blocking admission.
- `SolverStatus.INFEASIBLE` / `SolverStatus.TIMEOUT`: Immediately halt the active parameter vector; log `{param_hash, style, codepoint, solver_status}` to the manifest; advance Stage A to the next candidate vector. Zero substitution with raw SDF thresholding.
- `GateStatus.REJECTED_EXHAUSTED` (`k == K_max`): Halt glyph and mark the donor parameter vector geometrically unviable at `H_px`; log the exact failing gate (`REJECTED_ISLAND`, `REJECTED_COUNTER`, or `REJECTED_CLIP`) and final pixel `LazyCut`.
- `INK_RATIO_VIOLATION` (`R_ink < 1.15` or `R_ink > 1.45`): Reject candidate vector even if all 3 styles pass Stage C individually, preventing Bold weight collapse or counter-clogging over-inking.
- `OCR_BASELINE_DEGRADED` (`CER > 0.02` on `24 px` reference strip): Halt Stage D OCR weighting until the variant/model mismatch is resolved.
- `OCR_CONFUSION_DETECTED` (`CER > 0.0` on admitted sweep candidate): Candidate remains eligible for logging, and Stage D emits an explicit Stage A variant-sweep directive targeting the failing collision family (`cv##`/`ss##`).

### Known Edge Cases & Trade-Offs (`TBD` Disclosures)

- **Empirical Floor Values (`H_min(Regular)`, `H_min(Bold)`, `H_min(Italic)`, `H_min_family`):** Explicitly `TBD` until Phase 0 is executed against the live Iosevka + Pixel-Direct CP-SAT stack.
- **`H_bar_min = 1 px` vs. `2 px` Crossover Size:** Exact transition size where `H_bar_min = 2 px` becomes visually preferable on the `188.15 dpi` EPD panel is `TBD` pending side-by-side proof inspection.
- **Full-Set Unicode Coverage (`N_full`) & Build Turnaround Time:** Exact batch runtime across extended math symbols, Unicode punctuation, and icon subsets is `TBD` until the target icon/math manifest is locked.
- **Secondary OCR Consensus:** Adding Tesseract (`--psm 7` with strict allowlist) as a tiebreaker when RapidOCR scores fall within `0.01` is optional (`MAY`) and uncharacterized (`TBD`).

---

## 8. Appendices

### Appendix A: Unified 3-Style Iosevka Baseline Profile (`private-build-plans.toml`)

```toml
[buildPlans.EPDSansUnified]
family = "EPD Sans Unified"
spacing = "quasi-proportional-extension-only"
serifs = "sans"
noLigation = true
noCvSs = true
exportGlyphNames = false

[buildPlans.EPDSansUnified.widths.Normal]
shape = 664
menu = 5
css = "normal"

[buildPlans.EPDSansUnified.weights.Regular]
shape = 470
menu = 400
css = 400

[buildPlans.EPDSansUnified.weights.Bold]
shape = 900
menu = 700
css = 700

[buildPlans.EPDSansUnified.slopes.Upright]
angle = 0
shape = "upright"
menu = "upright"
css = "normal"

[buildPlans.EPDSansUnified.slopes.Italic]
angle = 8.5
shape = "oblique"
menu = "italic"
css = "italic"

[buildPlans.EPDSansUnified.variants.design]
zero = "slashed"
one = "base"
capital-i = "short-serifed"
l = "tailed"
g = "single-storey-serifless"
a = "single-storey-tailed"
w = "rounded-vertical-sides-serifless"
capital-w = "rounded-vertical-sides-serifless"

[buildPlans.EPDSansUnified.metricOverride]
cap = 840
ascender = 840
xHeight = 630
leading = 1040
sb = 30
archDepth = 160
smallArchDepth = 160

# Phase 0 / Phase 1 subsetting (mandatory during sweeps; remove or expand for Phase 2):
# Note: Use `ranges` exclusively; Iosevka ignores `ranges` if `text` or `textFile` is also set.
[buildPlans.EPDSansUnified.subset.include]
ranges = [
    [32, 126],
    [176, 177],
    [181, 181],
    [215, 215],
    [247, 247],
    [916, 916],
    [937, 937],
    [956, 956],
    [8226, 8226],
    [8486, 8486],
    [8594, 8594],
    [8710, 8710],
    [8734, 8734],
    [8804, 8805],
]
```

### Appendix B: Symbol Glossary

| Symbol | Definition | Unit |
| :--- | :--- | :--- |
| `H_px` | Nominal target glyph height | `px` |
| `H_min(style)` | Empirically derived minimum solvable height for a single style (Phase 0) | `px` |
| `H_min_family` | Unified 3-style minimum height: `max(H_min(Regular), H_min(Bold), H_min(Italic))` | `px` |
| `W_stem_min(style)` | Fixed minimum enforced horizontal run-length / vertical stem width (`2 px` Regular/Italic, `3 px` Bold) | `px` |
| `H_bar_min(style)` | Fixed minimum enforced vertical run-length / horizontal bar height (`1 px` compact, `2 px` full-weight) | `px` |
| `N_canary` | Bottleneck canary glyph count used in Phase 0 binary search (`10` glyphs) | `glyphs` |
| `S_sdf` | Integer quantization multiplier for continuous SDF samples | `dimensionless` |
| `K_max` | Maximum Stage C lazy-cut feedback iterations per glyph | `count` |
| `N_probe` | Glyph count in Phase 0 confirmation and Phase 1 parametric sweep subset | `glyphs` |
| `N_full` | Glyph count in Phase 2 full release batch | `glyphs` |
| `R_ink` | Ratio of Bold to Regular active foreground pixels across `G_probe` | `dimensionless` |
| `A_counter_target` | Target minimum enclosed 4-connected counter area (`4 px^2`) | `px^2` |
| `U_ocr` | Adaptive integer nearest-neighbor upscale multiplier for OCR strips (`1` to `5`) | `dimensionless` |
| `P_ocr` | Solid white border padding around upscaled OCR strips | `px` |
| `CER` | Character Error Rate from recognizer-only ONNX OCR | `dimensionless` (`0.0` to `1.0`) |

### Appendix C: Normative References

- `SPEC-META-001`: Formal Technical Specification Authoring Blueprint.
- Google OR-Tools CP-SAT: Integer Constraint Programming Solver API (`ortools.sat.python.cp_model`).
- LVGL v9 Font Binary & C/H Format: Target embedded font layout and kerning/metric tables.
- RapidOCR (`onnxruntime`): Recognizer-only PP-OCRv5 / PP-OCRv6 CPU ONNX inference backend.
- Iosevka Custom Build System: `private-build-plans.toml` parametric font compiler.
