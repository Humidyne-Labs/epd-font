# `epd-font`: Hybrid SDF + Dual-Bin CP-SAT Font Extraction for 1-Bit E-Paper Displays

## 1. What We Are Building

`epd-font` is a deterministic, automated font-rasterization and verification pipeline that converts vector font masters (`.ufoz`) into pixel-accurate **1-bit monochrome bitmap strikes** (`12, 16, 20, 24, 32, 40 px`) for embedded **LVGL v9** firmware running on high-contrast, 1-bit **Electrophoretic Displays (EPDs / e-paper)**—specifically targeting `200×200` (`188 DPI`) panels.

Rather than hand-editing hundreds of glyphs across multiple sizes and styles, the pipeline compiles vector outlines directly into verified 1-bit bitmaps with **zero manual pixel overrides**, enforced by a 9-gate topological and recognition auditor.

---

## 2. Why We Are Doing This

Standard font rasterizers (FreeType, Skia, LVGL's built-in converters) are designed for **anti-aliased RGB/grayscale displays**. When their output is thresholded to 1-bit black-and-white for an EPD—especially at micro UI sizes (`12–16 px`)—several well-known failure modes appear:

* **1 px Hairlines & Dropout:** Thin stems or diagonals collapse to single-pixel lines that look faint, broken, or jagged on 188 DPI e-paper.
* **Checkerboard Artifacts:** Diagonal strokes touch only at corners (`[1,0; 0,1]`), creating visual sparkle and ambiguous connectivity.
* **Collapsed Counters:** Enclosed interior holes (`a`, `e`, `8`, `R`, `B`, `0`) fill in solid or shrink to 1 px pinholes.
* **Bridged Apertures:** Open concave bays (`a`, `s`, `c`, `e`) accidentally fuse shut, turning `s` into `9` or `a` into `8`.
* **Baseline & Weight Drift:** Without explicit stroke calibration, dense glyphs (`8`, `B`, `R`) bloat darker than open glyphs (`1`, `L`, `T`), and accented capitals (`À`, `É`, `Ö`) either clip at the top or get crushed below cap height.

Hand-drawing pixel fonts solves this for one size and one weight, but it does not scale to **592 Unicode codepoints** (ASCII, Latin-1, Greek, Arrows, Math) × **4 styles** (Normal, Bold, Italic, Bold-Italic) × **6 sizes**.

---

## 3. Why We Are Doing It Like This (Architecture & Rationale)

No single algorithm is optimal across the entire `12–40 px` size ladder. At `12 px`, every pixel is a discrete topological decision; at `32 px`, global combinatorial optimization is unnecessary and slow. `epd-font` therefore uses a **decoupled two-tier hybrid architecture** backed by a shared high-resolution Signed Distance Field (SDF) front end and a strict 9-gate auditor.

```text
Vector Master (.ufoz)
        │
        ▼
HighResDonorAligner (Skia 8x / 4x supersampling + Euclidean SDF)
  ├── Stroke calibration (micro 75th% vs. display medial-axis ridge)
  ├── Horizontal affine fit (sx, tx) + vertical baseline floor lock
  └── Topology extraction (HoleSpecs, expected_fg, un-dilated aperture_mask)
        │
        ├── cap_px < 20 px ──► Tier 1: Dual-Bin CP-SAT Solver (OR-Tools)
        │                        • Hard 2x2 InkBox & 2x2 CounterBox constraints
        │                        • No checkerboards, no isolated pixels, no hairlines
        │                        • Lazy cuts for CNT, HOLE_DRIFT, SPURIOUS_HOLE, FG_LOSS
        │
        └── cap_px >= 20 px ─► Tier 2: SDF Thresholding + Deterministic Polish
                                 • Medial-axis ridge calibration (e.g., 4 px stems @ 32 px)
                                 • Fast local checkerboard, hairline, & pinhole cleanup
        │
        ▼
9-Gate Auditor (epd_audit.py) ──► Verified StrikeGlyph ──► LVGL v9 C/H Emission
```

### Key Design Decisions

#### 1. High-Resolution Euclidean SDF Front End (`HighResDonorAligner`)
* **Why:** Directly thresholding a low-res raster loses sub-pixel stem thickness and alignment. Rasterizing at `8×` (`< 20 px`) or `4×` (`>= 20 px`) and computing an exact Euclidean Signed Distance Field (`dist_in - dist_out`) lets us measure native stroke width, calibrate monotonic stem targets across the size ladder (`2 → 2 → 3 → 3 → 4 → 5 px`), and optimize horizontal sub-pixel alignment `(sx, tx)` for maximum pixel crispness—all while keeping the baseline locked.
* **Headroom Preservation:** Accented capitals (`À–Ü`) use an explicit `headroom_px` band above `cap_px` so diacritics sit above the cap line without shrinking the base letter.

#### 2. Tier 1 (`< 20 px`): Dual-Bin CP-SAT Constraint Solver
* **Why:** At `12–16 px`, greedy pixel heuristics cannot simultaneously guarantee 2 px stems, 2×2 enclosed counters, open apertures, and exact component counts. Formulating the bitmap as a Boolean satisfiability / integer-programming problem in Google OR-Tools CP-SAT lets us enforce **Profile A** as hard mathematical constraints:
  * **No checkerboards (`CHK`)** and **no isolated pixels (`ISO`)**.
  * **2×2 Ink Core minimum (`HLN`):** Every foreground stroke is built from overlapping `2×2` blocks; 1 px non-core pixels are penalized so stems stay solid and never notch into "railroad tracks."
  * **2×2 CounterBox placement (`CNT` / `HOLE_DRIFT`):** Enclosed holes are modeled as 2D non-overlapping intervals (`add_no_overlap_2d`) anchored near the donor's true counter centroids.
  * **Topological Lazy Cuts (`SPURIOUS_HOLE`, `FG_LOSS`):** If a candidate solution bridges an open bay (creating an extra enclosed hole) or merges separate components (like the dot on `i`/`j` or bars on `±`), the solver adds a targeted forbidden-assignment cut and re-solves.
  * **Un-dilated Aperture Protection:** Concave open bays (`a`, `s`, `c`, `e`) are detected via convex-hull subtraction on the *un-dilated* donor mask (aligned with the same baseline transform), preventing bold dilation from erasing bay protection.

#### 3. Tier 2 (`>= 20 px`): Ridge-Calibrated SDF + Deterministic Polish
* **Why:** At `20–40 px`, a glyph has enough pixel budget (`4 px` stems at `32 px`) that SDF thresholding already preserves counters and proportions. Running CP-SAT on a `32×40` grid would be unnecessarily slow. Instead, we measure native stem width on the **medial-axis ridge** (`dist_in >= maximum_filter(dist_in, 3)`), threshold to the target stem width, and run a 3-pass deterministic topology polish.

#### 4. The 9-Gate Verification Suite (`epd_audit.py`)
Every extracted glyph is audited automatically—no visual regressions can silently slip through:
1. `CHK` — No diagonal-only checkerboard touches.
2. `ISO` — No isolated 1 px dots.
3. `HLN` — No 2+ pixel 1 px-wide hairlines (under strict Profile A).
4. `CNT` — Every enclosed counter contains at least a `2×2` background block.
5. `BASE` — Baseline-sitting glyphs never spill below `headroom_px + cap_px`.
6. `FG_LOSS` — Foreground component count never drops below the donor's component count.
7. `HOLE_DRIFT` — Every expected donor counter is preserved near its original location.
8. `SPURIOUS_HOLE` — No open bay is bridged into an accidental extra counter.
9. `CONFUSE` — Solved-bitmap IoU check against peer glyphs in the strike to catch illegible collisions.

---

## 4. Current Status & Proven Results

* **Alphanumeric Core (`62` glyphs × `8` strikes):** **`496 / 496 PASS` (100%)** across `12 px` (normal, bold, italic) and `16, 20, 24, 32, 40 px` (normal) with zero manual overrides.
* **Full 592-Codepoint Stress Test (`12 px` + `32 px`):** Runs in `~178 s` in parallel (`ProcessPoolExecutor`), achieving `100%` on Arrows, Phonetic Extensions, and Misc Math-A, and `93.9%` overall at `32 px` (with most remaining flags being cross-script homoglyphs and accented base-letter IoU collisions rather than geometric defects).
* **Next Milestone:** Finalize the `< 16 px` micro-symbol policy (routing tiny superscripts/dense math to Profile B), wire `StrikeGlyph` directly into LVGL v9 C/H emission with baked-in sidebearings, and verify on physical `200×200` Waveshare 1.54" V2 hardware.
