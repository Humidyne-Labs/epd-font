# `scripts/` — `epd-font` v4.1.0 Cross-Platform Launchers

All scripts enforce Python 3.12 `.venv` isolation (`PYTHONNOUSERSITE=1`):

- `setup_venv.{bat,sh,ps1}` — Create and populate `.venv` from `requirements.txt`.
- `epd_font.{bat,sh,ps1}` — Stateless wrapper around `runner/epd_font_cli.py`.
- `01_generate_fonts.{bat,sh}` — Run `epd_font_cli.py build` (`SPEC-EPD-TILE-001` v2.0).
- `02_run_audits.{bat,sh}` — Run `epd_font_cli.py proofs` (topology gate + $4\times$ side-by-side proofs).
- `03_pack_dist.{bat,sh}` — Run `epd_font_cli.py pack` (stage `dist/epd-font_v4.1.0_distro/`).
