# `epd-font` — Remedial Guide & Operator Workbook

| Field | Value |
| :--- | :--- |
| Document Format | `REM-SPEC-001` |
| Project & Version | `epd-font` v`5.0.0` |
| Effective Date | `2026-12-29` |
| Visual Companion | [REMEDIAL.html](REMEDIAL.html) |

## 1. The 60-Second Mental Model

Think of `epd-font` as a **precision stamp-maker for pure black-and-white e-paper screens**. Normal desktop fonts rely on gray anti-aliased pixels to look smooth. A 1-bit electrophoretic display (**1-bpp**, meaning 1 bit per pixel: pure black or pure white, zero grays) throws those grays away, which causes thin letter stems to vanish and small enclosed loops (like the inside of `e`, `a`, `8`, or `B`) to plug shut.

`epd-font` solves this in three passes:

1. **Supersample & Thicken (`Stage 1`):** It draws each letter at `8x` resolution, widens vertical stems slightly without growing height, and snaps the outline to an integer pixel grid.
2. **Threshold & Surgically Repair (`Stage 2 + Stage C`):** It turns the `8x` grid into a 1-bit bitmap and runs an automated shape check (**topology gate**). If every stem is intact and every loop is open, the letter passes immediately. Only broken letters go to a mathematical puzzle solver (**CP-SAT**, Constraint Programming Satisfiability) that flips the fewest possible pixels to reopen a closed loop or reconnect a detached dot.
3. **Align, Kern & Export (`Stage 3 + LVGL Emitter`):** It locks every letter onto shared horizontal guide lines so baselines never bounce up and down, computes tight 1-bit letter-pair spacing (**silhouette kerning**), and writes ready-to-compile C files for **LVGL `>= 9.6.0`** on an ESP32-S3 (`200 x 200 px`, `188.15 DPI`).

**The Single Most Important Rule:** Every compiled strike at `>= 14 px` must uphold the **Hard Stem Contract** (`>= 2 px` vertical stems on Normal/Italic, `>= 3 px` on Bold, `>= 1 px` horizontal crossbars), and the entire 22-strike font pack must fit inside the `3,145,728`-byte (`3 MiB`) ESP32-S3 flash `.rodata` budget (currently `70,384` bytes, or `2.24%`).

## 2. Prerequisites, Toolchain & Environment Setup

| Requirement | Version / Target | Why It Is Needed |
| :--- | :--- | :--- |
| Python | `>= 3.11, < 3.14` (local `.venv` uses `3.12`) | Runs the `epd_v5` synthesis, proof-sheet, and LVGL export CLI |
| Core Python packages | Defined in `pyproject.toml` (`numpy`, `scipy`, `Pillow`, `ortools`, `fonttools`, `skia-python`, `PyYAML`) | High-res rasterization, Signed Distance Field math, OpenCV topology checks, and CP-SAT repair |
| Dev tools | `pytest`, `ruff`, `mypy`, `types-PyYAML` | Local lint, format, strict type checking, and unit test gates |
| Node.js + `npm` *(optional)* | Any current LTS on `PATH` | Only required if you rebuild the parametric `EPDSans23` Iosevka TTFs (`build-font` or `sweep`) |
| Pre-built Iosevka TTFs | `<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted` | Supplies the `Regular`, `Bold`, and `Italic` master outlines for `proof`, `sheets`, and `build-pack` |

### Fresh Machine Setup

```bash
# 1. Create and activate a virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install epd-font and its development dependencies
pip install -e ".[dev]"

# 3. Confirm the CLI is reachable
python -m epd_v5 --help
```

