# `epd-font` v3.0.0 — Master Engineering Specification & Agent Invariants

This file constitutes the authoritative, always-active engineering and behavioral specification for autonomous agents and maintainers working on **`epd-font` v3.0.0 (`SPEC-EPD-FONT-PRE-001` & `SPEC-EPD-FONT-OPT-002`)** targeting 1-bit Electrophoretic Displays (EPD) on ESP32-S3 (`Waveshare 1.54" V2 / SSD1681`, `200 x 200 px`, `188.15 DPI`).

---

## 1. Core Engineering Philosophy

1. **Top-Down Architectural Integrity:**
   - The typography pipeline (`masters/ -> preconditioner -> designspaces -> MSDF + CP-SAT quantizer -> serializers -> gates -> pack_dist`) must hold its own weight as a uniform, general-purpose mathematical compiler.
   - Never layer ad-hoc patches over individual symptoms. If a stage has a structural flaw, fix or redesign the stage cleanly from the top down.
2. **The Plan-First & Re-Plan Law:**
   - Adhere strictly to the architectural design and active plan.
   - When a build stage or validation gate fails repeatedly (**Two-Strike Rule**), **STOP IMMEDIATELY**, isolate the root cause at the architectural level, and revise the plan rather than applying fragile workarounds.
3. **Fix the Source, Never Patch the Pipeline (`SOURCE-OVER-PIPELINE`):**
   - If a glyph has a defective outline, plugged counter, weak terminal, or incorrect stroke weight, fix the `.glif` outline in `masters/` or the general-purpose Stage P0–P5 preconditioner.
   - `runner/` must remain completely independent of individual glyph identities. **NEVER** add per-codepoint special cases (`if cp == 0xXXXX:`) or post-solve pixel mutators.

---

## 2. Rigid Constraints Inherited from H1OS (`H1OS-STD-001`)

1. **Zero Guesswork Policy:**
   - NEVER guess function signatures, YAML/TOML schema fields, UFO plist keys, or stem metrics. Inspect `config/project.toml`, `config/sizes/*.yaml`, `runner/*.py`, and `masters/` directly.
2. **Empirical Ground Truth:**
   - **Never Fabricate Metrics:** Stem widths, contrast ratios, counter void dimensions, and `.rodata` byte footprints MUST be measured directly from compiled `.bdf`, `.pbm`, `.c`, `audit_report.json`, or `quantizer_audit_*.json` outputs.
   - **Truthful Reporting:** Report actual tool exit codes, warning/error counts, and gate failures verbatim.
3. **188.15 DPI 1-Bit Electrophoretic Display Constraints (`Waveshare 1.54" V2 / SSD1681`):**
   - **Geometry & Margins:** `200 x 200 px` (`0.135 mm` pixel pitch, `188.15 DPI`), `6 px` left/right margins (`<= 188.0 px` usable string width).
   - **Strict 1-Bit Bi-Level (`LV_COLOR_FORMAT_I1`):** `100%` opacity (`LV_OPA_COVER`); zero grayscale anti-aliasing, alpha blending, or dithering.
   - **Optical-Floor Proportional Scaling:**
     - Vector families (`sans`, `condensed`, `mono`) at `14–40 px`: vertical stems clamp to `>= 2 px` (`normal`/`italic`) and `>= 3 px` (`bold`/`bold-italic`) in the optical-floor regime (`14–20 px`) and scale proportionally at `24–40 px`.
     - `terminus` (`12–40 px`): compiled directly from UFO 3 pixel-contour masters in `masters/terminus/`.
   - **Partition Budget:** Emitted LVGL `.c`/`.h` font tables must remain compatible with the `3 MByte` (`3,145,728` bytes) hardware flash partition.

---

## 3. Engineering Nomenclature & Technical Lexicon Policy

Strictly adhere to professional **Embedded Systems Hardware and Software Engineering** standards in all persisted repository content (code, comments, git commits, documentation, and test ledgers).

| Prohibited Jargon / Slang | Required Engineering Term | Technical Context |
| :--- | :--- | :--- |
| **stand-down / stand down** | **sleep transition / power down / suspend** | Low-power or inactive state transition. |
| **sentinel / sentry / bouncer** | **monitor / supervisor / watchdog** | Automated gate, verifier, or audit check. |
| **tripwire** | **threshold / limit trigger** | Quantitative boundary triggering a gate failure. |
| **sprint / sortie / mission** | **pass / build run / audit pass** | Execution pass of a compiler or verification stage. |
| **recon / reconnaissance** | **probing / inspection / querying** | Inspecting BDF, PBM, or UFO structures. |
| **payload** | **data buffer / artifact / bitmap table** | Serialized glyph data or JSON report. |
| **scaffold purge / purge** | **removal / erase / clear / pruning** | Deleting obsolete code, caches, or stale artifacts. |
| **neutralize** | **clear / reset / disable** | Clearing buffers or disabling an obsolete path. |
| **kill / terminate (non-POSIX)** | **halt / disable / abort** | Graceful shutdown or process stop. |
| **fallback / fall back** | **default / recovery mode** | Recovery logic *(Exception: `fallback` is permitted for LVGL `.fallback` / `fallback_symbol` API identifiers).* |
| **doctrine / dogma** | **standard / architecture / specification** | Engineering rules and design specifications. |

---

## 4. Pipeline Architecture, Environment Isolation & Verification Gates

1. **Five-Stage v3 Pipeline (`config/recipe.yaml`):**
   - Stage P0–P5 (`runner/preconditioner.py`): In-place UFO 3 preconditioning in `masters/{sans,mono,symbols,terminus,icons}` (`PRE-GATE-01..07`).
   - Stage 1 (`runner/designspace_gen.py`): Per-PPEM `DesignSpace 5.1` XML in `designspaces/epd_<P>px.designspace`.
   - Stage 2–3 (`runner/compile_strikes.py`, `runner/msdf.py`, `runner/quantizer.py`, `runner/terminus_icons.py`): Hybrid MSDF + OR-Tools CP-SAT 1-bpp quantization + native Terminus & PUA Icon suites.
   - Stage 4 (`runner/serializers.py`, `tools/fw/epd_font_test_harness.py`): LVGL `>= 9.6.0` `.c`/`.h`, `humid1_epd_font_test.{c,h}`, Strike Vault (`build/dist/humid1_epd_vault.json.gz`), CSV metrics, supplemental BDF 2.1/AFM, and debug PBM P1/P4.
   - Stage 5 (`runner/gates.py`, `runner/proofs.py`, `runner/pack_dist.py`): `GATE-01..06` hard gates, `1x`/`8x`/PSF proof sheets, and clean firmware distribution packaging (`dist/`).
2. **Python 3.12 Isolation:**
   - All Python commands MUST execute inside `<repo>/.venv` (`scripts/epd_font.bat` or `./scripts/epd_font.sh`) with `PYTHONNOUSERSITE=1`.
3. **Agent Tool Routing:**
   - Use `tools/agent/tools/` (`char_info.py`, `string_info.py`, `icon_search.py`, `bdf_info.py`, `pbm_info.py`, `font_catalog_info.py`) or `embedded-ops` MCP tools before writing ad-hoc parsing scripts.
4. **Mandatory Verification Suite:**
   - `scripts/01_generate_fonts.{bat,sh}` + `scripts/02_run_audits.{bat,sh}` + `scripts/03_pack_dist.{bat,sh}`
   - `ruff check runner/ tests/ scripts/ tools/`
   - `mypy runner/ tests/`
   - `pytest -q`
