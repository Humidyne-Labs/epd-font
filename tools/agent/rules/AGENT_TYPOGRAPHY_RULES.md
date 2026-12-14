# Humidyne Labs / Humiditron `epd-font` v3.0.0 — Agent Typography & Iconography Rules

1. **Zero Guessing of Pixel Metrics**:
   - NEVER guess character advance widths, bounding boxes, line heights, or string pixel widths.
   - ALWAYS query via `embedded-ops` MCP tools (`epd_char_info`, `epd_string_budget`, `epd_audit_screens`) or `python3 tools/agent/tools/char_info.py` / `string_info.py` against the Strike Vault (`build/dist/humid1_epd_vault.json.gz` or `dist/*/humid1_epd_vault.json.gz`) or CSV manifests (`build/metrics/char_widths_*.csv`).
2. **Zero Guessing of Icon Codepoints or UTF-8 Bytes**:
   - NEVER fabricate Private Use Area (`0xE000..0xF8FF`) hex values or UTF-8 byte sequences.
   - ALWAYS look up exact icon names and C UTF-8 literals via `epd_icon_search` or `python3 tools/agent/tools/icon_search.py --query <keyword>`.
3. **Strict `build/` and `dist/` Isolation & Source-Over-Pipeline**:
   - All generated `.c`/`.h`, Strike Vaults, supplemental `.bdf`/`.afm`, debug `.pbm`/`.bpm`, and proof PNGs MUST reside inside git-ignored `build/` or `dist/`.
   - Never apply ad-hoc post-solve pixel patches; fix outline defects in `masters/` UFO 3 `.glif` files or general mathematical invariants in `runner/`.
4. **Sub-Family Pixel Size Floors**:
   - Respect minimum 1-bpp EPD legibility floors: `sans` / `condensed` / `mono` `>= 14 px`, `terminus` `>= 12 px` (`12–40 px`), `icon_*` `>= 14 px`.
