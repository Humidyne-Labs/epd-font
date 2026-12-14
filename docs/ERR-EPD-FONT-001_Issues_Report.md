# ERR-EPD-FONT-001: `epd-font` Formal Pipeline Issues & Error Matrix Report

## 1. Document Control & Baseline Metadata

- **Report ID:** `ERR-EPD-FONT-001`
- **Format Specification:** `SPEC-EPD-FONT-ERR-000`
- **Generated:** `2026-11-29 00:30`
- **Branch / Baseline:** `ufo-bilevel-v3` (Rollback Archive: `backups/masters_pristine_f965c55.zip`)
- **Preconditioning Baseline (`PRE-GATE-01..07`):** `3968 / 3968` symbol glyphs passed across `44` UFOs
- **Quantization Baseline (`GATE-01..04`):** `63880 / 63936` (**99.91% PASS**, `56` failed) across `108` strikes

---

## 2. Full Processing Pipeline Architecture

```mermaid
graph TD;
    subgraph StageP ["Stage P0-P5: In-Place Master Preconditioning"]
        RawUFO["masters/sans, mono, symbols, icons"] --> Precond["runner/preconditioner.py"];
        Precond --> CanonUFO["Canonical 1000-UPM UFO 3 + icons/"];
        Precond --> PreGates["PRE-GATE-01..07 Manifest"];
    end;
    subgraph Stage1 ["Stage 0-1: Instantiation and Style-Routed Pre-Conditioning"]
        CanonUFO --> VF["DesignSpace 5.1 Variable Fonts"];
        VF --> Ref64["64-PPEM Invariants (C_ink, C_hole, Masks, Projection)"];
        VF --> TrackA["Track 1A (Upright/Mono): Offset + 32-Phase Coverage"];
        VF --> TrackB["Track 1B (Italic): Analytical 3-Channel MSDF"];
        CanonUFO --> TrackC["Track 1C (Icons): 16x16 Coverage + MSDF"];
    end;
    subgraph Stage2 ["Stage 2-4: CP-SAT Quantization, Gates, and Serialization"]
        Ref64 --> CPSAT["OR-Tools CP-SAT Solver (runner/quantizer.py)"];
        TrackA --> CPSAT;
        TrackB --> CPSAT;
        TrackC --> CPSAT;
        CPSAT --> VirginGates["Virgin Gates GATE-01..06 (runner/gates.py)"];
        CPSAT --> Serializers["BDF 2.2 + AFM + LVGL .c/.h + CSV + Vault"];
    end;
```

| Stage | Module | Primary Function | Gate Enforcement |
| :--- | :--- | :--- | :--- |
| **Stage P0–P5** | `runner/preconditioner.py` | Cubic conversion, boolean union, CCW/CW winding, Y-zone map, 256-PPEM EDT, CW counter expansion, `85 UPM` gap lock | `PRE-GATE-01..07` |
| **Stage 1** | `runner/designspace_gen.py` | Per-PPEM DesignSpace 5.1 XML generation (`XTRA`, `XOPQ`, `YOPQ`, `opsz`) | Schema validation |
| **Stage 1B** | `runner/msdf.py` | Chlumsky 3-channel RGB edge-colored MSDF `D[r, c] = median(R, G, B)` | Border exterior sign |
| **Stage 2** | `runner/quantizer.py` | Dual background flow, geodesic Voronoi partitions, CP-SAT solve | `GATE-01..04` |
| **Stage 3–4** | `runner/compile_strikes.py`, `runner/serializers.py` | BDF 2.2, `.afm`, LVGL `.c`/`.h`, CSV, Vault | `GATE-05`, `GATE-06` |
| **Audit** | `runner/gates.py` | Strike-level virgin audit & proof sheet generation | `AUDIT.md`, `audit_report.json` |

---

## 3. Actual Mathematical Gate Conditions

### 3.1 Preconditioning Gates (`PRE-GATE-01` through `PRE-GATE-07`)

