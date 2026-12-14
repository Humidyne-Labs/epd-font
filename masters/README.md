# `masters/` — Self-Contained Golden UFO 3 Glyph & Icon Master Tree

This directory holds all normalized, plain-text, Git-diffable **UFO 3** masters and upstream **SPDX licenses** required to compile every `epd-font` v3.0.0 strike directly from UFO sources without reading `.ttf`, `.otf`, or `.bdf` files during compilation.

## Directory Layout

| Directory | Contents | Source Donor & License |
| :--- | :--- | :--- |
| `sans/` | 22 orthogonal UFO 3 masters (`11` Upright + `11` Italic, `UPM=1000`, cubic Bézier) spanning `wght`, `wdth`, `opsz`, `XTRA`, `YOPQ`, `XOPQ` | **Roboto Flex** `v3.200` (`SIL OFL-1.1`) |
| `mono/` | 6 orthogonal UFO 3 masters (`3` Upright + `3` Italic, `UPM=1000`, cubic Bézier, `width=600`) | **Recursive Mono-Linear** `v1.085` (`SIL OFL-1.1`) |
| `symbols/` | 8 harmonized UFO 3 symbol masters (Greek, Superscripts/Subscripts, Units, Arrows, Math `U+2200–U+22FF`, Technical) | **DejaVu** `v2.37` (`Bitstream Vera`) + **STIX Two** `v2.13b171` (`SIL OFL-1.1`) |
| `terminus/` | 20 UFO 3 pixel-contour bitmap masters (`ter-u{12..32}{n,b,v}.ufo`, `64` units/px) | **Terminus Font** `v4.49.1` (`SIL OFL-1.1`) |
| `icons/` | 8 canonical 1000-UPM cubic UFO 3 PUA icon masters (`icon_{fa7,lucide,phosphor,tabler}_*.ufo`) | `CC-BY-4.0`, `OFL-1.1`, `ISC`, `MIT` |
| `licenses/` | Complete verbatim upstream license files for all bundled donors | See individual files in `licenses/` |
