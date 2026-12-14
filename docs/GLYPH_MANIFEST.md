# `epd-font` v3.0.0 — Non-Icon Glyph Manifest

- **Specification:** `SPEC-EPD-FONT-OPT-002` (v3.0.0)
- **Scope:** 128 compiled non-icon strikes across 14 family/style variants (592 unique codepoints; icon fonts excluded)
- **Source:** `build/dist/humid1_epd_vault.json.gz`, `config/project.toml`, `config/donors.yaml`, `config/unicode_scope.json`

---

## 1. Non-Icon Family & Strike Matrix

| Family | Styles | Sizes (px) | Strikes | Glyphs / Strike | Primary Donor Base |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `humid1_font_epd_sans_*` | `normal`, `italic`, `bold`, `bold-italic` | 14, 16, 18, 20, 24, 28, 32, 36, 40 | 36 | 592 | Roboto Flex + DejaVu / STIX Two |
| `humid1_font_epd_condensed_*` | `normal`, `italic`, `bold`, `bold-italic` | 14, 16, 18, 20, 24, 28, 32, 36, 40 | 36 | 592 | Roboto Flex (Condensed) + DejaVu / STIX Two |
| `humid1_font_epd_mono_*` | `normal`, `italic`, `bold`, `bold-italic` | 14, 16, 18, 20, 24, 28, 32, 36, 40 | 36 | 592 | Recursive Mono + DejaVu / STIX Two |
| `humid1_font_terminus_*` | `normal`, `bold` | 12, 14, 16, 18, 20, 24, 28, 32, 36, 40 | 20 | 370 | Terminus (native pixel-contour masters) |
| **Total (Non-Icon)** | **14 variants** | **12–40 px** | **128** | **592 unique** | Terminus is a strict 370-glyph subset |

---

## 2. Unicode Block Summary

| Unicode Block | Included Ranges | Vector (`sans`/`condensed`/`mono`) | `terminus` | Donor Priority |
| :--- | :--- | :---: | :---: | :--- |
| **Basic Latin (ASCII)** (`U+0000–U+007F`) | `U+0020–U+007E` | 95 | 95 | `base -> dejavu -> stix_two` |
| **Latin-1 Supplement** (`U+0080–U+00FF`) | `U+00A0–U+00FF` | 96 | 96 | `base -> dejavu -> stix_two` |
| **Greek and Coptic** (`U+0370–U+03FF`) | `U+0384–U+038A`, `U+038C`, `U+038E–U+03A1`, `U+03A3–U+03CE`, `U+03D1`, `U+03D5–U+03D6`, `U+03F1`, `U+03F5` | 77 | 76 | `dejavu -> stix_two -> base` |
| **Phonetic Extensions** (`U+1D00–U+1D7F`) | `U+1D62–U+1D65` | 4 | 0 | `dejavu -> stix_two` |
| **Superscripts and Subscripts** (`U+2070–U+209F`) | `U+2070–U+2071`, `U+2074–U+208E`, `U+2090–U+209C` | 42 | 39 | `dejavu -> stix_two` |
| **Letterlike Symbols** (`U+2100–U+214F`) | `U+2103`, `U+2109`, `U+210F`, `U+2113`, `U+2115`, `U+211D`, `U+2124`, `U+2126`, `U+212B` | 9 | 5 | `dejavu -> stix_two` |
| **Arrows** (`U+2190–U+21FF`) | `U+2190–U+2199`, `U+21D0–U+21D5` | 16 | 12 | `dejavu -> stix_two` |
| **Mathematical Operators** (`U+2200–U+22FF`) | `U+2200–U+222C`, `U+2234–U+2277`, `U+227A–U+2299`, `U+229C–U+22A9`, `U+22AB–U+22FF` | 244 | 40 | `dejavu -> stix_two` |
| **Miscellaneous Technical** (`U+2300–U+23FF`) | `U+2300`, `U+2308–U+230B`, `U+2329–U+232A` | 7 | 5 | `dejavu -> stix_two` |
| **Misc Mathematical Symbols-A** (`U+27C0–U+27EF`) | `U+27E8–U+27E9` | 2 | 2 | `dejavu -> stix_two` |
| **Total** | | **592** | **370** | |

### Explicitly Excluded Codepoints (`SPEC-EPD-FONT-REM-003`)

12 multi-loop academic math operators are excluded from `U+2200–U+22FF` via `config/unicode_scope.json`:

- `U+222D–U+2233` (∭ ∮ ∯ ∰ ∱ ∲ ∳)
- `U+2278–U+2279` (≸ ≹)
- `U+229A–U+229B` (⊚ ⊛)
- `U+22AA` (⊪)

---

## 3. Complete 592-Glyph Reference Tables

