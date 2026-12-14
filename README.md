# `epd-font` v3.0.0

**Deterministic 1-Bit Bi-Level Electrophoretic Display (EPD) Typography Pipeline**  
*UFO 3 + DesignSpace 5.1 • Hybrid MSDF + OR-Tools CP-SAT Quantization • LVGL `>= 9.6.0` & ESP-IDF Ready*

`epd-font` compiles plain-text, Git-diffable **UFO 3** golden masters (`masters/`) into crisp, optically floored **1-bpp (`LV_COLOR_FORMAT_I1`)** embedded fonts and PUA icon suites tuned for high-contrast electrophoretic displays (reference target: **Waveshare 1.54" V2 / SSD1681**, `200 × 200 px`, `188.15 DPI`, `135 µm` pixel pitch, `3 MByte` Flash budget on **ESP32-S3**).

---

## Key Features

- **Single Source of Truth (`masters/`):** All compiled strikes stem deterministically from canonical UFO 3 `.glif` masters (`sans`, `mono`, `symbols`, `terminus`, `icons`) with zero binary `.ttf`/`.otf`/`.bdf` blobs tracked in Git.
- **Deterministic Mathematical Quantization (`SPEC-EPD-FONT-OPT-002`):** Combines `SPEC-EPD-FONT-PRE-001` vector preconditioning (`runner/preconditioner.py`), Chlumsky 3-channel MSDF (`runner/msdf.py`), and OR-Tools CP-SAT integer optimization (`runner/quantizer.py`) with zero per-glyph post-solve pixel hacks.
- **Optical-Floor Proportional Scaling (`12–40 px`):** Enforces `>= 2 px` vertical stems for `normal`/`italic` and `>= 3 px` for `bold`/`bold-italic` at small sizes (`14–20 px`), scaling smoothly through `40 px`.
- **Zero-Dependency ESP-IDF / CMake Firmware Distribution:** Ship either a compact pre-rasterized Strike Vault (`humid1_epd_vault.json.gz`, emitted at CMake configure time in `< 0.15 s` using only Python stdlib) and/or pre-generated LVGL `>= 9.6.0` `.c`/`.h` pairs.
- **Built-In On-Device LVGL Font Test API:** Every build and firmware distribution emits `humid1_epd_font_test.h` and `humid1_epd_font_test.c` for interactive hardware legibility verification across every compiled font and icon strike.
- **Automated Verification & Proofs:** Hard mathematical gates (`PRE-GATE-01..07`, `GATE-01..06`), `1x`/`8x`/PSF visual proof sheets, and deterministic agent typography inspection tools (`tools/agent/tools/`).

---

## Quick Start

### Prerequisites
- **Python 3.12** managed via [`uv`](https://docs.astral.sh/uv/) (isolated in `.venv`)
- **Windows** (`.bat` / `.ps1`) or **Linux** (`.sh`) host
- For firmware compilation: **ESP-IDF** (or CMake `>= 3.16`) + **LVGL `>= 9.6.0`** (uses standard Python 3 only — zero third-party packages required on the firmware build host)

### 1. Provision the Isolated Python 3.12 Environment
```bash
# Linux / POSIX
./scripts/setup_venv.sh

# Windows
scripts\setup_venv.bat
```

### 2. Generate Font Assets from Golden Masters
```bash
# Linux / POSIX (optional: pass --ppem 14,16,24 for a subset)
./scripts/01_generate_fonts.sh

# Windows
scripts\01_generate_fonts.bat
```

### 3. Run Verification Gates & Visual Proof Sheets
```bash
# Linux / POSIX
./scripts/02_run_audits.sh

# Windows
scripts\02_run_audits.bat
```
Audit ledgers are written to `build/proofs/AUDIT.md` and `build/proofs/audit_report.json`, and flat contact sheets are collected in `build/proofs/all_full_sheets/`.

### 4. Pack the Firmware Distribution Archive
```bash
# Linux / POSIX (default: Strike Vault + pre-generated LVGL .c/.h + CMake + Test API + Licenses)
./scripts/03_pack_dist.sh

# Windows
scripts\03_pack_dist.bat
```
Use `--dist-mode vault` for a Strike-Vault-only package or `--dist-mode c_arrays` for pre-generated `.c`/`.h` pairs only. Supplemental `.bdf`/`.afm` and visual debug `.pbm`/`.bpm` files are strictly excluded from all distributions.

---

## ESP-IDF / LVGL `>= 9.6.0` Firmware Integration

Drop the unpacked distribution folder into your ESP-IDF project's `components/epd_fonts/` directory. `CMakeLists.txt` automatically registers the component and invokes `tools/humid1_cmake_font_builder.py` (or compiles pre-generated `fonts/*.c` when `-DEPD_FONT_USE_PREGENERATED=ON` is set):

```c
#include "humid1_fonts.h"          // Declares all compiled lv_font_t strikes + HUMID1_DEFAULT_FONT
#include "humid1_epd_font_test.h"  // On-device interactive LVGL >= 9.6.0 font test API

void app_show_font_test(lv_event_cb_t input_cb) {
    // Render page 0 of the interactive on-device font & icon test suite
    humid1_epd_font_test_render_page(0, input_cb);
}
```

For full CMake, `CONFIG_LV_FONT_CUSTOM_INCLUDE="h1os_fonts.h"`, and hardware scheme details, see [`docs/HOW_TO_GUIDE.md`](docs/HOW_TO_GUIDE.md).

---

## Repository Structure

```text
epd-font/
├── config/                  # Declarative TOML/YAML/JSON pipeline & firmware configs
│   ├── project.toml         # Master metrics, stem schedule, preconditioner & CP-SAT params
│   ├── recipe.yaml          # 5-stage pipeline manifest
│   ├── donors.yaml          # Curated Unicode block scope & donor metadata
│   ├── icons.yaml           # PUA icon suite definitions
│   ├── proofs.yaml          # Specimen strings & EPD optical PSF parameters
│   ├── unicode_scope.json   # Curated academic math exclusion scope
│   ├── h1os_epd_v3.scheme.json  # Default H1OS v3 firmware distribution scheme
│   └── sizes/ppem_*.yaml    # Per-PPEM DesignSpace 5.1 axis coordinates (14–40 px)
├── designspaces/            # Generated DesignSpace 5.1 XML definitions
├── docs/                    # How-to guide, maintainer spec, latest test results & templates
├── masters/                 # Canonical UFO 3 golden masters & SPDX upstream licenses
├── runner/                  # Core Python v3 compiler, preconditioner, MSDF, CP-SAT, gates & packager
├── scripts/                 # Cross-platform runnable .bat / .sh / .ps1 workflow launchers
├── tests/                   # Pytest unit & end-to-end verification suite
├── tools/
│   ├── agent/               # Zero-dependency typography, BDF/PBM & icon inspection tools
│   └── fw/                  # Zero-dependency ESP-IDF/CMake emitter & LVGL test harness
├── esp32s3-N8R8-hw_scheme.json  # Reference ESP32-S3 + Waveshare 1.54" V2 hardware profile
└── generic_hw.json          # Generic 32-bit MCU reference hardware profile
```

---

## Documentation

- **[How-To Guide (`docs/HOW_TO_GUIDE.md`)](docs/HOW_TO_GUIDE.md):** End-to-end build, audit, distribution packaging, ESP-IDF/CMake integration, and agent tool usage.
- **[Maintainer Specification (`docs/MAINTAINER_SPEC.md`)](docs/MAINTAINER_SPEC.md):** Golden master invariants, mathematical gate contracts, Strike Vault schema, LVGL `>= 9.6.0` ABI rules, and release checklist.
- **[Latest Test Results (`docs/ERR-EPD-FONT-001_Issues_Report.md`)](docs/ERR-EPD-FONT-001_Issues_Report.md):** Most recent 108-strike verification ledger (`3,968 / 3,968` `PRE-GATE-01..07` 100% pass; `63,880 / 63,936` = `99.91%` overall pass).
- **[Agent Engineering Spec (`AGENTS.md`)](AGENTS.md):** Always-active engineering invariants and nomenclature standards.
- **[Runnable Scripts (`scripts/README.md`)](scripts/README.md):** Quick reference for all `.bat`, `.sh`, and `.ps1` entry points.

---

## Font & Icon License Compliance

The `epd-font` toolchain, build scripts, CMake modules, and generated LVGL C/H wrappers are licensed under the **[MIT License](LICENSE)** (`Copyright (c) 2026 HUMIDYNE-LABS`).

All upstream glyph and icon masters in `masters/` retain their original open-source licenses, which are preserved verbatim in [`masters/licenses/`](masters/licenses/) and automatically bundled into every packed firmware distribution (`dist/.../licenses/`):

| Master Family | Upstream Donor | License | License File |
| :--- | :--- | :--- | :--- |
| `masters/sans/` | Roboto Flex `v3.200` | SIL OFL-1.1 | [`OFL-RobotoFlex.txt`](masters/licenses/OFL-RobotoFlex.txt) |
| `masters/mono/` | Recursive Mono-Linear `v1.085` | SIL OFL-1.1 | [`OFL-Recursive.txt`](masters/licenses/OFL-Recursive.txt) |
| `masters/symbols/` | DejaVu `v2.37` & STIX Two `v2.13b171` | Bitstream Vera / SIL OFL-1.1 | [`LICENSE-DejaVu.txt`](masters/licenses/LICENSE-DejaVu.txt), [`OFL-STIXTwo.txt`](masters/licenses/OFL-STIXTwo.txt) |
| `masters/terminus/` | Terminus Font `v4.49.1` | SIL OFL-1.1 | [`OFL-Terminus.txt`](masters/licenses/OFL-Terminus.txt) |
| `masters/icons/` | Font Awesome 7 Free | CC-BY-4.0 / SIL OFL-1.1 | [`LICENSE-FontAwesome7.txt`](masters/licenses/LICENSE-FontAwesome7.txt) |
| `masters/icons/` | Lucide Icons | ISC License | [`LICENSE-Lucide.txt`](masters/licenses/LICENSE-Lucide.txt) |
| `masters/icons/` | Phosphor Icons | MIT License | [`LICENSE-Phosphor.txt`](masters/licenses/LICENSE-Phosphor.txt) |
| `masters/icons/` | Tabler Icons | MIT License | [`LICENSE-Tabler.txt`](masters/licenses/LICENSE-Tabler.txt) |

---

## Attribution & Acknowledgments

- **Author:** **[Humiditron](https://github.com/humiditron)** (*Humidyne Labs*) — creator, architect, and maintainer of `epd-font` and `H1OS`.
- **AI Engineering & Release Audit:** **Gemini** — architectural collaborator across the UFO 3 / MSDF / CP-SAT pipeline design, v3.0.0 repository sanity audit, code modularization, and public release documentation.
- **Special Thanks to the Antigravity Team:** Huge appreciation goes out to the **Antigravity team** for their phenomenal engineering, relentless polish, and rock-solid developer experience. Building, iterating, and refining a complex embedded typography pipeline across dozens of revisions would not have been nearly as fast, reliable, or enjoyable without all of their hard work.
