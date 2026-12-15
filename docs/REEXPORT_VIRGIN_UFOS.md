# Matt, Here's How to Re-Export Virgin Upstream TTF/OTF Fonts to `.ufoz`

If you want 100% untouched upstream geometry (no `v3.0` preconditioning edits), re-export directly from the virgin upstream `.ttf`/`.otf` files using the repo's built-in `extract_ttfont_to_ufo()` helper in [ufo_utils.py](file:///c:/Users/Matt/Documents/GitHub/epd-font/runner/ufo_utils.py). That automatically handles quadratic-to-cubic curve conversion (`ExactQu2CuSegmentPen`), AGL glyph naming, component flattening, and `fontinfo.plist` metrics.

---

## 1. Upstream Donor Sources & Target `.ufoz` Paths

| Role | Virgin Upstream Font | Target Output Path | Notes |
| :--- | :--- | :--- | :--- |
| **Sans (Normal)** | `Roboto Flex` (variable TTF, `wght=400, wdth=100, opsz=14`) | `masters/sans/EPDSans-Upright-Default.ufoz` | Primary donor for ASCII & Latin-1 |
| **Sans (Bold)** | `Roboto Flex` (`wght=700, wdth=100, opsz=14`) | `masters/sans/EPDSans-Upright-Bold.ufoz` | Optional (hybrid engine also synthesizes bold from Default) |
| **Mono (Normal)** | `Recursive Mono` (variable/static TTF) | `masters/mono/EPDMono-Upright-B.ufoz` | Fixed `mono_width=600`, `is_mono=True` |
| **Symbols / Greek / Math** | `DejaVu Sans` (`DejaVuSans.ttf`) + `STIX Two Math` (`STIXTwoMath-Regular.otf`) | `masters/symbols/Symbols-Regular.ufoz` | Extract `DejaVu Sans` first, then merge missing math/Greek glyphs from `STIX Two Math` |

The exact 592-codepoint target list is saved in [CHARSET_592.txt](file:///c:/Users/Matt/Documents/GitHub/epd-font/docs/CHARSET_592.txt).

---

## 2. Re-Export `EPDSans-Upright-Default.ufoz` from a Virgin TTF

Run this from the repo root (adjust the path to your downloaded `RobotoFlex.ttf`):

```powershell
$env:PYTHONNOUSERSITE='1'
.\.venv\Scripts\python.exe -c "
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.ufoLib import UFOFileStructure
from runner.config import load_config
from runner.ufo_utils import extract_ttfont_to_ufo

cfg = load_config(Path('.'))
cps = cfg.active_non_icon_codepoints()

tt = TTFont('path/to/RobotoFlex-VariableFont.ttf')
# Instantiate upright default axis values (skip this line for static TTF/OTF files)
tt = instantiateVariableFont(tt, {'wght': 400, 'wdth': 100, 'opsz': 14})

ufo = extract_ttfont_to_ufo(tt, 'EPDSans', 'Regular', cps, target_upm=1000)
ufo.info.capHeight = 711
ufo.info.xHeight = 528
ufo.info.ascender = 780
ufo.info.descender = -220

ufo.save(
    'masters/sans/EPDSans-Upright-Default.ufoz',
    formatVersion=3,
    structure=UFOFileStructure.ZIP,
    overwrite=True,
    validate=True,
)
print('Exported glyphs:', len(ufo))
"
```

---

## 3. Re-Export & Merge `Symbols-Regular.ufoz` (`DejaVu Sans` + `STIX Two Math`)

Extract `DejaVuSans.ttf` first, then add any missing manifest codepoints from `STIXTwoMath-Regular.otf`:

```powershell
$env:PYTHONNOUSERSITE='1'
.\.venv\Scripts\python.exe -c "
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOFileStructure
from runner.config import load_config
from runner.ufo_utils import build_unicode_index, extract_ttfont_to_ufo

cfg = load_config(Path('.'))
cps = cfg.active_non_icon_codepoints()

ufo_main = extract_ttfont_to_ufo(TTFont('path/to/DejaVuSans.ttf'), 'Symbols', 'Regular', cps, target_upm=1000)
have = set(build_unicode_index(ufo_main).keys())
missing = [cp for cp in cps if cp not in have]

if missing:
    ufo_stix = extract_ttfont_to_ufo(TTFont('path/to/STIXTwoMath-Regular.otf'), 'Symbols', 'Regular', missing, target_upm=1000)
    for gname in ufo_stix.keys():
        if gname != '.notdef' and gname not in ufo_main:
            ufo_main.addGlyph(ufo_stix[gname])

ufo_main.info.capHeight = 711
ufo_main.info.xHeight = 528
ufo_main.info.ascender = 780
ufo_main.info.descender = -220
ufo_main.save(
    'masters/symbols/Symbols-Regular.ufoz',
    formatVersion=3,
    structure=UFOFileStructure.ZIP,
    overwrite=True,
    validate=True,
)
print('Symbols-Regular glyphs:', len(ufo_main))
"
```

---

## 4. Verify After Re-Exporting

Once the new `.ufoz` masters are in `masters/`, run the linter and proof suite:

```powershell
$env:PYTHONNOUSERSITE='1'
.\.venv\Scripts\python.exe tools/pack_ufos.py
.\.venv\Scripts\python.exe -m pytest tests/test_binpack_engine.py -q
.\.venv\Scripts\python.exe tools/binpack_12_32_proof.py
.\.venv\Scripts\python.exe tools/audit_full_manifest.py
```
