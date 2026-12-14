# `epd-font` v4.0.0 — How-To Guide (`SPEC-EPD-TILE-001` v2.0)

## 1. Environment Setup (Python 3.12 `.venv`)
```powershell
scripts\setup_venv.bat
scripts\epd_font.bat --check-env
```
*(On Linux: `./scripts/setup_venv.sh` and `./scripts/epd_font.sh --check-env`.)*

## 2. Building & Auditing Strikes
```powershell
# Targeted fast pass (example: 1x & 1.5x sans normal/bold for ASCII telemetry)
scripts\epd_font.bat build --scales 1x,1.5x --modifiers sans --styles normal,bold --codepoints 0x30,0x31,0x38,0x41,0x4F

# Full audit + 4x proof PNGs
scripts\02_run_audits.bat --scales 1x --modifiers sans --styles normal

# Package clean ESP-IDF/CMake distribution in dist/
scripts\03_pack_dist.bat
```

## 3. Querying Metrics & Icons
```powershell
$env:PYTHONNOUSERSITE='1'
.\.venv\Scripts\python.exe tools\agent\tools\icon_search.py --query battery --limit 5
.\.venv\Scripts\python.exe tools\agent\tools\char_info.py --strike humid1_font_epd_sans_normal_10 --char A
.\.venv\Scripts\python.exe tools\agent\tools\string_info.py --strike humid1_font_epd_sans_normal_10 --text "23.5 C"
```
