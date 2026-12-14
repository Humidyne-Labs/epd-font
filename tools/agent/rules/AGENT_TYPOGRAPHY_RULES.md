# Humidyne Labs / Humiditron `epd-font` v4.0.0 — Agent Typography & Iconography Rules

1. **Zero Guessing of Pixel Metrics**:
   - NEVER guess character advance widths, bounding boxes, line heights, or string pixel widths.
   - ALWAYS query via `embedded-ops` MCP tools (`epd_char_info`, `epd_string_budget`, `epd_audit_screens`) or `tools/agent/tools/char_info.py` / `string_info.py` against the Strike Vault (`build/dist/humid1_epd_vault.json.gz` or `dist/*/humid1_epd_vault.json.gz`) or CSV manifests (`build/metrics/char_widths_*.csv`).
2. **Zero Guessing of Icon Codepoints or UTF-8 Bytes**:
   - NEVER fabricate Private Use Area (`0xE000..0x102BB`) hex values or UTF-8 byte sequences.
   - ALWAYS look up exact icon names and C UTF-8 literals via `epd_icon_search` or `tools/agent/tools/icon_search.py --query <keyword>` (backed by `docs/ICON_MANIFEST.md` and `build/metadata/unified_icon_names.json`).
3. **Strict `build/` and `dist/` Isolation & Source-Over-Pipeline**:
   - All generated `.c`/`.h`, Strike Vaults, supplemental `.bdf`, debug `.pbm`, and $4\times$ proof PNGs MUST reside inside git-ignored `build/` or `dist/`.
   - Never apply ad-hoc post-solve pixel patches in `runner/`; verified tile repairs belong in `config/tile_overrides.yaml` via `ZeroTrustGatekeeper` (`tools/decision_agents.py`).
4. **Tile-Grammar Scale & Tier Floors (`SPEC-EPD-TILE-001` v2.0)**:
   - Respect `1x` (`10 px` cap), `1.5x` (`15 px` cap via `TILE_LUT_3X3`), and `2x` (`20 px` cap) scales, Tiered Constraint Profiles (`A`, `B`, `C`), and Tier 1 (`<= 192 KB`) / Tier 2 icon flash ROM partitioning (`config/icon_tiers.yaml`).