### Basic Latin (ASCII) (`U+0000–U+007F`) — 95 glyphs (95 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+0020` | `SPACE` | SPACE | Yes | Yes |
| `U+0021` | ! | EXCLAMATION MARK | Yes | Yes |
| `U+0022` | " | QUOTATION MARK | Yes | Yes |
| `U+0023` | # | NUMBER SIGN | Yes | Yes |
| `U+0024` | $ | DOLLAR SIGN | Yes | Yes |
| `U+0025` | % | PERCENT SIGN | Yes | Yes |
| `U+0026` | & | AMPERSAND | Yes | Yes |
| `U+0027` | ' | APOSTROPHE | Yes | Yes |
| `U+0028` | ( | LEFT PARENTHESIS | Yes | Yes |
| `U+0029` | ) | RIGHT PARENTHESIS | Yes | Yes |
| `U+002A` | * | ASTERISK | Yes | Yes |
| `U+002B` | + | PLUS SIGN | Yes | Yes |
| `U+002C` | , | COMMA | Yes | Yes |
| `U+002D` | - | HYPHEN-MINUS | Yes | Yes |
| `U+002E` | . | FULL STOP | Yes | Yes |
| `U+002F` | / | SOLIDUS | Yes | Yes |
| `U+0030` | 0 | DIGIT ZERO | Yes | Yes |
| `U+0031` | 1 | DIGIT ONE | Yes | Yes |
| `U+0032` | 2 | DIGIT TWO | Yes | Yes |
| `U+0033` | 3 | DIGIT THREE | Yes | Yes |
| `U+0034` | 4 | DIGIT FOUR | Yes | Yes |
| `U+0035` | 5 | DIGIT FIVE | Yes | Yes |
| `U+0036` | 6 | DIGIT SIX | Yes | Yes |
| `U+0037` | 7 | DIGIT SEVEN | Yes | Yes |
| `U+0038` | 8 | DIGIT EIGHT | Yes | Yes |
| `U+0039` | 9 | DIGIT NINE | Yes | Yes |
| `U+003A` | : | COLON | Yes | Yes |
| `U+003B` | ; | SEMICOLON | Yes | Yes |
| `U+003C` | < | LESS-THAN SIGN | Yes | Yes |
| `U+003D` | = | EQUALS SIGN | Yes | Yes |
| `U+003E` | > | GREATER-THAN SIGN | Yes | Yes |
| `U+003F` | ? | QUESTION MARK | Yes | Yes |
| `U+0040` | @ | COMMERCIAL AT | Yes | Yes |
| `U+0041` | A | LATIN CAPITAL LETTER A | Yes | Yes |
| `U+0042` | B | LATIN CAPITAL LETTER B | Yes | Yes |
| `U+0043` | C | LATIN CAPITAL LETTER C | Yes | Yes |
| `U+0044` | D | LATIN CAPITAL LETTER D | Yes | Yes |
| `U+0045` | E | LATIN CAPITAL LETTER E | Yes | Yes |
| `U+0046` | F | LATIN CAPITAL LETTER F | Yes | Yes |
| `U+0047` | G | LATIN CAPITAL LETTER G | Yes | Yes |
| `U+0048` | H | LATIN CAPITAL LETTER H | Yes | Yes |
| `U+0049` | I | LATIN CAPITAL LETTER I | Yes | Yes |
| `U+004A` | J | LATIN CAPITAL LETTER J | Yes | Yes |
| `U+004B` | K | LATIN CAPITAL LETTER K | Yes | Yes |
| `U+004C` | L | LATIN CAPITAL LETTER L | Yes | Yes |
| `U+004D` | M | LATIN CAPITAL LETTER M | Yes | Yes |
| `U+004E` | N | LATIN CAPITAL LETTER N | Yes | Yes |
| `U+004F` | O | LATIN CAPITAL LETTER O | Yes | Yes |
| `U+0050` | P | LATIN CAPITAL LETTER P | Yes | Yes |
| `U+0051` | Q | LATIN CAPITAL LETTER Q | Yes | Yes |
| `U+0052` | R | LATIN CAPITAL LETTER R | Yes | Yes |
| `U+0053` | S | LATIN CAPITAL LETTER S | Yes | Yes |
| `U+0054` | T | LATIN CAPITAL LETTER T | Yes | Yes |
| `U+0055` | U | LATIN CAPITAL LETTER U | Yes | Yes |
| `U+0056` | V | LATIN CAPITAL LETTER V | Yes | Yes |
| `U+0057` | W | LATIN CAPITAL LETTER W | Yes | Yes |
| `U+0058` | X | LATIN CAPITAL LETTER X | Yes | Yes |
| `U+0059` | Y | LATIN CAPITAL LETTER Y | Yes | Yes |
| `U+005A` | Z | LATIN CAPITAL LETTER Z | Yes | Yes |
| `U+005B` | [ | LEFT SQUARE BRACKET | Yes | Yes |
| `U+005C` | `\` | REVERSE SOLIDUS | Yes | Yes |
| `U+005D` | ] | RIGHT SQUARE BRACKET | Yes | Yes |
| `U+005E` | ^ | CIRCUMFLEX ACCENT | Yes | Yes |
| `U+005F` | _ | LOW LINE | Yes | Yes |
| `U+0060` | `` ` `` | GRAVE ACCENT | Yes | Yes |
| `U+0061` | a | LATIN SMALL LETTER A | Yes | Yes |
| `U+0062` | b | LATIN SMALL LETTER B | Yes | Yes |
| `U+0063` | c | LATIN SMALL LETTER C | Yes | Yes |
| `U+0064` | d | LATIN SMALL LETTER D | Yes | Yes |
| `U+0065` | e | LATIN SMALL LETTER E | Yes | Yes |
| `U+0066` | f | LATIN SMALL LETTER F | Yes | Yes |
| `U+0067` | g | LATIN SMALL LETTER G | Yes | Yes |
| `U+0068` | h | LATIN SMALL LETTER H | Yes | Yes |
| `U+0069` | i | LATIN SMALL LETTER I | Yes | Yes |
| `U+006A` | j | LATIN SMALL LETTER J | Yes | Yes |
| `U+006B` | k | LATIN SMALL LETTER K | Yes | Yes |
| `U+006C` | l | LATIN SMALL LETTER L | Yes | Yes |
| `U+006D` | m | LATIN SMALL LETTER M | Yes | Yes |
| `U+006E` | n | LATIN SMALL LETTER N | Yes | Yes |
| `U+006F` | o | LATIN SMALL LETTER O | Yes | Yes |
| `U+0070` | p | LATIN SMALL LETTER P | Yes | Yes |
| `U+0071` | q | LATIN SMALL LETTER Q | Yes | Yes |
| `U+0072` | r | LATIN SMALL LETTER R | Yes | Yes |
| `U+0073` | s | LATIN SMALL LETTER S | Yes | Yes |
| `U+0074` | t | LATIN SMALL LETTER T | Yes | Yes |
| `U+0075` | u | LATIN SMALL LETTER U | Yes | Yes |
| `U+0076` | v | LATIN SMALL LETTER V | Yes | Yes |
| `U+0077` | w | LATIN SMALL LETTER W | Yes | Yes |
| `U+0078` | x | LATIN SMALL LETTER X | Yes | Yes |
| `U+0079` | y | LATIN SMALL LETTER Y | Yes | Yes |
| `U+007A` | z | LATIN SMALL LETTER Z | Yes | Yes |
| `U+007B` | { | LEFT CURLY BRACKET | Yes | Yes |
| `U+007C` | \| | VERTICAL LINE | Yes | Yes |
| `U+007D` | } | RIGHT CURLY BRACKET | Yes | Yes |
| `U+007E` | ~ | TILDE | Yes | Yes |

### Latin-1 Supplement (`U+0080–U+00FF`) — 96 glyphs (96 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+00A0` | `NBSP` | NO-BREAK SPACE | Yes | Yes |
| `U+00A1` | ¡ | INVERTED EXCLAMATION MARK | Yes | Yes |
| `U+00A2` | ¢ | CENT SIGN | Yes | Yes |
| `U+00A3` | £ | POUND SIGN | Yes | Yes |
| `U+00A4` | ¤ | CURRENCY SIGN | Yes | Yes |
| `U+00A5` | ¥ | YEN SIGN | Yes | Yes |
| `U+00A6` | ¦ | BROKEN BAR | Yes | Yes |
| `U+00A7` | § | SECTION SIGN | Yes | Yes |
| `U+00A8` | ¨ | DIAERESIS | Yes | Yes |
| `U+00A9` | © | COPYRIGHT SIGN | Yes | Yes |
| `U+00AA` | ª | FEMININE ORDINAL INDICATOR | Yes | Yes |
| `U+00AB` | « | LEFT-POINTING DOUBLE ANGLE QUOTATION MARK | Yes | Yes |
| `U+00AC` | ¬ | NOT SIGN | Yes | Yes |
| `U+00AD` | `SHY` | SOFT HYPHEN | Yes | Yes |
| `U+00AE` | ® | REGISTERED SIGN | Yes | Yes |
| `U+00AF` | ¯ | MACRON | Yes | Yes |
| `U+00B0` | ° | DEGREE SIGN | Yes | Yes |
| `U+00B1` | ± | PLUS-MINUS SIGN | Yes | Yes |
| `U+00B2` | ² | SUPERSCRIPT TWO | Yes | Yes |
| `U+00B3` | ³ | SUPERSCRIPT THREE | Yes | Yes |
| `U+00B4` | ´ | ACUTE ACCENT | Yes | Yes |
| `U+00B5` | µ | MICRO SIGN | Yes | Yes |
| `U+00B6` | ¶ | PILCROW SIGN | Yes | Yes |
| `U+00B7` | · | MIDDLE DOT | Yes | Yes |
| `U+00B8` | ¸ | CEDILLA | Yes | Yes |
| `U+00B9` | ¹ | SUPERSCRIPT ONE | Yes | Yes |
| `U+00BA` | º | MASCULINE ORDINAL INDICATOR | Yes | Yes |
| `U+00BB` | » | RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK | Yes | Yes |
| `U+00BC` | ¼ | VULGAR FRACTION ONE QUARTER | Yes | Yes |
| `U+00BD` | ½ | VULGAR FRACTION ONE HALF | Yes | Yes |
| `U+00BE` | ¾ | VULGAR FRACTION THREE QUARTERS | Yes | Yes |
| `U+00BF` | ¿ | INVERTED QUESTION MARK | Yes | Yes |
| `U+00C0` | À | LATIN CAPITAL LETTER A WITH GRAVE | Yes | Yes |
| `U+00C1` | Á | LATIN CAPITAL LETTER A WITH ACUTE | Yes | Yes |
| `U+00C2` | Â | LATIN CAPITAL LETTER A WITH CIRCUMFLEX | Yes | Yes |
| `U+00C3` | Ã | LATIN CAPITAL LETTER A WITH TILDE | Yes | Yes |
| `U+00C4` | Ä | LATIN CAPITAL LETTER A WITH DIAERESIS | Yes | Yes |
| `U+00C5` | Å | LATIN CAPITAL LETTER A WITH RING ABOVE | Yes | Yes |
| `U+00C6` | Æ | LATIN CAPITAL LETTER AE | Yes | Yes |
| `U+00C7` | Ç | LATIN CAPITAL LETTER C WITH CEDILLA | Yes | Yes |
| `U+00C8` | È | LATIN CAPITAL LETTER E WITH GRAVE | Yes | Yes |
| `U+00C9` | É | LATIN CAPITAL LETTER E WITH ACUTE | Yes | Yes |
| `U+00CA` | Ê | LATIN CAPITAL LETTER E WITH CIRCUMFLEX | Yes | Yes |
| `U+00CB` | Ë | LATIN CAPITAL LETTER E WITH DIAERESIS | Yes | Yes |
| `U+00CC` | Ì | LATIN CAPITAL LETTER I WITH GRAVE | Yes | Yes |
| `U+00CD` | Í | LATIN CAPITAL LETTER I WITH ACUTE | Yes | Yes |
| `U+00CE` | Î | LATIN CAPITAL LETTER I WITH CIRCUMFLEX | Yes | Yes |
| `U+00CF` | Ï | LATIN CAPITAL LETTER I WITH DIAERESIS | Yes | Yes |
| `U+00D0` | Ð | LATIN CAPITAL LETTER ETH | Yes | Yes |
| `U+00D1` | Ñ | LATIN CAPITAL LETTER N WITH TILDE | Yes | Yes |
| `U+00D2` | Ò | LATIN CAPITAL LETTER O WITH GRAVE | Yes | Yes |
| `U+00D3` | Ó | LATIN CAPITAL LETTER O WITH ACUTE | Yes | Yes |
| `U+00D4` | Ô | LATIN CAPITAL LETTER O WITH CIRCUMFLEX | Yes | Yes |
| `U+00D5` | Õ | LATIN CAPITAL LETTER O WITH TILDE | Yes | Yes |
| `U+00D6` | Ö | LATIN CAPITAL LETTER O WITH DIAERESIS | Yes | Yes |
| `U+00D7` | × | MULTIPLICATION SIGN | Yes | Yes |
| `U+00D8` | Ø | LATIN CAPITAL LETTER O WITH STROKE | Yes | Yes |
| `U+00D9` | Ù | LATIN CAPITAL LETTER U WITH GRAVE | Yes | Yes |
| `U+00DA` | Ú | LATIN CAPITAL LETTER U WITH ACUTE | Yes | Yes |
| `U+00DB` | Û | LATIN CAPITAL LETTER U WITH CIRCUMFLEX | Yes | Yes |
| `U+00DC` | Ü | LATIN CAPITAL LETTER U WITH DIAERESIS | Yes | Yes |
| `U+00DD` | Ý | LATIN CAPITAL LETTER Y WITH ACUTE | Yes | Yes |
| `U+00DE` | Þ | LATIN CAPITAL LETTER THORN | Yes | Yes |
| `U+00DF` | ß | LATIN SMALL LETTER SHARP S | Yes | Yes |
| `U+00E0` | à | LATIN SMALL LETTER A WITH GRAVE | Yes | Yes |
| `U+00E1` | á | LATIN SMALL LETTER A WITH ACUTE | Yes | Yes |
| `U+00E2` | â | LATIN SMALL LETTER A WITH CIRCUMFLEX | Yes | Yes |
| `U+00E3` | ã | LATIN SMALL LETTER A WITH TILDE | Yes | Yes |
| `U+00E4` | ä | LATIN SMALL LETTER A WITH DIAERESIS | Yes | Yes |
| `U+00E5` | å | LATIN SMALL LETTER A WITH RING ABOVE | Yes | Yes |
| `U+00E6` | æ | LATIN SMALL LETTER AE | Yes | Yes |
| `U+00E7` | ç | LATIN SMALL LETTER C WITH CEDILLA | Yes | Yes |
| `U+00E8` | è | LATIN SMALL LETTER E WITH GRAVE | Yes | Yes |
| `U+00E9` | é | LATIN SMALL LETTER E WITH ACUTE | Yes | Yes |
| `U+00EA` | ê | LATIN SMALL LETTER E WITH CIRCUMFLEX | Yes | Yes |
| `U+00EB` | ë | LATIN SMALL LETTER E WITH DIAERESIS | Yes | Yes |
| `U+00EC` | ì | LATIN SMALL LETTER I WITH GRAVE | Yes | Yes |
| `U+00ED` | í | LATIN SMALL LETTER I WITH ACUTE | Yes | Yes |
| `U+00EE` | î | LATIN SMALL LETTER I WITH CIRCUMFLEX | Yes | Yes |
| `U+00EF` | ï | LATIN SMALL LETTER I WITH DIAERESIS | Yes | Yes |
| `U+00F0` | ð | LATIN SMALL LETTER ETH | Yes | Yes |
| `U+00F1` | ñ | LATIN SMALL LETTER N WITH TILDE | Yes | Yes |
| `U+00F2` | ò | LATIN SMALL LETTER O WITH GRAVE | Yes | Yes |
| `U+00F3` | ó | LATIN SMALL LETTER O WITH ACUTE | Yes | Yes |
| `U+00F4` | ô | LATIN SMALL LETTER O WITH CIRCUMFLEX | Yes | Yes |
| `U+00F5` | õ | LATIN SMALL LETTER O WITH TILDE | Yes | Yes |
| `U+00F6` | ö | LATIN SMALL LETTER O WITH DIAERESIS | Yes | Yes |
| `U+00F7` | ÷ | DIVISION SIGN | Yes | Yes |
| `U+00F8` | ø | LATIN SMALL LETTER O WITH STROKE | Yes | Yes |
| `U+00F9` | ù | LATIN SMALL LETTER U WITH GRAVE | Yes | Yes |
| `U+00FA` | ú | LATIN SMALL LETTER U WITH ACUTE | Yes | Yes |
| `U+00FB` | û | LATIN SMALL LETTER U WITH CIRCUMFLEX | Yes | Yes |
| `U+00FC` | ü | LATIN SMALL LETTER U WITH DIAERESIS | Yes | Yes |
| `U+00FD` | ý | LATIN SMALL LETTER Y WITH ACUTE | Yes | Yes |
| `U+00FE` | þ | LATIN SMALL LETTER THORN | Yes | Yes |
| `U+00FF` | ÿ | LATIN SMALL LETTER Y WITH DIAERESIS | Yes | Yes |

### Greek and Coptic (`U+0370–U+03FF`) — 77 glyphs (76 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+0384` | ΄ | GREEK TONOS | Yes | Yes |
| `U+0385` | ΅ | GREEK DIALYTIKA TONOS | Yes | Yes |
| `U+0386` | Ά | GREEK CAPITAL LETTER ALPHA WITH TONOS | Yes | Yes |
| `U+0387` | · | GREEK ANO TELEIA | Yes | Yes |
| `U+0388` | Έ | GREEK CAPITAL LETTER EPSILON WITH TONOS | Yes | Yes |
| `U+0389` | Ή | GREEK CAPITAL LETTER ETA WITH TONOS | Yes | Yes |
| `U+038A` | Ί | GREEK CAPITAL LETTER IOTA WITH TONOS | Yes | Yes |
| `U+038C` | Ό | GREEK CAPITAL LETTER OMICRON WITH TONOS | Yes | Yes |
| `U+038E` | Ύ | GREEK CAPITAL LETTER UPSILON WITH TONOS | Yes | Yes |
| `U+038F` | Ώ | GREEK CAPITAL LETTER OMEGA WITH TONOS | Yes | Yes |
| `U+0390` | ΐ | GREEK SMALL LETTER IOTA WITH DIALYTIKA AND TONOS | Yes | Yes |
| `U+0391` | Α | GREEK CAPITAL LETTER ALPHA | Yes | Yes |
| `U+0392` | Β | GREEK CAPITAL LETTER BETA | Yes | Yes |
| `U+0393` | Γ | GREEK CAPITAL LETTER GAMMA | Yes | Yes |
| `U+0394` | Δ | GREEK CAPITAL LETTER DELTA | Yes | Yes |
| `U+0395` | Ε | GREEK CAPITAL LETTER EPSILON | Yes | Yes |
| `U+0396` | Ζ | GREEK CAPITAL LETTER ZETA | Yes | Yes |
| `U+0397` | Η | GREEK CAPITAL LETTER ETA | Yes | Yes |
| `U+0398` | Θ | GREEK CAPITAL LETTER THETA | Yes | Yes |
| `U+0399` | Ι | GREEK CAPITAL LETTER IOTA | Yes | Yes |
| `U+039A` | Κ | GREEK CAPITAL LETTER KAPPA | Yes | Yes |
| `U+039B` | Λ | GREEK CAPITAL LETTER LAMDA | Yes | Yes |
| `U+039C` | Μ | GREEK CAPITAL LETTER MU | Yes | Yes |
| `U+039D` | Ν | GREEK CAPITAL LETTER NU | Yes | Yes |
| `U+039E` | Ξ | GREEK CAPITAL LETTER XI | Yes | Yes |
| `U+039F` | Ο | GREEK CAPITAL LETTER OMICRON | Yes | Yes |
| `U+03A0` | Π | GREEK CAPITAL LETTER PI | Yes | Yes |
| `U+03A1` | Ρ | GREEK CAPITAL LETTER RHO | Yes | Yes |
| `U+03A3` | Σ | GREEK CAPITAL LETTER SIGMA | Yes | Yes |
| `U+03A4` | Τ | GREEK CAPITAL LETTER TAU | Yes | Yes |
| `U+03A5` | Υ | GREEK CAPITAL LETTER UPSILON | Yes | Yes |
| `U+03A6` | Φ | GREEK CAPITAL LETTER PHI | Yes | Yes |
| `U+03A7` | Χ | GREEK CAPITAL LETTER CHI | Yes | Yes |
| `U+03A8` | Ψ | GREEK CAPITAL LETTER PSI | Yes | Yes |
| `U+03A9` | Ω | GREEK CAPITAL LETTER OMEGA | Yes | Yes |
| `U+03AA` | Ϊ | GREEK CAPITAL LETTER IOTA WITH DIALYTIKA | Yes | Yes |
| `U+03AB` | Ϋ | GREEK CAPITAL LETTER UPSILON WITH DIALYTIKA | Yes | Yes |
| `U+03AC` | ά | GREEK SMALL LETTER ALPHA WITH TONOS | Yes | Yes |
| `U+03AD` | έ | GREEK SMALL LETTER EPSILON WITH TONOS | Yes | Yes |
| `U+03AE` | ή | GREEK SMALL LETTER ETA WITH TONOS | Yes | Yes |
| `U+03AF` | ί | GREEK SMALL LETTER IOTA WITH TONOS | Yes | Yes |
| `U+03B0` | ΰ | GREEK SMALL LETTER UPSILON WITH DIALYTIKA AND TONOS | Yes | Yes |
| `U+03B1` | α | GREEK SMALL LETTER ALPHA | Yes | Yes |
| `U+03B2` | β | GREEK SMALL LETTER BETA | Yes | Yes |
| `U+03B3` | γ | GREEK SMALL LETTER GAMMA | Yes | Yes |
| `U+03B4` | δ | GREEK SMALL LETTER DELTA | Yes | Yes |
| `U+03B5` | ε | GREEK SMALL LETTER EPSILON | Yes | Yes |
| `U+03B6` | ζ | GREEK SMALL LETTER ZETA | Yes | Yes |
| `U+03B7` | η | GREEK SMALL LETTER ETA | Yes | Yes |
| `U+03B8` | θ | GREEK SMALL LETTER THETA | Yes | Yes |
| `U+03B9` | ι | GREEK SMALL LETTER IOTA | Yes | Yes |
| `U+03BA` | κ | GREEK SMALL LETTER KAPPA | Yes | Yes |
| `U+03BB` | λ | GREEK SMALL LETTER LAMDA | Yes | Yes |
| `U+03BC` | μ | GREEK SMALL LETTER MU | Yes | Yes |
| `U+03BD` | ν | GREEK SMALL LETTER NU | Yes | Yes |
| `U+03BE` | ξ | GREEK SMALL LETTER XI | Yes | Yes |
| `U+03BF` | ο | GREEK SMALL LETTER OMICRON | Yes | Yes |
| `U+03C0` | π | GREEK SMALL LETTER PI | Yes | Yes |
| `U+03C1` | ρ | GREEK SMALL LETTER RHO | Yes | Yes |
| `U+03C2` | ς | GREEK SMALL LETTER FINAL SIGMA | Yes | Yes |
| `U+03C3` | σ | GREEK SMALL LETTER SIGMA | Yes | Yes |
| `U+03C4` | τ | GREEK SMALL LETTER TAU | Yes | Yes |
| `U+03C5` | υ | GREEK SMALL LETTER UPSILON | Yes | Yes |
| `U+03C6` | φ | GREEK SMALL LETTER PHI | Yes | Yes |
| `U+03C7` | χ | GREEK SMALL LETTER CHI | Yes | Yes |
| `U+03C8` | ψ | GREEK SMALL LETTER PSI | Yes | Yes |
| `U+03C9` | ω | GREEK SMALL LETTER OMEGA | Yes | Yes |
| `U+03CA` | ϊ | GREEK SMALL LETTER IOTA WITH DIALYTIKA | Yes | Yes |
| `U+03CB` | ϋ | GREEK SMALL LETTER UPSILON WITH DIALYTIKA | Yes | Yes |
| `U+03CC` | ό | GREEK SMALL LETTER OMICRON WITH TONOS | Yes | Yes |
| `U+03CD` | ύ | GREEK SMALL LETTER UPSILON WITH TONOS | Yes | Yes |
| `U+03CE` | ώ | GREEK SMALL LETTER OMEGA WITH TONOS | Yes | Yes |
| `U+03D1` | ϑ | GREEK THETA SYMBOL | Yes | Yes |
| `U+03D5` | ϕ | GREEK PHI SYMBOL | Yes | Yes |
| `U+03D6` | ϖ | GREEK PI SYMBOL | Yes | No |
| `U+03F1` | ϱ | GREEK RHO SYMBOL | Yes | Yes |
| `U+03F5` | ϵ | GREEK LUNATE EPSILON SYMBOL | Yes | Yes |

### Phonetic Extensions (`U+1D00–U+1D7F`) — 4 glyphs (0 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+1D62` | ᵢ | LATIN SUBSCRIPT SMALL LETTER I | Yes | No |
| `U+1D63` | ᵣ | LATIN SUBSCRIPT SMALL LETTER R | Yes | No |
| `U+1D64` | ᵤ | LATIN SUBSCRIPT SMALL LETTER U | Yes | No |
| `U+1D65` | ᵥ | LATIN SUBSCRIPT SMALL LETTER V | Yes | No |

### Superscripts and Subscripts (`U+2070–U+209F`) — 42 glyphs (39 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+2070` | ⁰ | SUPERSCRIPT ZERO | Yes | Yes |
| `U+2071` | ⁱ | SUPERSCRIPT LATIN SMALL LETTER I | Yes | Yes |
| `U+2074` | ⁴ | SUPERSCRIPT FOUR | Yes | Yes |
| `U+2075` | ⁵ | SUPERSCRIPT FIVE | Yes | Yes |
| `U+2076` | ⁶ | SUPERSCRIPT SIX | Yes | Yes |
| `U+2077` | ⁷ | SUPERSCRIPT SEVEN | Yes | Yes |
| `U+2078` | ⁸ | SUPERSCRIPT EIGHT | Yes | Yes |
| `U+2079` | ⁹ | SUPERSCRIPT NINE | Yes | Yes |
| `U+207A` | ⁺ | SUPERSCRIPT PLUS SIGN | Yes | Yes |
| `U+207B` | ⁻ | SUPERSCRIPT MINUS | Yes | Yes |
| `U+207C` | ⁼ | SUPERSCRIPT EQUALS SIGN | Yes | Yes |
| `U+207D` | ⁽ | SUPERSCRIPT LEFT PARENTHESIS | Yes | Yes |
| `U+207E` | ⁾ | SUPERSCRIPT RIGHT PARENTHESIS | Yes | Yes |
| `U+207F` | ⁿ | SUPERSCRIPT LATIN SMALL LETTER N | Yes | Yes |
| `U+2080` | ₀ | SUBSCRIPT ZERO | Yes | Yes |
| `U+2081` | ₁ | SUBSCRIPT ONE | Yes | Yes |
| `U+2082` | ₂ | SUBSCRIPT TWO | Yes | Yes |
| `U+2083` | ₃ | SUBSCRIPT THREE | Yes | Yes |
| `U+2084` | ₄ | SUBSCRIPT FOUR | Yes | Yes |
| `U+2085` | ₅ | SUBSCRIPT FIVE | Yes | Yes |
| `U+2086` | ₆ | SUBSCRIPT SIX | Yes | Yes |
| `U+2087` | ₇ | SUBSCRIPT SEVEN | Yes | Yes |
| `U+2088` | ₈ | SUBSCRIPT EIGHT | Yes | Yes |
| `U+2089` | ₉ | SUBSCRIPT NINE | Yes | Yes |
| `U+208A` | ₊ | SUBSCRIPT PLUS SIGN | Yes | Yes |
| `U+208B` | ₋ | SUBSCRIPT MINUS | Yes | Yes |
| `U+208C` | ₌ | SUBSCRIPT EQUALS SIGN | Yes | Yes |
| `U+208D` | ₍ | SUBSCRIPT LEFT PARENTHESIS | Yes | Yes |
| `U+208E` | ₎ | SUBSCRIPT RIGHT PARENTHESIS | Yes | Yes |
| `U+2090` | ₐ | LATIN SUBSCRIPT SMALL LETTER A | Yes | Yes |
| `U+2091` | ₑ | LATIN SUBSCRIPT SMALL LETTER E | Yes | Yes |
| `U+2092` | ₒ | LATIN SUBSCRIPT SMALL LETTER O | Yes | Yes |
| `U+2093` | ₓ | LATIN SUBSCRIPT SMALL LETTER X | Yes | Yes |
| `U+2094` | ₔ | LATIN SUBSCRIPT SMALL LETTER SCHWA | Yes | Yes |
| `U+2095` | ₕ | LATIN SUBSCRIPT SMALL LETTER H | Yes | Yes |
| `U+2096` | ₖ | LATIN SUBSCRIPT SMALL LETTER K | Yes | Yes |
| `U+2097` | ₗ | LATIN SUBSCRIPT SMALL LETTER L | Yes | Yes |
| `U+2098` | ₘ | LATIN SUBSCRIPT SMALL LETTER M | Yes | Yes |
| `U+2099` | ₙ | LATIN SUBSCRIPT SMALL LETTER N | Yes | No |
| `U+209A` | ₚ | LATIN SUBSCRIPT SMALL LETTER P | Yes | Yes |
| `U+209B` | ₛ | LATIN SUBSCRIPT SMALL LETTER S | Yes | No |
| `U+209C` | ₜ | LATIN SUBSCRIPT SMALL LETTER T | Yes | No |

### Letterlike Symbols (`U+2100–U+214F`) — 9 glyphs (5 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+2103` | ℃ | DEGREE CELSIUS | Yes | No |
| `U+2109` | ℉ | DEGREE FAHRENHEIT | Yes | No |
| `U+210F` | ℏ | PLANCK CONSTANT OVER TWO PI | Yes | Yes |
| `U+2113` | ℓ | SCRIPT SMALL L | Yes | No |
| `U+2115` | ℕ | DOUBLE-STRUCK CAPITAL N | Yes | Yes |
| `U+211D` | ℝ | DOUBLE-STRUCK CAPITAL R | Yes | Yes |
| `U+2124` | ℤ | DOUBLE-STRUCK CAPITAL Z | Yes | Yes |
| `U+2126` | Ω | OHM SIGN | Yes | Yes |
| `U+212B` | Å | ANGSTROM SIGN | Yes | No |

### Arrows (`U+2190–U+21FF`) — 16 glyphs (12 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+2190` | ← | LEFTWARDS ARROW | Yes | Yes |
| `U+2191` | ↑ | UPWARDS ARROW | Yes | Yes |
| `U+2192` | → | RIGHTWARDS ARROW | Yes | Yes |
| `U+2193` | ↓ | DOWNWARDS ARROW | Yes | Yes |
| `U+2194` | ↔ | LEFT RIGHT ARROW | Yes | Yes |
| `U+2195` | ↕ | UP DOWN ARROW | Yes | Yes |
| `U+2196` | ↖ | NORTH WEST ARROW | Yes | No |
| `U+2197` | ↗ | NORTH EAST ARROW | Yes | No |
| `U+2198` | ↘ | SOUTH EAST ARROW | Yes | No |
| `U+2199` | ↙ | SOUTH WEST ARROW | Yes | No |
| `U+21D0` | ⇐ | LEFTWARDS DOUBLE ARROW | Yes | Yes |
| `U+21D1` | ⇑ | UPWARDS DOUBLE ARROW | Yes | Yes |
| `U+21D2` | ⇒ | RIGHTWARDS DOUBLE ARROW | Yes | Yes |
| `U+21D3` | ⇓ | DOWNWARDS DOUBLE ARROW | Yes | Yes |
| `U+21D4` | ⇔ | LEFT RIGHT DOUBLE ARROW | Yes | Yes |
| `U+21D5` | ⇕ | UP DOWN DOUBLE ARROW | Yes | Yes |

### Mathematical Operators (`U+2200–U+22FF`) — 244 glyphs (40 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+2200` | ∀ | FOR ALL | Yes | Yes |
| `U+2201` | ∁ | COMPLEMENT | Yes | No |
| `U+2202` | ∂ | PARTIAL DIFFERENTIAL | Yes | No |
| `U+2203` | ∃ | THERE EXISTS | Yes | Yes |
| `U+2204` | ∄ | THERE DOES NOT EXIST | Yes | Yes |
| `U+2205` | ∅ | EMPTY SET | Yes | Yes |
| `U+2206` | ∆ | INCREMENT | Yes | Yes |
| `U+2207` | ∇ | NABLA | Yes | Yes |
| `U+2208` | ∈ | ELEMENT OF | Yes | Yes |
| `U+2209` | ∉ | NOT AN ELEMENT OF | Yes | Yes |
| `U+220A` | ∊ | SMALL ELEMENT OF | Yes | Yes |
| `U+220B` | ∋ | CONTAINS AS MEMBER | Yes | Yes |
| `U+220C` | ∌ | DOES NOT CONTAIN AS MEMBER | Yes | Yes |
| `U+220D` | ∍ | SMALL CONTAINS AS MEMBER | Yes | Yes |
| `U+220E` | ∎ | END OF PROOF | Yes | No |
| `U+220F` | ∏ | N-ARY PRODUCT | Yes | No |
| `U+2210` | ∐ | N-ARY COPRODUCT | Yes | No |
| `U+2211` | ∑ | N-ARY SUMMATION | Yes | No |
| `U+2212` | − | MINUS SIGN | Yes | Yes |
| `U+2213` | ∓ | MINUS-OR-PLUS SIGN | Yes | Yes |
| `U+2214` | ∔ | DOT PLUS | Yes | Yes |
| `U+2215` | ∕ | DIVISION SLASH | Yes | Yes |
| `U+2216` | ∖ | SET MINUS | Yes | Yes |
| `U+2217` | ∗ | ASTERISK OPERATOR | Yes | No |
| `U+2218` | ∘ | RING OPERATOR | Yes | No |
| `U+2219` | ∙ | BULLET OPERATOR | Yes | Yes |
| `U+221A` | √ | SQUARE ROOT | Yes | Yes |
| `U+221B` | ∛ | CUBE ROOT | Yes | No |
| `U+221C` | ∜ | FOURTH ROOT | Yes | No |
| `U+221D` | ∝ | PROPORTIONAL TO | Yes | No |
| `U+221E` | ∞ | INFINITY | Yes | Yes |
| `U+221F` | ∟ | RIGHT ANGLE | Yes | Yes |
| `U+2220` | ∠ | ANGLE | Yes | No |
| `U+2221` | ∡ | MEASURED ANGLE | Yes | No |
| `U+2222` | ∢ | SPHERICAL ANGLE | Yes | No |
| `U+2223` | ∣ | DIVIDES | Yes | No |
| `U+2224` | ∤ | DOES NOT DIVIDE | Yes | No |
| `U+2225` | ∥ | PARALLEL TO | Yes | Yes |
| `U+2226` | ∦ | NOT PARALLEL TO | Yes | No |
| `U+2227` | ∧ | LOGICAL AND | Yes | Yes |
| `U+2228` | ∨ | LOGICAL OR | Yes | Yes |
| `U+2229` | ∩ | INTERSECTION | Yes | Yes |
| `U+222A` | ∪ | UNION | Yes | Yes |
| `U+222B` | ∫ | INTEGRAL | Yes | No |
| `U+222C` | ∬ | DOUBLE INTEGRAL | Yes | No |
| `U+2234` | ∴ | THEREFORE | Yes | No |
| `U+2235` | ∵ | BECAUSE | Yes | No |
| `U+2236` | ∶ | RATIO | Yes | No |
| `U+2237` | ∷ | PROPORTION | Yes | No |
| `U+2238` | ∸ | DOT MINUS | Yes | No |
| `U+2239` | ∹ | EXCESS | Yes | No |
| `U+223A` | ∺ | GEOMETRIC PROPORTION | Yes | No |
| `U+223B` | ∻ | HOMOTHETIC | Yes | No |
| `U+223C` | ∼ | TILDE OPERATOR | Yes | No |
| `U+223D` | ∽ | REVERSED TILDE | Yes | No |
| `U+223E` | ∾ | INVERTED LAZY S | Yes | No |
| `U+223F` | ∿ | SINE WAVE | Yes | No |
| `U+2240` | ≀ | WREATH PRODUCT | Yes | No |
| `U+2241` | ≁ | NOT TILDE | Yes | No |
| `U+2242` | ≂ | MINUS TILDE | Yes | No |
| `U+2243` | ≃ | ASYMPTOTICALLY EQUAL TO | Yes | No |
| `U+2244` | ≄ | NOT ASYMPTOTICALLY EQUAL TO | Yes | No |
| `U+2245` | ≅ | APPROXIMATELY EQUAL TO | Yes | No |
| `U+2246` | ≆ | APPROXIMATELY BUT NOT ACTUALLY EQUAL TO | Yes | No |
| `U+2247` | ≇ | NEITHER APPROXIMATELY NOR ACTUALLY EQUAL TO | Yes | No |
| `U+2248` | ≈ | ALMOST EQUAL TO | Yes | Yes |
| `U+2249` | ≉ | NOT ALMOST EQUAL TO | Yes | No |
| `U+224A` | ≊ | ALMOST EQUAL OR EQUAL TO | Yes | No |
| `U+224B` | ≋ | TRIPLE TILDE | Yes | No |
| `U+224C` | ≌ | ALL EQUAL TO | Yes | No |
| `U+224D` | ≍ | EQUIVALENT TO | Yes | No |
| `U+224E` | ≎ | GEOMETRICALLY EQUIVALENT TO | Yes | No |
| `U+224F` | ≏ | DIFFERENCE BETWEEN | Yes | No |
| `U+2250` | ≐ | APPROACHES THE LIMIT | Yes | No |
| `U+2251` | ≑ | GEOMETRICALLY EQUAL TO | Yes | No |
| `U+2252` | ≒ | APPROXIMATELY EQUAL TO OR THE IMAGE OF | Yes | No |
| `U+2253` | ≓ | IMAGE OF OR APPROXIMATELY EQUAL TO | Yes | No |
| `U+2254` | ≔ | COLON EQUALS | Yes | No |
| `U+2255` | ≕ | EQUALS COLON | Yes | No |
| `U+2256` | ≖ | RING IN EQUAL TO | Yes | No |
| `U+2257` | ≗ | RING EQUAL TO | Yes | No |
| `U+2258` | ≘ | CORRESPONDS TO | Yes | No |
| `U+2259` | ≙ | ESTIMATES | Yes | No |
| `U+225A` | ≚ | EQUIANGULAR TO | Yes | No |
| `U+225B` | ≛ | STAR EQUALS | Yes | No |
| `U+225C` | ≜ | DELTA EQUAL TO | Yes | No |
| `U+225D` | ≝ | EQUAL TO BY DEFINITION | Yes | No |
| `U+225E` | ≞ | MEASURED BY | Yes | No |
| `U+225F` | ≟ | QUESTIONED EQUAL TO | Yes | No |
| `U+2260` | ≠ | NOT EQUAL TO | Yes | Yes |
| `U+2261` | ≡ | IDENTICAL TO | Yes | Yes |
| `U+2262` | ≢ | NOT IDENTICAL TO | Yes | No |
| `U+2263` | ≣ | STRICTLY EQUIVALENT TO | Yes | No |
| `U+2264` | ≤ | LESS-THAN OR EQUAL TO | Yes | Yes |
| `U+2265` | ≥ | GREATER-THAN OR EQUAL TO | Yes | Yes |
| `U+2266` | ≦ | LESS-THAN OVER EQUAL TO | Yes | No |
| `U+2267` | ≧ | GREATER-THAN OVER EQUAL TO | Yes | No |
| `U+2268` | ≨ | LESS-THAN BUT NOT EQUAL TO | Yes | No |
| `U+2269` | ≩ | GREATER-THAN BUT NOT EQUAL TO | Yes | No |
| `U+226A` | ≪ | MUCH LESS-THAN | Yes | Yes |
| `U+226B` | ≫ | MUCH GREATER-THAN | Yes | Yes |
| `U+226C` | ≬ | BETWEEN | Yes | No |
| `U+226D` | ≭ | NOT EQUIVALENT TO | Yes | No |
| `U+226E` | ≮ | NOT LESS-THAN | Yes | No |
| `U+226F` | ≯ | NOT GREATER-THAN | Yes | No |
| `U+2270` | ≰ | NEITHER LESS-THAN NOR EQUAL TO | Yes | No |
| `U+2271` | ≱ | NEITHER GREATER-THAN NOR EQUAL TO | Yes | No |
| `U+2272` | ≲ | LESS-THAN OR EQUIVALENT TO | Yes | No |
| `U+2273` | ≳ | GREATER-THAN OR EQUIVALENT TO | Yes | No |
| `U+2274` | ≴ | NEITHER LESS-THAN NOR EQUIVALENT TO | Yes | No |
| `U+2275` | ≵ | NEITHER GREATER-THAN NOR EQUIVALENT TO | Yes | No |
| `U+2276` | ≶ | LESS-THAN OR GREATER-THAN | Yes | No |
| `U+2277` | ≷ | GREATER-THAN OR LESS-THAN | Yes | No |
| `U+227A` | ≺ | PRECEDES | Yes | No |
| `U+227B` | ≻ | SUCCEEDS | Yes | No |
| `U+227C` | ≼ | PRECEDES OR EQUAL TO | Yes | No |
| `U+227D` | ≽ | SUCCEEDS OR EQUAL TO | Yes | No |
| `U+227E` | ≾ | PRECEDES OR EQUIVALENT TO | Yes | No |
| `U+227F` | ≿ | SUCCEEDS OR EQUIVALENT TO | Yes | No |
| `U+2280` | ⊀ | DOES NOT PRECEDE | Yes | No |
| `U+2281` | ⊁ | DOES NOT SUCCEED | Yes | No |
| `U+2282` | ⊂ | SUBSET OF | Yes | Yes |
| `U+2283` | ⊃ | SUPERSET OF | Yes | Yes |
| `U+2284` | ⊄ | NOT A SUBSET OF | Yes | No |
| `U+2285` | ⊅ | NOT A SUPERSET OF | Yes | No |
| `U+2286` | ⊆ | SUBSET OF OR EQUAL TO | Yes | Yes |
| `U+2287` | ⊇ | SUPERSET OF OR EQUAL TO | Yes | Yes |
| `U+2288` | ⊈ | NEITHER A SUBSET OF NOR EQUAL TO | Yes | No |
| `U+2289` | ⊉ | NEITHER A SUPERSET OF NOR EQUAL TO | Yes | No |
| `U+228A` | ⊊ | SUBSET OF WITH NOT EQUAL TO | Yes | No |
| `U+228B` | ⊋ | SUPERSET OF WITH NOT EQUAL TO | Yes | No |
| `U+228C` | ⊌ | MULTISET | Yes | No |
| `U+228D` | ⊍ | MULTISET MULTIPLICATION | Yes | No |
| `U+228E` | ⊎ | MULTISET UNION | Yes | No |
| `U+228F` | ⊏ | SQUARE IMAGE OF | Yes | No |
| `U+2290` | ⊐ | SQUARE ORIGINAL OF | Yes | No |
| `U+2291` | ⊑ | SQUARE IMAGE OF OR EQUAL TO | Yes | No |
| `U+2292` | ⊒ | SQUARE ORIGINAL OF OR EQUAL TO | Yes | No |
| `U+2293` | ⊓ | SQUARE CAP | Yes | No |
| `U+2294` | ⊔ | SQUARE CUP | Yes | No |
| `U+2295` | ⊕ | CIRCLED PLUS | Yes | No |
| `U+2296` | ⊖ | CIRCLED MINUS | Yes | No |
| `U+2297` | ⊗ | CIRCLED TIMES | Yes | No |
| `U+2298` | ⊘ | CIRCLED DIVISION SLASH | Yes | No |
| `U+2299` | ⊙ | CIRCLED DOT OPERATOR | Yes | No |
| `U+229C` | ⊜ | CIRCLED EQUALS | Yes | No |
| `U+229D` | ⊝ | CIRCLED DASH | Yes | No |
| `U+229E` | ⊞ | SQUARED PLUS | Yes | No |
| `U+229F` | ⊟ | SQUARED MINUS | Yes | No |
| `U+22A0` | ⊠ | SQUARED TIMES | Yes | No |
| `U+22A1` | ⊡ | SQUARED DOT OPERATOR | Yes | No |
| `U+22A2` | ⊢ | RIGHT TACK | Yes | No |
| `U+22A3` | ⊣ | LEFT TACK | Yes | No |
| `U+22A4` | ⊤ | DOWN TACK | Yes | No |
| `U+22A5` | ⊥ | UP TACK | Yes | Yes |
| `U+22A6` | ⊦ | ASSERTION | Yes | No |
| `U+22A7` | ⊧ | MODELS | Yes | No |
| `U+22A8` | ⊨ | TRUE | Yes | No |
| `U+22A9` | ⊩ | FORCES | Yes | No |
| `U+22AB` | ⊫ | DOUBLE VERTICAL BAR DOUBLE RIGHT TURNSTILE | Yes | No |
| `U+22AC` | ⊬ | DOES NOT PROVE | Yes | No |
| `U+22AD` | ⊭ | NOT TRUE | Yes | No |
| `U+22AE` | ⊮ | DOES NOT FORCE | Yes | No |
| `U+22AF` | ⊯ | NEGATED DOUBLE VERTICAL BAR DOUBLE RIGHT TURNSTILE | Yes | No |
| `U+22B0` | ⊰ | PRECEDES UNDER RELATION | Yes | No |
| `U+22B1` | ⊱ | SUCCEEDS UNDER RELATION | Yes | No |
| `U+22B2` | ⊲ | NORMAL SUBGROUP OF | Yes | No |
| `U+22B3` | ⊳ | CONTAINS AS NORMAL SUBGROUP | Yes | No |
| `U+22B4` | ⊴ | NORMAL SUBGROUP OF OR EQUAL TO | Yes | No |
| `U+22B5` | ⊵ | CONTAINS AS NORMAL SUBGROUP OR EQUAL TO | Yes | No |
| `U+22B6` | ⊶ | ORIGINAL OF | Yes | No |
| `U+22B7` | ⊷ | IMAGE OF | Yes | No |
| `U+22B8` | ⊸ | MULTIMAP | Yes | No |
| `U+22B9` | ⊹ | HERMITIAN CONJUGATE MATRIX | Yes | No |
| `U+22BA` | ⊺ | INTERCALATE | Yes | No |
| `U+22BB` | ⊻ | XOR | Yes | No |
| `U+22BC` | ⊼ | NAND | Yes | No |
| `U+22BD` | ⊽ | NOR | Yes | No |
| `U+22BE` | ⊾ | RIGHT ANGLE WITH ARC | Yes | No |
| `U+22BF` | ⊿ | RIGHT TRIANGLE | Yes | No |
| `U+22C0` | ⋀ | N-ARY LOGICAL AND | Yes | No |
| `U+22C1` | ⋁ | N-ARY LOGICAL OR | Yes | No |
| `U+22C2` | ⋂ | N-ARY INTERSECTION | Yes | Yes |
| `U+22C3` | ⋃ | N-ARY UNION | Yes | Yes |
| `U+22C4` | ⋄ | DIAMOND OPERATOR | Yes | No |
| `U+22C5` | ⋅ | DOT OPERATOR | Yes | No |
| `U+22C6` | ⋆ | STAR OPERATOR | Yes | No |
| `U+22C7` | ⋇ | DIVISION TIMES | Yes | No |
| `U+22C8` | ⋈ | BOWTIE | Yes | No |
| `U+22C9` | ⋉ | LEFT NORMAL FACTOR SEMIDIRECT PRODUCT | Yes | No |
| `U+22CA` | ⋊ | RIGHT NORMAL FACTOR SEMIDIRECT PRODUCT | Yes | No |
| `U+22CB` | ⋋ | LEFT SEMIDIRECT PRODUCT | Yes | No |
| `U+22CC` | ⋌ | RIGHT SEMIDIRECT PRODUCT | Yes | No |
| `U+22CD` | ⋍ | REVERSED TILDE EQUALS | Yes | No |
| `U+22CE` | ⋎ | CURLY LOGICAL OR | Yes | No |
| `U+22CF` | ⋏ | CURLY LOGICAL AND | Yes | No |
| `U+22D0` | ⋐ | DOUBLE SUBSET | Yes | No |
| `U+22D1` | ⋑ | DOUBLE SUPERSET | Yes | No |
| `U+22D2` | ⋒ | DOUBLE INTERSECTION | Yes | No |
| `U+22D3` | ⋓ | DOUBLE UNION | Yes | No |
| `U+22D4` | ⋔ | PITCHFORK | Yes | No |
| `U+22D5` | ⋕ | EQUAL AND PARALLEL TO | Yes | No |
| `U+22D6` | ⋖ | LESS-THAN WITH DOT | Yes | No |
| `U+22D7` | ⋗ | GREATER-THAN WITH DOT | Yes | No |
| `U+22D8` | ⋘ | VERY MUCH LESS-THAN | Yes | No |
| `U+22D9` | ⋙ | VERY MUCH GREATER-THAN | Yes | No |
| `U+22DA` | ⋚ | LESS-THAN EQUAL TO OR GREATER-THAN | Yes | No |
| `U+22DB` | ⋛ | GREATER-THAN EQUAL TO OR LESS-THAN | Yes | No |
| `U+22DC` | ⋜ | EQUAL TO OR LESS-THAN | Yes | No |
| `U+22DD` | ⋝ | EQUAL TO OR GREATER-THAN | Yes | No |
| `U+22DE` | ⋞ | EQUAL TO OR PRECEDES | Yes | No |
| `U+22DF` | ⋟ | EQUAL TO OR SUCCEEDS | Yes | No |
| `U+22E0` | ⋠ | DOES NOT PRECEDE OR EQUAL | Yes | No |
| `U+22E1` | ⋡ | DOES NOT SUCCEED OR EQUAL | Yes | No |
| `U+22E2` | ⋢ | NOT SQUARE IMAGE OF OR EQUAL TO | Yes | No |
| `U+22E3` | ⋣ | NOT SQUARE ORIGINAL OF OR EQUAL TO | Yes | No |
| `U+22E4` | ⋤ | SQUARE IMAGE OF OR NOT EQUAL TO | Yes | No |
| `U+22E5` | ⋥ | SQUARE ORIGINAL OF OR NOT EQUAL TO | Yes | No |
| `U+22E6` | ⋦ | LESS-THAN BUT NOT EQUIVALENT TO | Yes | No |
| `U+22E7` | ⋧ | GREATER-THAN BUT NOT EQUIVALENT TO | Yes | No |
| `U+22E8` | ⋨ | PRECEDES BUT NOT EQUIVALENT TO | Yes | No |
| `U+22E9` | ⋩ | SUCCEEDS BUT NOT EQUIVALENT TO | Yes | No |
| `U+22EA` | ⋪ | NOT NORMAL SUBGROUP OF | Yes | No |
| `U+22EB` | ⋫ | DOES NOT CONTAIN AS NORMAL SUBGROUP | Yes | No |
| `U+22EC` | ⋬ | NOT NORMAL SUBGROUP OF OR EQUAL TO | Yes | No |
| `U+22ED` | ⋭ | DOES NOT CONTAIN AS NORMAL SUBGROUP OR EQUAL | Yes | No |
| `U+22EE` | ⋮ | VERTICAL ELLIPSIS | Yes | No |
| `U+22EF` | ⋯ | MIDLINE HORIZONTAL ELLIPSIS | Yes | No |
| `U+22F0` | ⋰ | UP RIGHT DIAGONAL ELLIPSIS | Yes | No |
| `U+22F1` | ⋱ | DOWN RIGHT DIAGONAL ELLIPSIS | Yes | No |
| `U+22F2` | ⋲ | ELEMENT OF WITH LONG HORIZONTAL STROKE | Yes | No |
| `U+22F3` | ⋳ | ELEMENT OF WITH VERTICAL BAR AT END OF HORIZONTAL STROKE | Yes | No |
| `U+22F4` | ⋴ | SMALL ELEMENT OF WITH VERTICAL BAR AT END OF HORIZONTAL STROKE | Yes | No |
| `U+22F5` | ⋵ | ELEMENT OF WITH DOT ABOVE | Yes | No |
| `U+22F6` | ⋶ | ELEMENT OF WITH OVERBAR | Yes | No |
| `U+22F7` | ⋷ | SMALL ELEMENT OF WITH OVERBAR | Yes | No |
| `U+22F8` | ⋸ | ELEMENT OF WITH UNDERBAR | Yes | No |
| `U+22F9` | ⋹ | ELEMENT OF WITH TWO HORIZONTAL STROKES | Yes | No |
| `U+22FA` | ⋺ | CONTAINS WITH LONG HORIZONTAL STROKE | Yes | No |
| `U+22FB` | ⋻ | CONTAINS WITH VERTICAL BAR AT END OF HORIZONTAL STROKE | Yes | No |
| `U+22FC` | ⋼ | SMALL CONTAINS WITH VERTICAL BAR AT END OF HORIZONTAL STROKE | Yes | No |
| `U+22FD` | ⋽ | CONTAINS WITH OVERBAR | Yes | No |
| `U+22FE` | ⋾ | SMALL CONTAINS WITH OVERBAR | Yes | No |
| `U+22FF` | ⋿ | Z NOTATION BAG MEMBERSHIP | Yes | No |

### Miscellaneous Technical (`U+2300–U+23FF`) — 7 glyphs (5 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+2300` | ⌀ | DIAMETER SIGN | Yes | Yes |
| `U+2308` | ⌈ | LEFT CEILING | Yes | Yes |
| `U+2309` | ⌉ | RIGHT CEILING | Yes | Yes |
| `U+230A` | ⌊ | LEFT FLOOR | Yes | Yes |
| `U+230B` | ⌋ | RIGHT FLOOR | Yes | Yes |
| `U+2329` | 〈 | LEFT-POINTING ANGLE BRACKET | Yes | No |
| `U+232A` | 〉 | RIGHT-POINTING ANGLE BRACKET | Yes | No |

### Misc Mathematical Symbols-A (`U+27C0–U+27EF`) — 2 glyphs (2 in Terminus)

| Codepoint | Glyph | Unicode Name | Vector | Terminus |
| :--- | :---: | :--- | :---: | :---: |
| `U+27E8` | ⟨ | MATHEMATICAL LEFT ANGLE BRACKET | Yes | Yes |
| `U+27E9` | ⟩ | MATHEMATICAL RIGHT ANGLE BRACKET | Yes | Yes |
