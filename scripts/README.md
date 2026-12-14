# Runnable Workflow Scripts (`scripts/`) — `epd-font` v3.0.0

All scripts execute strictly inside the repository's isolated Python 3.12 `.venv` (`PYTHONNOUSERSITE=1`) and are provided in paired Windows (`.bat`) and Linux/POSIX (`.sh`) formats.

## Core Release Workflows

| Windows | Linux / POSIX | Purpose |
| :--- | :--- | :--- |
| `scripts\setup_venv.bat` (`setup_venv.ps1`) | `./scripts/setup_venv.sh` | Provision the isolated Python 3.12 `.venv` via `uv` and install `requirements.txt`. |
| `scripts\01_generate_fonts.bat` | `./scripts/01_generate_fonts.sh` | Run `precondition` -> `designspaces` -> `build` to compile all strikes from `masters/` into `build/`. |
| `scripts\02_run_audits.bat` | `./scripts/02_run_audits.sh` | Run virgin `GATE-01..06` audits, render `1x`/`8x`/PSF proof sheets, and collect flat sheets via `collect_proof_sheets.py`. |
| `scripts\03_pack_dist.bat` | `./scripts/03_pack_dist.sh` | Package a clean ESP-IDF/CMake firmware distribution into `dist/` (Strike Vault and/or LVGL `.c`/`.h` + test harness + CMake + licenses; strictly excludes `.bdf`/`.afm`/`.pbm`/`.bpm`). |
| `scripts\epd_font.bat` (`epd_font.ps1`) | `./scripts/epd_font.sh` | Direct CLI wrapper forwarding any subcommand and flags to `runner/epd_font_cli.py`. |

## Examples

```bash
# 1. Provision Python 3.12 environment
./scripts/setup_venv.sh

# 2. Generate all font assets (or pass a subset, e.g. --ppem 14,16,24)
./scripts/01_generate_fonts.sh --ppem 14,16,24

# 3. Run verification gates and proof sheets
./scripts/02_run_audits.sh --ppem 14,16,24

# 4. Pack firmware distribution (default: vault + pre-generated LVGL C/H)
./scripts/03_pack_dist.sh
# Or vault-only / C-arrays-only:
./scripts/03_pack_dist.sh --dist-mode vault
./scripts/03_pack_dist.sh --dist-mode c_arrays
```
