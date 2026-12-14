# `epd-font` v3.0.0 — Maintainer & Architecture Specification

**Specification IDs:** `SPEC-EPD-FONT-PRE-001` (Preconditioning) & `SPEC-EPD-FONT-OPT-002` (Quantization & Serialization)  
**Author:** Humiditron (`https://github.com/humiditron`)  
**Repository:** `https://github.com/Humidyne-Labs/epd-font`

---

## 1. Golden Master Corpus & Source-Over-Pipeline Invariant

Every compiled font and icon strike MUST derive deterministically from the plain-text **UFO 3** masters under `masters/`. Binary `.ttf`, `.otf`, and `.bdf` files are never tracked as build sources.

| Directory | Contents | UPM / Curves | Upstream Donor |
| :--- | :--- | :--- | :--- |
| `masters/sans/` | 22 orthogonal UFO 3 masters (`11` Upright + `11` Italic) | `1000` UPM, cubic Bézier | Roboto Flex `v3.200` (`SIL OFL-1.1`) |
| `masters/mono/` | 6 orthogonal UFO 3 masters (`3` Upright + `3` Italic, `adv=600`) | `1000` UPM, cubic Bézier | Recursive Mono-Linear `v1.085` (`SIL OFL-1.1`) |
| `masters/symbols/` | 8 harmonized UFO 3 symbol masters | `1000` UPM, cubic Bézier | DejaVu `v2.37` + STIX Two `v2.13b171` |
| `masters/terminus/` | Native pixel-contour UFO 3 masters (`ter-u*.ufo`, `64` units/px) | Integer pixel grid | Terminus Font `v4.49.1` (`SIL OFL-1.1`) |
| `masters/icons/` | 8 canonical PUA icon UFO 3 masters (`icon_*.ufo`) | `1000` UPM, cubic Bézier | FA7, Lucide, Phosphor, Tabler |
| `masters/licenses/` | Complete verbatim upstream license files | Plain text | All bundled donors |

**Rule:** Never add per-codepoint pixel overrides (`if cp == 0xXXXX:`) or post-solve bitmap mutators to `runner/`. Fix outline defects in `masters/` or general-purpose mathematical invariants in `runner/preconditioner.py` / `runner/quantizer.py`.

---

## 2. Five-Stage Pipeline Architecture

| Stage | Module(s) | Responsibility | Outputs |
| :---: | :--- | :--- | :--- |
| **P0–P5** | `runner/preconditioner.py` | Cubic refitting (`Qu2CuPen`), `pathops` union & CCW/CW winding, Y-zone locking (`asc=780`, `desc=-220`, `cap=711`, `xh=528`), 256-PPEM EDT stem metrology, `41.0 UPM` hairline floor, `85 UPM` inter-component gap conditioning, icon UFO normalization | In-place `masters/`, `masters/precondition_manifest.json`, `masters/glyph_calibration.json` |
| **1** | `runner/designspace_gen.py` | Emit per-PPEM `DesignSpace 5.1` XML from `config/sizes/ppem_*.yaml` | `designspaces/epd_<P>px.designspace` |
| **2–3** | `runner/compile_strikes.py`, `runner/msdf.py`, `runner/quantizer.py`, `runner/terminus_icons.py` | Instantiate per-PPEM outlines, compute 64-PPEM topological invariants (`C_ink`, `C_hole`), run Track 1A (32-phase Skia coverage), Track 1B (Chlumsky 3-channel MSDF for italics), or Track 1C (icon coverage + MSDF), and solve 1-bpp bitmaps via deterministic OR-Tools CP-SAT (`random_seed = 42`) | Compiled strikes + `build/metadata/quantizer_audit_*.json` |
| **4** | `runner/serializers.py`, `tools/fw/epd_font_test_harness.py` | Emit LVGL `>= 9.6.0` `.c`/`.h` tables, circular-include-safe `epd_fonts.h` / `humid1_fonts.h` / `h1os_fonts.h`, on-device `humid1_epd_font_test.{c,h}`, Strike Vault (`build/dist/humid1_epd_vault.json.gz`), CSV metrics, and supplemental BDF 2.1 + AFM | `build/{c_arrays,dist,metrics,bdf,pbm}` |
| **5** | `runner/gates.py`, `runner/proofs.py`, `runner/pack_dist.py` | Enforce `GATE-01..06`, render `1x`/`8x`/PSF proofs, and assemble clean firmware distributions in `dist/` | `build/proofs/*`, `dist/epd-font_v3.0.0_distro.zip` |

---

## 3. Mathematical Verification Gates