| Gate ID | Assertion | Mathematical Pass Condition | Failure Code |
| :--- | :--- | :--- | :--- |
| `PRE-GATE-01` | Contour & Spline Validity | `quad_count == 0` and valid CCW outer / CW inner winding | `INVALID_CONTOUR_TOPOLOGY` |
| `PRE-GATE-02` | Topological Invariance | `C_ink(post) == C_ink(raw)` and `C_hole(post) == C_hole(raw)` | `PRECONDITION_TOPOLOGY_SHIFT` |
| `PRE-GATE-03` | Baseline & Zone Alignment | Flat baseline extrema within `+-1.0 UPM` of `y = 0` | `VERTICAL_ZONE_DRIFT` |
| `PRE-GATE-04` | Stem Width Convergence | `W_stem_UPM` within `+-4.0 UPM` of target (or clamped bound) | `STEM_TARGET_UNREACHABLE` |
| `PRE-GATE-05` | Minimum Hairline Floor | `W_horiz_UPM >= 38.0 UPM` (`41.0 UPM` pre-offset clamp) | `HAIRLINE_UNDERFLOW` |
| `PRE-GATE-06` | Slant Angle Tolerance | Measured slant within `+-0.25 deg` of `italicAngle` | `SLANT_ANGLE_MISMATCH` |
| `PRE-GATE-07` | Monospace Advance | `advanceWidth == 600 UPM` on 100% of mono glyphs | `ADVANCE_WIDTH_VIOLATION` |

### 3.2 Quantization & Strike Gates (`GATE-01` through `GATE-06`)

| Gate ID | Assertion | Mathematical Pass Condition | Failure Code |
| :--- | :--- | :--- | :--- |
| `GATE-01` | Solver Termination Status | `status in {OPTIMAL, FEASIBLE}` (never `INFEASIBLE` or `UNKNOWN`) | `SOLVER_STATUS` |
| `GATE-02` | Foreground Component Count | `count_cc_8(X) == C_ink` (from 64-PPEM reference) | `STROKE_BREAK_OR_MERGE` |
| `GATE-03` | Enclosed Counter Count | `count_holes_4(1 - X) == C_hole` (from 64-PPEM reference) | `COUNTER_COLLAPSE` |
| `GATE-04` | Minimum Stem Width | `percentile_65(row_runs(primary_comp)) >= min(v_stem_min, h_bar_min)` | `STEM_UNDERFLOW` |
| `GATE-05` | Baseline Alignment | `ofs_y == 0` and `drift == 0` across `{H, I, E, L, T}` | `BASELINE_DRIFT` |
| `GATE-06` | Monospace Invariance | `std(adv_w) == 0.0` across all spacing glyphs (`cp >= 0x20`) | `MONO_WIDTH_MISMATCH` |

---

## 4. Multi-Dimensional Error Matrix

### 4.1 Per-Strike Error Matrix

| Strike Symbol | Passed / Total | Pass % | GATE-01 | GATE-02 | GATE-03 | GATE-04 | GATE-05 | GATE-06 |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |
| `humid1_font_epd_condensed_bold-italic_14` | `588 / 592` | 99.3% | 0 | 0 | 0 | 4 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_16` | `591 / 592` | 99.8% | 0 | 0 | 0 | 1 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_18` | `589 / 592` | 99.5% | 0 | 0 | 0 | 3 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_20` | `588 / 592` | 99.3% | 0 | 0 | 0 | 4 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold-italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_bold_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_condensed_normal_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_14` | `580 / 592` | 98.0% | 0 | 0 | 0 | 12 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_16` | `583 / 592` | 98.5% | 0 | 0 | 0 | 9 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_18` | `589 / 592` | 99.5% | 0 | 0 | 0 | 3 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_20` | `591 / 592` | 99.8% | 0 | 0 | 0 | 1 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_24` | `589 / 592` | 99.5% | 0 | 0 | 0 | 3 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_28` | `590 / 592` | 99.7% | 0 | 0 | 0 | 2 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_32` | `591 / 592` | 99.8% | 1 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold-italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_bold_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_mono_normal_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_14` | `588 / 592` | 99.3% | 0 | 0 | 0 | 4 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_16` | `591 / 592` | 99.8% | 0 | 0 | 0 | 1 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_18` | `589 / 592` | 99.5% | 0 | 0 | 0 | 3 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_20` | `587 / 592` | 99.2% | 1 | 0 | 0 | 4 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold-italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_bold_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_italic_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_14` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_16` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_18` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_20` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_24` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_28` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_32` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_36` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |
| `humid1_font_epd_sans_normal_40` | `592 / 592` | 100.0% | 0 | 0 | 0 | 0 | PASS | PASS |