For the canonical lint, format, strict type-check, and test commands, see [`CONTRIBUTING.md#required-local-gates`](CONTRIBUTING.md#required-local-gates).

## 3. Repository Architecture & File Map

```text
[config/*.json] + [Iosevka TTFs] + [masters/terminus/*.bdf] + [masters/icons/*]
        |
        v
Stage 1: 8x Anisotropic Align & Coverage (epd_v5/align.py)
        |
        v
Stage 2 + C: Hybrid SDF -> Topology Gate -> Surgical CP-SAT (sdf_direct.py, topology.py, solver.py)
        |
        v
Stage 3: Locked MetricLines & 1-bpp Silhouette Kerning (epd_v5/register.py)
        |
        v
LVGL v9.6+ C/H Pack + CMake + SPDX Licenses -> dist/h1os_epd_v5/ (export_lvgl.py, pack.py)
```

| Path | Plain-English Role |
| :--- | :--- |
| `config/epd_font_v5.json` | Master pack recipe: lists all 22 strikes, anisotropic stem widths, and semantic font macros (`H1OS_FONT_*`) |
| `config/esp32s3_n8r8_hw.json` | Target hardware contract: `200 x 200` display geometry and `3,145,728`-byte flash `.rodata` ceiling |
| `config/icons_tier1.json` | Curated Tier-1 icon list: 53 Font Awesome 7 Solid icons + 37 Lucide Regular icons |
| `epd_v5/cli.py` | Command-line entrypoint (`python -m epd_v5 <subcommand>`) |
| `epd_v5/pack_config.py` | Fail-fast JSON parser that validates all three config manifests into frozen dataclasses |
| `epd_v5/align.py` | Stage 1: `8x` supersampling, 1D horizontal dilation, affine grid-fit, and open-bay protection |
| `epd_v5/sdf_direct.py` | Stage 2 primary engine: SDF threshold, skin-tag polish, and minimal-Hamming CP-SAT repair |
| `epd_v5/topology.py` | Stage C gate: counts connected ink pieces and enclosed loops, emitting targeted `LazyCut` fixes |
| `epd_v5/solver.py` | Full pixel-direct CP-SAT solver used for `cpsat` proof sheets and canary floor discovery |
| `epd_v5/bitmap_source.py` | Direct bit-exact Terminus BDF parser and `8x` Pillow/FreeType icon rasterizer |
| `epd_v5/register.py` | Stage 3: calibrates shared `MetricLines` from `H`, `x`, `p` and computes 1-bit kerning pairs |
| `epd_v5/export_lvgl.py` & `epd_v5/pack.py` | Packs MSB-first 1-bpp bitstreams, wires `.fallback` chains, copies SPDX licenses, and emits C/H + CMake |
| `masters/` | Native `ter-u12b.bdf`, `fa7_solid.otf`, `lucide.ttf`, and upstream license texts (`masters/README.md`) |
| `firmware/esp32s3_font_bench/` | Drop-in ESP-IDF 5-screen on-device benchmark component for visual verification on real EPD hardware |
| `docs/specs/` & `docs/decisions/` | Formal technical specification (`SPEC-EPD-FONT-001.md`) and MADR 4.0.0 decision records |

For the full 16-module dependency map and LVGL invariants, see [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 4. Plain-English Subsystem Deep Dives

### Anisotropic 8x Alignment (`epd_v5/align.py`)
If you shrink a vector font straight to `14 px`, thin vertical stems fall halfway between pixel columns and vanish. `align.py` draws the letter `8x` larger (`112 px`), applies a horizontal-only dilation (`anisotropic_kx_8x`: `5` for Regular, `9` for Bold, `7` for Italic at `14 px` — zero vertical growth), and resamples the bounding box onto exact integer pixel edges. It also builds an **aperture mask** (concave open bays like the inside of `v`, `u`, or `n`) so the solver never accidentally fills open letter mouths.

### 3-Layer Onion Rasterizer & Surgical Repair (`epd_v5/sdf_direct.py`, `epd_v5/topology.py`)
Rather than running a heavy optimizer on every letter, the pack builder uses a fast 3-layer filter:
1. **SDF Threshold + ISO Cleanup:** Keeps pixels above the coverage cutoff (`0.44` Normal/Italic, `0.42` Bold) and drops lone 1-pixel speckles (`remove_isolated_pixels`).
2. **Skin-Tag Polish:** Removes stray 1-pixel nubs sticking out of flat 3-pixel horizontal bars (such as the crossbar of `5`).
3. **Topology Gate + Surgical CP-SAT:** Checks that the 1-bit letter has the exact expected number of connected ink components (`C_fg`) and open enclosed loops (`C_bg`, called **counters**). Passing letters finish immediately. Failing letters enter a Hamming-anchored CP-SAT solver that flips the fewest pixels needed to satisfy a `LazyCut` (`EXCLUSION` to punch open a filled loop, `INCLUSION` to seal a broken rim or reconnect an island).

### Locked `MetricLines` & Silhouette Kerning (`epd_v5/register.py`)
Solving each letter independently can leave baselines jittering by 1 pixel. After solving, `calibrate_metric_lines` measures the solved `H`, `x`, and `p` bitmaps to lock four integer horizontal lines (`y_cap_top`, `y_x_top`, `y_baseline`, `y_desc_bot`). Every glyph is registered to those lines (`Q` is registered as a tall descender so its tail sits cleanly below the baseline). Finally, `compute_silhouette_kern` slides adjacent 1-bit glyph silhouettes together until they reach the target gap while forbidding diagonal checkerboard touch points.

### Multi-Source Pack Assembly & `.fallback` Chains (`epd_v5/pack.py`, `epd_v5/export_lvgl.py`)
A complete H1OS pack combines three sources into one ESP-IDF component (`dist/h1os_epd_v5/`):
- **Iosevka `EPDSans23`:** `14, 16, 20 px` (`normal`, `bold`, `italic`) and `24, 32 px` (`normal`, `bold`)
- **Terminus BDF:** `12 px` `bold` parsed bit-for-bit with zero resampling
- **Tier-1 UI Icons:** Font Awesome 7 Solid (53 icons) and Lucide Regular (37 icons) at `14, 16, 20, 24 px`

Every text font automatically links its LVGL `.fallback` pointer to the nearest-size FA7 Solid strike, which in turn falls back to the nearest-size Lucide Regular strike. That lets firmware mix text and icon macros (`EPD_ICON_FA_*`, `EPD_ICON_LUCIDE_*`) in a single LVGL label.

## 5. Operator Reference (CLI Subcommands, Flags & Config Knobs)

Run all commands as `python -m epd_v5 <subcommand> [flags]`.

| Subcommand | Flag | Default | Valid Range / Values | Effect |
| :--- | :--- | :--- | :--- | :--- |
| `build-font` | `--iosevka-repo` | *(required)* | Directory path | Writes `private-build-plans.toml` and runs `npm run build` (`600.0s` timeout) |
| `build-font` | `--j-cmd` | `4` | Positive integer | Parallel worker threads passed to Iosevka `--jCmd` |
| `proof` | `--ttf-dir` | *(required)* | Directory path | Folder containing unhinted `-Regular.ttf`, `-Bold.ttf`, `-Italic.ttf` |
| `proof` | `--out-dir` | *(required)* | Directory path | Output folder for `epd_v5_canary_1x.png`, `_4x.png`, and EPD mockups |
| `proof` | `--sizes` | `12 13 14` | One or more ints (px) | Pixel sizes tested against the 15-glyph Phase 0 canary set |
| `proof` | `--epd-size` | `12` | Integer (`0` disables) | Pixel size for the `200 x 200` EPD proof mockup |
| `sheets` | `--ttf-dir` | *(required)* | Directory path | Unhinted Iosevka TTF bundle directory |
| `sheets` | `--out-dir` | *(required)* | Directory path | Output folder for full charset sheets (`4x`) and `200 x 200` EPD mockups (`3x`) |
| `sheets` | `--sizes` | `12 14 16` | One or more ints (px) | Strike heights to render |
| `sheets` | `--mode` | `cpsat` | `cpsat`, `sdf`, `hybrid`, `hybrid_23`, `raw8x`, `raw8x_cpsat` | Rasterization backend (`hybrid_23` matches the production `14 px` pack algorithm) |
| `sweep` | `--iosevka-repo` | *(required)* | Directory path | Iosevka repo used for 2-stage parametric canary sweeps |
| `sweep` | `--out-dir` | *(required)* | Directory path | Output folder for sweep results and cached TTF bundles |
| `sweep` | `--size` | `12` | Positive integer (px) | Target pixel height for sweep scoring |
| `sweep` | `--j-cmd` | `4` | Positive integer | Parallel Iosevka build workers |
| `build-pack` | `--config` | `config/epd_font_v5.json` | JSON manifest path | Pack manifest defining strikes, semantic roles, and license files |
| `build-pack` | `--ttf-dir` | *(required)* | Directory path | Unhinted Iosevka `EPDSans23` TTF directory |
| `build-pack` | `--out-dir` | `None` (uses manifest `dist_dir`) | Directory path | Optional override for output component folder (default: `dist/h1os_epd_v5`) |

### Key Manifest Settings (`config/epd_font_v5.json` & `config/esp32s3_n8r8_hw.json`)

| Setting | Current Value | Effect |
| :--- | :--- | :--- |
| `anisotropic_kx_8x` | `Regular: 5, Bold: 9, Italic: 7` | 1D horizontal dilation in `8x` subpixels (full at `<= 14 px`, halved at `16 px`, `0` at `>= 20 px`) |
| `output.primary_header` / `compat_header` | `h1os_fonts.h` / `humid1_fonts.h` | Umbrella LVGL v9.6+ headers emitted with circular-include guards |
| `flash_budget_bytes` | `3145728` (`3 MiB`) | Hard ceiling on total compiled `.rodata`; build fails fast if exceeded |

## 6. Detailed Use Cases & Copy-Paste Recipes

1. **First Verified Run (Full 22-Strike LVGL Font Pack):**
   ```bash
   python -m epd_v5 build-pack --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted"
   ```
   *Expected output:* Prints per-strike admission counts, glyph/kern counts, and `.rodata` bytes, then writes `dist/h1os_epd_v5/` (`h1os_fonts.h`, `humid1_fonts.h`, 22 `.c`/`.h` pairs, `CMakeLists.txt`, `NOTICE.txt`, and `licenses/`). Total footprint is `70,384` bytes (`2.24%` of `3 MiB`).

2. **Visual Proof Inspection (`14 px` Production `hybrid_23` Mode):**
   ```bash
   python -m epd_v5 sheets \
     --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
     --out-dir "build/epd_v5_14px_23" \
     --sizes 14 \
     --mode hybrid_23
   ```
   *Expected output:* Generates `4x` full ASCII + telemetry charset sheets and `3x` `200 x 200` EPD mockups in `build/epd_v5_14px_23/`.

3. **Phase 0 Canary Floor Benchmark (`12, 13, 14 px`):**
   ```bash
   python -m epd_v5 proof \
     --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
     --out-dir "build/epd_v5_proof" \
     --sizes 12 13 14 \
     --epd-size 14
   ```
   *Expected output:* Prints admission counts across all 15 canary glyphs, Bold/Regular ink ratio (`[1.15, 1.45]` target), empirical floor per style, and saves `epd_v5_canary_1x.png` + `_4x.png`.

4. **Build Custom `EPDSans23` Iosevka Master TTFs In-Place:**
   ```bash
   python -m epd_v5 build-font --iosevka-repo "<IOSEVKA_REPO>" --j-cmd 4
   ```
   *Expected output:* Writes `private-build-plans.toml` into `<IOSEVKA_REPO>`, builds Regular/Bold/Italic unhinted TTFs, and prints the 12-character `param_hash` and output directory.

5. **Stage Pack Output to a Custom Test Directory Without Touching `dist/`:**
   ```bash
   python -m epd_v5 build-pack \
     --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
     --out-dir "build/pack_sandbox"
   ```

6. **Run a 2-Stage Parametric Iosevka Canary Sweep (`sweep`):**
   ```bash
   python -m epd_v5 sweep \
     --iosevka-repo "<IOSEVKA_REPO>" \
     --out-dir "build/epd_v5_sweep" \
     --size 14 \
     --j-cmd 4
   ```
   *Expected output:* Caches subsetted TTF candidates under `build/epd_v5_sweep/ttf_cache/`, ranks candidates in a CSV leaderboard, and saves a Top-5 contact sheet plus `winning_plan.toml`.

7. **Compare Rasterizer Backends Side-by-Side (`sdf`, `hybrid`, `hybrid_23`, `raw8x`, `raw8x_cpsat`, `cpsat`):**
   ```bash
   python -m epd_v5 sheets \
     --ttf-dir "<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted" \
     --out-dir "build/mode_compare_hybrid" \
     --sizes 14 16 \
     --mode hybrid
   ```

8. **Wire the ESP32-S3 Font Bench & Mixed Text/Icon Labels in Firmware (`firmware/esp32s3_font_bench/`):**
   Copy `dist/h1os_epd_v5/` and `firmware/esp32s3_font_bench/` into your ESP-IDF project's `components/` directory, then initialize in task context:
   ```c
   #include "epd_font_bench.h"

   static epd_font_bench_t s_bench;

   static void my_epd_refresh(bool full_refresh, void *ctx) {
       (void)ctx;
       ssd1681_flush(full_refresh); /* Your panel flush routine */
   }

   void app_start_font_bench(void) {
       epd_font_bench_config_t cfg = {
           .root_screen = NULL,
           .on_refresh_epd = my_epd_refresh,
           .on_screen_changed = NULL,
           .user_ctx = NULL,
       };
       ESP_ERROR_CHECK(epd_font_bench_init(&s_bench, &cfg));
       /* Bind GPIO button tasks to epd_font_bench_btn_next_cb(&s_bench) / _prev_cb(&s_bench) */
   }
   ```
   Mix text and both Tier-1 icon sets in a single LVGL label via the native `.fallback` chain:
   ```c
   lv_label_set_text(lbl, EPD_ICON_FA_WIFI " " EPD_ICON_LUCIDE_CPU " 23.4\xc2\xb0""C");
   ```

## 7. Troubleshooting & Quick Fixes

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `ConfigFileNotFoundError: Configuration file not found` | Relative path run outside repo root or misspelled `--config` | Run commands from the repository root (`epd-font/`) or pass an absolute path to `config/epd_font_v5.json` |
| `ConfigError: ... missing required key` or invalid hex codepoint | Hand-edited JSON manifest broke schema contract | Check the reported field path in `config/epd_font_v5.json`, `esp32s3_n8r8_hw.json`, or `icons_tier1.json`; icon `cp` values must be hex strings like `"0xF00C"` |
| `IosevkaArtifactNotFoundError: Missing TTF ending with '-Regular.ttf'` | `--ttf-dir` points to repo root instead of `TTF-Unhinted/` | Point `--ttf-dir` to `<IOSEVKA_REPO>/dist/EPDSans23/TTF-Unhinted` (or run `build-font` first) |
| `IosevkaArtifactNotFoundError: npm executable not found on PATH` | Node.js / `npm` is missing from the active shell | Install Node.js LTS and reopen your terminal, or use pre-built TTFs with `--ttf-dir` |
| `IosevkaBuildError: Iosevka build timed out after 600.0s` | Iosevka `npm run build` stalled or was CPU-starved | Lower `--j-cmd` (e.g., `--j-cmd 2`) or verify `npm run build` succeeds inside `<IOSEVKA_REPO>` |
| `BitmapSourceError: BDF ... missing requested codepoint(s)` | Requested telemetry codepoint is absent from `ter-u12b.bdf` | Confirm the glyph exists in `masters/terminus/ter-u12b.bdf` or remove the unsupported codepoint from the strike's requested list |
| `LicenseFileNotFoundError: Required license file missing` | A license file referenced by `epd_font_v5.json` or `icons_tier1.json` was moved or deleted | Restore the missing file under `masters/licenses/` or `LICENSE` (see `masters/README.md`) |
| `FlashBudgetExceededError: Flash budget exceeded` | Added strikes or sizes pushed total `.rodata` past `3,145,728` bytes | Prune unused sizes/strikes in `config/epd_font_v5.json` or update `flash_budget_bytes` in `config/esp32s3_n8r8_hw.json` if moving to a larger flash partition |

## 8. Format Note (`REM-SPEC-001`)

This repository maintains paired `REMEDIAL.md` (diff-friendly text) and [`REMEDIAL.html`](REMEDIAL.html) (illustrated zero-JS companion) onboarding guides. Update both files in the same pass whenever commands, defaults, or measured figures change.