### Preconditioning Gates (`PRE-GATE-01..07`)
- `PRE-GATE-01`: Zero quadratic segments; valid CCW outer / CW inner winding.
- `PRE-GATE-02`: Topological invariance (`C_ink`, `C_hole` unchanged post-preconditioning).
- `PRE-GATE-03`: Flat baseline extrema within `±1.0 UPM` of `y = 0`.
- `PRE-GATE-04`: Vertical stem width convergence within `±4.0 UPM` of target.
- `PRE-GATE-05`: Minimum hairline floor `>= 38.0 UPM`.
- `PRE-GATE-06`: Italic slant angle within `±0.25°` of `italicAngle`.
- `PRE-GATE-07`: Monospace advance locked at `600 UPM` across 100% of mono glyphs.

### Quantization & Strike Gates (`GATE-01..06`)
- `GATE-01`: CP-SAT termination status in `{OPTIMAL, FEASIBLE}` (zero `INFEASIBLE` or `UNKNOWN`).
- `GATE-02`: Foreground 8-connected component count matches 64-PPEM reference (`C_ink`).
- `GATE-03`: Enclosed background hole count matches 64-PPEM reference (`C_hole`).
- `GATE-04`: Stem floor meets `config/project.toml` `[schedule]` (`>= 2 px` normal/italic, `>= 3 px` bold/bold-italic).
- `GATE-05`: Zero baseline drift (`0 px`) across reference capitals.
- `GATE-06`: Monospace advance standard deviation `0.0000`.

---

## 4. Strike Vault (`v3.0.0`) & LVGL `>= 9.6.0` ABI Contract

### Strike Vault Schema (`humid1_epd_vault.json.gz`)
```json
{
  "schema_version": "3.0.0",
  "strikes": {
    "humid1_font_epd_sans_normal_14": {
      "family": "sans",
      "style": "normal",
      "size_px": 14,
      "line_height": 18,
      "base_line": 4,
      "source_ttf": "epd_14px.designspace",
      "glyphs": [
        { "cp": 65, "gid": 1, "adv_w_fp4": 128, "box_w": 7, "box_h": 10, "ofs_x": 1, "ofs_y": 0, "rows": ["..."] }
      ],
      "kern_pairs": [[1, 2, -1]]
    }
  }
}
```
`tools/fw/humid1_fw_emit.py` resolves `humid1_font_epd_<modifier>_<style>_<ppem>`, `humid1_font_terminus_<style>_<ppem>`, and `humid1_icon_<vendor>_<style>_<ppem>` symbols using 100% Python stdlib and enforces the `3 MByte` (`3,145,728` bytes) hardware partition budget.

### LVGL `>= 9.6.0` Descriptor Rules
- Strictly LVGL v9+ (`LV_COLOR_FORMAT_I1`, `bpp = 1`, zero v6/v7/v8 shims).
- Circular-include-safe headers (`#if !defined(LV_CONF_INTERNAL_H)` + forward-declared `struct _lv_font_t` + `EPD_FONT_EXTERN_DECLARE`) so `CONFIG_LV_FONT_CUSTOM_INCLUDE="h1os_fonts.h"` compiles cleanly.
- Validated `.fallback` pointers guarded by `#if LVGL_VERSION_MAJOR >= 9`, `.static_bitmap = 0` guarded for LVGL `>= 9.3.0`, and `.cap_height` / `.x_height` guarded for LVGL `>= 9.6.0`.

---

## 5. Distribution & Repository Hygiene Policy

| Artifact Category | Tracked in Git? | Included in `dist/`? | Notes |
| :--- | :---: | :---: | :--- |
| Golden UFO 3 masters (`masters/`) + licenses | **Yes** | Licenses only | Authoritative source of truth |
| Build scripts, configs, CMake, tests, docs | **Yes** | `tools/fw/` + CMake + schemes | Maintained repository code |
| Strike Vault (`humid1_epd_vault.json.gz`) | No (`.gitignore`) | **Yes** (`vault` / `both`) | Primary compact firmware payload |
| LVGL `.c`/`.h` + `humid1_epd_font_test.{c,h}` | No (`.gitignore`) | **Yes** (`c_arrays` / `both`) | Direct firmware compilation payload |
| Supplemental `.bdf` + `.afm` sidecars | No (`.gitignore`) | **No** | Supplemental inspection/interchange only |
| Debug `.pbm` / `.bpm` bitmaps & proof PNGs | No (`.gitignore`) | **No** | Verbose visual debug & audit artifacts only |

---

## 6. Release Verification Checklist

Before tagging a release or pruning stale branches:
1. Run `./scripts/01_generate_fonts.sh` and `./scripts/02_run_audits.sh` — confirm passing status in `build/proofs/AUDIT.md` and update `docs/ERR-EPD-FONT-001_Issues_Report.md`.
2. Run `./scripts/03_pack_dist.sh` — verify `dist/epd-font_v3.0.0_distro.zip` contains zero `.bdf`/`.afm`/`.pbm`/`.bpm` files and includes all `licenses/`.
3. Run code quality checks inside `.venv`:
   - `ruff check runner/ tests/ scripts/ tools/`
   - `mypy runner/ tests/`
   - `pytest -q`
4. Confirm `git status` is clean with zero generated artifacts tracked, then prune stale branches and tag the release on `main`.