### 4.2 Per-Unicode-Block Error Matrix

| Unicode Block | Passed / Total | Pass % | GATE-01 | GATE-02 | GATE-03 | GATE-04 |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: |
| `basic_latin` | `10256 / 10260` | 100.0% | 1 | 0 | 0 | 3 |
| `latin1_supplement` | `10366 / 10368` | 100.0% | 0 | 0 | 0 | 2 |
| `greek_and_coptic` | `8310 / 8316` | 99.9% | 0 | 0 | 0 | 6 |
| `superscripts_subscripts` | `4934 / 4968` | 99.3% | 0 | 0 | 0 | 34 |
| `letterlike_units` | `971 / 972` | 99.9% | 1 | 0 | 0 | 0 |
| `arrows` | `1725 / 1728` | 99.8% | 0 | 0 | 0 | 3 |
| `math_operators` | `26346 / 26352` | 100.0% | 0 | 0 | 0 | 6 |
| `misc_technical` | `972 / 972` | 100.0% | 0 | 0 | 0 | 0 |

### 4.3 Basic Latin (`0x0020–0x007E`) Failure Ledger

| Strike | Glyph | Gate Failure |
| :--- | :--- | :--- |
| `humid1_font_epd_condensed_bold-italic_14` | `exclam` | `GATE-04 FAIL: STEM_UNDERFLOW (v_stem=2.60 < 3, ridge_edt=2.21)` |
| `humid1_font_epd_mono_bold-italic_14` | `quotedbl` | `GATE-04 FAIL: STEM_UNDERFLOW (v_stem=2.00 < 3, ridge_edt=2.00)` |
| `humid1_font_epd_sans_bold-italic_14` | `exclam` | `GATE-04 FAIL: STEM_UNDERFLOW (v_stem=2.60 < 3, ridge_edt=2.21)` |
| `humid1_font_epd_sans_bold-italic_20` | `at` | `GATE-01 FAIL: SOLVER_STATUS=UNKNOWN` |

### 4.4 Gate & Failure Sub-Mode Distribution

| Failure Sub-Mode | Count | Share of Failures | Affected Strikes |
| :--- | ---: | ---: | ---: |
| `GATE-04 FAIL: STEM_UNDERFLOW` | 54 | 96.4% | 14 |
| `GATE-01 FAIL: SOLVER_STATUS=UNKNOWN` | 2 | 3.6% | 2 |

---

## 5. Summary of Prevalent Blocking Errors

### Blocking Error 1: `GATE-04 FAIL: STEM_UNDERFLOW` (`54` failures, `96.4%`)

- **Top Offending Glyphs:** `uni1D62` (7), `dieresistonos` (6), `uni2088` (6), `uni2071` (5), `uni2078` (4), `uni207C` (3)
- **Affected Strikes:** `14` strikes

### Blocking Error 2: `GATE-01 FAIL: SOLVER_STATUS=UNKNOWN` (`2` failures, `3.6%`)

- **Top Offending Glyphs:** `uni211D` (1), `at` (1)
- **Affected Strikes:** `2` strikes

