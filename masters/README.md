# `masters/` — Native Font Masters & SPDX License Archive

In `epd-font` v5.0.0, `masters/` holds the native bitmap and icon source fonts consumed by `epd_v5/bitmap_source.py` along with the upstream SPDX license texts bundled into `dist/h1os_epd_v5/licenses/` by `epd_v5/pack.py`:

- `terminus/ter-u12b.bdf` — Native Terminus 12 px Bold BDF bitmap master (parsed bit-exact with zero resampling).
- `icons/fa7_solid.otf` — Font Awesome 7 Solid master (53 core Tier-1 UI icons configured in `config/icons_tier1.json`).
- `icons/lucide.ttf` — Lucide Regular master (37 core Tier-1 UI icons configured in `config/icons_tier1.json`).
- `licenses/` — Upstream SPDX license texts copied into every compiled font pack:
  - `OFL-Iosevka.txt`
  - `OFL-Terminus.txt`
  - `LICENSE-FontAwesome7.txt`
  - `LICENSE-Lucide.txt`
