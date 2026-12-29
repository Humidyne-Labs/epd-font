# 0001. Hybrid Anisotropic SDF + Surgical CP-SAT Pipeline

- Status: accepted
- Date: 2026-12-29

## Context and Problem Statement

Standard FreeType/LVGL monochrome hinting collapses 2 px Regular and 3 px Bold stems or fills small enclosed counters (`e`, `a`, `8`, `B`) on 200x200 1-bit electrophoretic displays (188.15 DPI). Running full pixel-direct CP-SAT synthesis on every glyph in a multi-strike pack is slower and can introduce unnecessary pixel drift on glyphs that already rasterize cleanly.

## Considered Options

- Pure monochrome threshold from unhinted TTFs
- Full Pixel-Direct CP-SAT (`epd_v5/solver.py`) for every glyph
- Anisotropic 8x grid-fitted SDF threshold with surgical minimal-Hamming CP-SAT repair (`epd_v5/align.py` + `epd_v5/sdf_direct.py`)

## Decision Outcome

Chosen option: **Anisotropic 8x grid-fitted SDF threshold with surgical minimal-Hamming CP-SAT repair**, because it preserves donor glyph geometry on passing glyphs while guaranteeing topological invariants (`C_fg`, `C_bg`, counter area) on failing glyphs via minimal pixel flips.

### Consequences

- Good, because passing glyphs rasterize deterministically without invoking OR-Tools CP-SAT, keeping full pack builds fast.
- Good, because failing glyphs receive polarity-aware `LazyCut` constraints (`EXCLUSION` / `INCLUSION`) anchored to the SDF bitmap, preventing filled counters, spurious holes, and detached islands.
- Neutral, because `epd_v5/solver.py` remains in the package for full CP-SAT proof sheets and canary floor benchmarking.
