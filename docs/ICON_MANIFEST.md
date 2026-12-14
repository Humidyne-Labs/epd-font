# `epd-font` v3.0.0 — Full Icon Manifest

- **Specification:** `SPEC-EPD-FONT-OPT-002` (v3.0.0)
- **Scope:** 72 compiled icon strikes across 8 suites (14–40 px), 2,326 suite-level entries, 1,660 unique vendor+codepoint icons
- **Source:** `build/dist/humid1_epd_vault.json.gz`, `config/icons.yaml`, and upstream `char_manifest_*.json` files in `backups/masters_pristine_f965c55.zip`

---

## 1. Icon Suite Matrix

| Suite Prefix | Style | Upstream Source & License | Glyphs / Strike | Codepoint Range | Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `humid1_icon_fa7_solid_*` | `solid` | Font Awesome Free v7.3.1 (`CC-BY-4.0 AND OFL-1.1`) | 300 | `U+E00D–U+F8D7` | 66 shared with `fa7_regular` (234 solid-only) |
| `humid1_icon_fa7_regular_*` | `regular` | Font Awesome Free v7.3.1 (`CC-BY-4.0 AND OFL-1.1`) | 226 | `U+E185–U+F80C` | 66 shared with `fa7_solid` (160 regular-only) |
| `humid1_icon_lucide_regular_*` | `regular` | Lucide Icons v1.67.0 (`ISC`) | 300 | `U+E038–U+E832` | Standalone outline set |
| `humid1_icon_phosphor_regular_*` | `regular` | Phosphor Icons v2.1.0 (`MIT`) | 300 | `U+E000–U+EE74` | Identical 300 codepoints across all 3 Phosphor styles |
| `humid1_icon_phosphor_bold_*` | `bold` | Phosphor Icons v2.1.0 (`MIT`) | 300 | `U+E000–U+EE74` | Identical 300 codepoints across all 3 Phosphor styles |
| `humid1_icon_phosphor_fill_*` | `fill` | Phosphor Icons v2.1.0 (`MIT`) | 300 | `U+E000–U+EE74` | Identical 300 codepoints across all 3 Phosphor styles |
| `humid1_icon_tabler_regular_*` | `regular` | Tabler Icons v3.50.0 (`MIT`) | 300 | `U+EA02–U+102BB` | Disjoint codepoints from `tabler_filled` (0 overlap) |
| `humid1_icon_tabler_filled_*` | `filled` | Tabler Icons v3.50.0 (`MIT`) | 300 | `U+EE80–U+102B3` | Disjoint codepoints from `tabler_regular` (0 overlap) |

---

## 2. Font Awesome 7 (`icon_fa7_solid` + `icon_fa7_regular`) — 460 unique icons

`Styles`: `S` = Solid only (234), `R` = Regular only (160), `S, R` = Both Solid & Regular (66).

| Codepoint | Styles | Semantic Name | C UTF-8 Literal |
| :--- | :---: | :--- | :--- |
| `U+E00D` | S | `house-chimney-window` | `"\xEE\x80\x8D"` |
| `U+E012` | S | `house-signal` | `"\xEE\x80\x92"` |
| `U+E03F` | S | `temperature-arrow-down` | `"\xEE\x80\xBF"` |
| `U+E040` | S | `temperature-arrow-up` | `"\xEE\x81\x80"` |
| `U+E065` | S | `house-chimney-user` | `"\xEE\x81\xA5"` |
| `U+E0B7` | S | `bolt-lightning` | `"\xEE\x82\xB7"` |
| `U+E163` | S | `display` | `"\xEE\x85\xA3"` |
| `U+E17B` | S | `filter-circle-xmark` | `"\xEE\x85\xBB"` |
| `U+E185` | S, R | `folder-closed` | `"\xEE\x86\x85"` |
| `U+E1B0` | S | `house-user` | `"\xEE\x86\xB0"` |
| `U+E43C` | S | `plus-minus` | `"\xEE\x90\xBC"` |
| `U+E494` | S | `file-circle-plus` | `"\xEE\x92\x94"` |
| `U+E4AA` | S | `anchor-circle-check` | `"\xEE\x92\xAA"` |
| `U+E4AC` | S | `anchor-circle-xmark` | `"\xEE\x92\xAC"` |
| `U+E4AF` | S | `arrow-down-up-across-line` | `"\xEE\x92\xAF"` |
| `U+E4B0` | S | `arrow-down-up-lock` | `"\xEE\x92\xB0"` |
| `U+E4B5` | S | `arrow-up-from-ground-water` | `"\xEE\x92\xB5"` |
| `U+E4B6` | S | `arrow-up-from-water-pump` | `"\xEE\x92\xB6"` |
| `U+E4BB` | S | `arrows-spin` | `"\xEE\x92\xBB"` |
| `U+E4BD` | S | `arrows-to-circle` | `"\xEE\x92\xBD"` |
| `U+E4BF` | S | `arrows-to-eye` | `"\xEE\x92\xBF"` |
| `U+E4C9` | S | `bridge-circle-check` | `"\xEE\x93\x89"` |
| `U+E4CB` | S | `bridge-circle-xmark` | `"\xEE\x93\x8B"` |
| `U+E4D0` | S | `bugs` | `"\xEE\x93\x90"` |
| `U+E4D1` | S | `building-circle-arrow-right` | `"\xEE\x93\x91"` |
| `U+E4D2` | S | `building-circle-check` | `"\xEE\x93\x92"` |
| `U+E4D4` | S | `building-circle-xmark` | `"\xEE\x93\x94"` |
| `U+E4E4` | S | `cloud-showers-water` | `"\xEE\x93\xA4"` |
| `U+E4E8` | S | `envelope-circle-check` | `"\xEE\x93\xA8"` |
| `U+E4EB` | S | `file-circle-exclamation` | `"\xEE\x93\xAB"` |
| `U+E4ED` | S | `file-circle-minus` | `"\xEE\x93\xAD"` |
| `U+E4EE` | S | `file-circle-plus` | `"\xEE\x93\xAE"` |
| `U+E4EF` | S | `file-circle-question` | `"\xEE\x93\xAF"` |
| `U+E4F0` | S | `file-shield` | `"\xEE\x93\xB0"` |
| `U+E4F5` | S | `glass-water-droplet` | `"\xEE\x93\xB5"` |
| `U+E4F6` | S | `group-arrows-rotate` | `"\xEE\x93\xB6"` |
| `U+E4FC` | S | `heart-circle-bolt` | `"\xEE\x93\xBC"` |
| `U+E4FD` | S | `heart-circle-check` | `"\xEE\x93\xBD"` |
| `U+E4FF` | S | `heart-circle-minus` | `"\xEE\x93\xBF"` |
| `U+E500` | S | `heart-circle-plus` | `"\xEE\x94\x80"` |
| `U+E501` | S | `heart-circle-xmark` | `"\xEE\x94\x81"` |
| `U+E509` | S | `house-circle-check` | `"\xEE\x94\x89"` |
| `U+E50A` | S | `house-circle-exclamation` | `"\xEE\x94\x8A"` |
| `U+E50B` | S | `house-circle-xmark` | `"\xEE\x94\x8B"` |
| `U+E50C` | S | `house-fire` | `"\xEE\x94\x8C"` |
| `U+E50E` | S | `house-flood-water` | `"\xEE\x94\x8E"` |
| `U+E50F` | S | `house-flood-water-circle-arrow-right` | `"\xEE\x94\x8F"` |
| `U+E510` | S | `house-lock` | `"\xEE\x94\x90"` |
| `U+E511` | S | `house-medical-circle-check` | `"\xEE\x94\x91"` |
| `U+E512` | S | `house-medical-circle-exclamation` | `"\xEE\x94\x92"` |
| `U+E513` | S | `house-medical-circle-xmark` | `"\xEE\x94\x93"` |
| `U+E515` | S | `house-tsunami` | `"\xEE\x94\x95"` |
| `U+E51F` | S | `location-pin-lock` | `"\xEE\x94\x9F"` |
| `U+E52F` | S | `mountain-sun` | `"\xEE\x94\xAF"` |
| `U+E53E` | S | `person-circle-check` | `"\xEE\x94\xBE"` |
| `U+E540` | S | `person-circle-minus` | `"\xEE\x95\x80"` |
| `U+E541` | S | `person-circle-plus` | `"\xEE\x95\x81"` |
| `U+E543` | S | `person-circle-xmark` | `"\xEE\x95\x83"` |
| `U+E555` | S | `plane-circle-check` | `"\xEE\x95\x95"` |
| `U+E557` | S | `plane-circle-xmark` | `"\xEE\x95\x97"` |
| `U+E55B` | S | `plug-circle-bolt` | `"\xEE\x95\x9B"` |
| `U+E55C` | S | `plug-circle-check` | `"\xEE\x95\x9C"` |
| `U+E55D` | S | `plug-circle-exclamation` | `"\xEE\x95\x9D"` |
| `U+E55E` | S | `plug-circle-minus` | `"\xEE\x95\x9E"` |
| `U+E55F` | S | `plug-circle-plus` | `"\xEE\x95\x9F"` |
| `U+E560` | S | `plug-circle-xmark` | `"\xEE\x95\xA0"` |
| `U+E564` | S | `road-circle-check` | `"\xEE\x95\xA4"` |
| `U+E566` | S | `road-circle-xmark` | `"\xEE\x95\xA6"` |
| `U+E56B` | S | `school-circle-check` | `"\xEE\x95\xAB"` |
| `U+E56D` | S | `school-circle-xmark` | `"\xEE\x95\xAD"` |
| `U+E57A` | S | `sun-plant-wilt` | `"\xEE\x95\xBA"` |
| `U+E596` | S | `vial-circle-check` | `"\xEE\x96\x96"` |
| `U+E5A0` | S | `file-circle-check` | `"\xEE\x96\xA0"` |
| `U+E5A1` | S | `file-circle-xmark` | `"\xEE\x96\xA1"` |
| `U+E678` | S | `table-cells-column-lock` | `"\xEE\x99\xB8"` |
| `U+E67A` | S | `table-cells-row-lock` | `"\xEE\x99\xBA"` |
| `U+E691` | S | `table-cells-row-unlock` | `"\xEE\x9A\x91"` |
| `U+F001` | S | `music` | `"\xEF\x80\x81"` |
| `U+F003` | R | `envelope` | `"\xEF\x80\x83"` |
| `U+F004` | R | `heart` | `"\xEF\x80\x84"` |
| `U+F005` | R | `star` | `"\xEF\x80\x85"` |
| `U+F006` | R | `star` | `"\xEF\x80\x86"` |
| `U+F007` | S, R | `user` | `"\xEF\x80\x87"` |
| `U+F008` | S | `film` | `"\xEF\x80\x88"` |
| `U+F00B` | S | `table-list` | `"\xEF\x80\x8B"` |
| `U+F00C` | S | `check` | `"\xEF\x80\x8C"` |
| `U+F00D` | S | `xmark` | `"\xEF\x80\x8D"` |
| `U+F011` | S | `power-off` | `"\xEF\x80\x91"` |
| `U+F012` | S | `signal` | `"\xEF\x80\x92"` |
| `U+F013` | S | `gear` | `"\xEF\x80\x93"` |
| `U+F014` | R | `trash-can` | `"\xEF\x80\x94"` |
| `U+F015` | S, R | `house` | `"\xEF\x80\x95"` |
| `U+F016` | S, R | `file` | `"\xEF\x80\x96"` |
| `U+F017` | S, R | `clock` | `"\xEF\x80\x97"` |
| `U+F019` | S | `download` | `"\xEF\x80\x99"` |
| `U+F01A` | R | `circle-down` | `"\xEF\x80\x9A"` |
| `U+F01B` | R | `circle-up` | `"\xEF\x80\x9B"` |
| `U+F01C` | S | `inbox` | `"\xEF\x80\x9C"` |
| `U+F01D` | S, R | `circle-play` | `"\xEF\x80\x9D"` |
| `U+F01E` | S | `arrow-rotate-right` | `"\xEF\x80\x9E"` |
| `U+F021` | S | `arrows-rotate` | `"\xEF\x80\xA1"` |
| `U+F022` | R | `rectangle-list` | `"\xEF\x80\xA2"` |
| `U+F023` | S | `lock` | `"\xEF\x80\xA3"` |
| `U+F024` | R | `flag` | `"\xEF\x80\xA4"` |
| `U+F025` | R | `headphones` | `"\xEF\x80\xA5"` |
| `U+F026` | S | `volume-off` | `"\xEF\x80\xA6"` |
| `U+F027` | S | `volume-low` | `"\xEF\x80\xA7"` |
| `U+F028` | S | `volume-high` | `"\xEF\x80\xA8"` |
| `U+F029` | S | `qrcode` | `"\xEF\x80\xA9"` |
| `U+F02E` | R | `bookmark` | `"\xEF\x80\xAE"` |
| `U+F030` | R | `camera` | `"\xEF\x80\xB0"` |
| `U+F03A` | S | `list` | `"\xEF\x80\xBA"` |
| `U+F03E` | S, R | `image` | `"\xEF\x80\xBE"` |
| `U+F040` | S | `pencil` | `"\xEF\x81\x80"` |
| `U+F043` | S | `droplet` | `"\xEF\x81\x83"` |
| `U+F044` | S, R | `pen-to-square` | `"\xEF\x81\x84"` |
| `U+F045` | S, R | `share-from-square` | `"\xEF\x81\x85"` |
| `U+F046` | S, R | `square-check` | `"\xEF\x81\x86"` |
| `U+F048` | S | `backward-step` | `"\xEF\x81\x88"` |
| `U+F04B` | S | `play` | `"\xEF\x81\x8B"` |
| `U+F04C` | S | `pause` | `"\xEF\x81\x8C"` |
| `U+F04D` | S | `stop` | `"\xEF\x81\x8D"` |
| `U+F051` | S | `forward-step` | `"\xEF\x81\x91"` |
| `U+F052` | S | `eject` | `"\xEF\x81\x92"` |
| `U+F053` | S | `chevron-left` | `"\xEF\x81\x93"` |
| `U+F054` | S | `chevron-right` | `"\xEF\x81\x94"` |
| `U+F055` | S | `circle-plus` | `"\xEF\x81\x95"` |
| `U+F056` | S | `circle-minus` | `"\xEF\x81\x96"` |
| `U+F057` | S, R | `circle-xmark` | `"\xEF\x81\x97"` |
| `U+F058` | S, R | `circle-check` | `"\xEF\x81\x98"` |
| `U+F059` | R | `circle-question` | `"\xEF\x81\x99"` |
| `U+F05A` | S | `circle-info` | `"\xEF\x81\x9A"` |
| `U+F05C` | S, R | `circle-xmark` | `"\xEF\x81\x9C"` |
| `U+F05D` | S, R | `circle-check` | `"\xEF\x81\x9D"` |
| `U+F064` | S | `share` | `"\xEF\x81\xA4"` |
| `U+F067` | S | `plus` | `"\xEF\x81\xA7"` |
| `U+F068` | S | `minus` | `"\xEF\x81\xA8"` |
| `U+F06C` | S | `leaf` | `"\xEF\x81\xAC"` |
| `U+F06D` | S | `fire` | `"\xEF\x81\xAD"` |
| `U+F06E` | S, R | `eye` | `"\xEF\x81\xAE"` |
| `U+F070` | S, R | `eye-slash` | `"\xEF\x81\xB0"` |
| `U+F071` | S | `triangle-exclamation` | `"\xEF\x81\xB1"` |
| `U+F073` | R | `calendar-days` | `"\xEF\x81\xB3"` |
| `U+F074` | S | `shuffle` | `"\xEF\x81\xB4"` |
| `U+F075` | R | `comment` | `"\xEF\x81\xB5"` |
| `U+F076` | S | `magnet` | `"\xEF\x81\xB6"` |
| `U+F077` | S | `chevron-up` | `"\xEF\x81\xB7"` |
| `U+F078` | S | `chevron-down` | `"\xEF\x81\xB8"` |
| `U+F079` | S | `retweet` | `"\xEF\x81\xB9"` |
| `U+F07B` | S, R | `folder` | `"\xEF\x81\xBB"` |
| `U+F07C` | S, R | `folder-open` | `"\xEF\x81\xBC"` |
| `U+F080` | R | `chart-bar` | `"\xEF\x82\x80"` |
| `U+F084` | S | `key` | `"\xEF\x82\x84"` |
| `U+F085` | S | `gears` | `"\xEF\x82\x85"` |
| `U+F086` | R | `comments` | `"\xEF\x82\x86"` |
| `U+F087` | R | `thumbs-up` | `"\xEF\x82\x87"` |
| `U+F088` | R | `thumbs-down` | `"\xEF\x82\x88"` |
| `U+F089` | R | `star-half` | `"\xEF\x82\x89"` |
| `U+F08A` | R | `heart` | `"\xEF\x82\x8A"` |
| `U+F08E` | S | `arrow-up-right-from-square` | `"\xEF\x82\x8E"` |
| `U+F093` | S | `upload` | `"\xEF\x82\x93"` |
| `U+F094` | R | `lemon` | `"\xEF\x82\x94"` |
| `U+F095` | S | `phone` | `"\xEF\x82\x95"` |
| `U+F096` | S, R | `square` | `"\xEF\x82\x96"` |
| `U+F097` | R | `bookmark` | `"\xEF\x82\x97"` |
| `U+F098` | S | `square-phone` | `"\xEF\x82\x98"` |
| `U+F09C` | S | `unlock` | `"\xEF\x82\x9C"` |
| `U+F09D` | R | `credit-card` | `"\xEF\x82\x9D"` |
| `U+F09E` | S | `rss` | `"\xEF\x82\x9E"` |
| `U+F0A0` | R | `hard-drive` | `"\xEF\x82\xA0"` |
| `U+F0A2` | S, R | `bell` | `"\xEF\x82\xA2"` |
| `U+F0A4` | R | `hand-point-right` | `"\xEF\x82\xA4"` |
| `U+F0A5` | R | `hand-point-left` | `"\xEF\x82\xA5"` |
| `U+F0A6` | R | `hand-point-up` | `"\xEF\x82\xA6"` |
| `U+F0A7` | R | `hand-point-down` | `"\xEF\x82\xA7"` |
| `U+F0A8` | S | `circle-arrow-left` | `"\xEF\x82\xA8"` |
| `U+F0A9` | S | `circle-arrow-right` | `"\xEF\x82\xA9"` |
| `U+F0AA` | S | `circle-arrow-up` | `"\xEF\x82\xAA"` |
| `U+F0AB` | S | `circle-arrow-down` | `"\xEF\x82\xAB"` |
| `U+F0AC` | S | `globe` | `"\xEF\x82\xAC"` |
| `U+F0AD` | S | `wrench` | `"\xEF\x82\xAD"` |
| `U+F0AE` | S | `list-check` | `"\xEF\x82\xAE"` |
| `U+F0B0` | S | `filter` | `"\xEF\x82\xB0"` |
| `U+F0C0` | S | `users` | `"\xEF\x83\x80"` |
| `U+F0C1` | S | `link` | `"\xEF\x83\x81"` |
| `U+F0C2` | S, R | `cloud` | `"\xEF\x83\x82"` |
| `U+F0C3` | S | `flask` | `"\xEF\x83\x83"` |
| `U+F0C4` | S | `scissors` | `"\xEF\x83\x84"` |
| `U+F0C5` | S, R | `copy` | `"\xEF\x83\x85"` |
| `U+F0C7` | S, R | `floppy-disk` | `"\xEF\x83\x87"` |
| `U+F0C8` | S, R | `square` | `"\xEF\x83\x88"` |
| `U+F0C9` | S | `bars` | `"\xEF\x83\x89"` |
| `U+F0CE` | S | `table` | `"\xEF\x83\x8E"` |
| `U+F0D1` | R | `truck` | `"\xEF\x83\x91"` |
| `U+F0E0` | S, R | `envelope` | `"\xEF\x83\xA0"` |
| `U+F0E2` | S | `arrow-rotate-left` | `"\xEF\x83\xA2"` |
| `U+F0E5` | R | `comment` | `"\xEF\x83\xA5"` |
| `U+F0E6` | R | `comments` | `"\xEF\x83\xA6"` |
| `U+F0E7` | S | `bolt` | `"\xEF\x83\xA7"` |
| `U+F0EA` | S, R | `paste` | `"\xEF\x83\xAA"` |
| `U+F0EB` | R | `lightbulb` | `"\xEF\x83\xAB"` |
| `U+F0ED` | S | `cloud-arrow-down` | `"\xEF\x83\xAD"` |
| `U+F0EE` | S | `cloud-arrow-up` | `"\xEF\x83\xAE"` |
| `U+F0F3` | S, R | `bell` | `"\xEF\x83\xB3"` |
| `U+F0F6` | R | `file-lines` | `"\xEF\x83\xB6"` |
| `U+F0F7` | R | `building` | `"\xEF\x83\xB7"` |
| `U+F0F8` | R | `hospital` | `"\xEF\x83\xB8"` |
| `U+F0FE` | S, R | `square-plus` | `"\xEF\x83\xBE"` |
| `U+F10C` | S, R | `circle` | `"\xEF\x84\x8C"` |
| `U+F111` | R | `circle` | `"\xEF\x84\x91"` |
| `U+F114` | R | `folder` | `"\xEF\x84\x94"` |
| `U+F115` | S, R | `folder-open` | `"\xEF\x84\x95"` |
| `U+F118` | R | `face-smile` | `"\xEF\x84\x98"` |
| `U+F119` | R | `face-frown` | `"\xEF\x84\x99"` |
| `U+F11A` | R | `face-meh` | `"\xEF\x84\x9A"` |
| `U+F11C` | S, R | `keyboard` | `"\xEF\x84\x9C"` |
| `U+F11D` | R | `flag` | `"\xEF\x84\x9D"` |
| `U+F120` | S | `terminal` | `"\xEF\x84\xA0"` |
| `U+F121` | S | `code` | `"\xEF\x84\xA1"` |
| `U+F123` | R | `star-half` | `"\xEF\x84\xA3"` |
| `U+F124` | S | `location-arrow` | `"\xEF\x84\xA4"` |
| `U+F129` | S | `info` | `"\xEF\x84\xA9"` |
| `U+F130` | S | `microphone` | `"\xEF\x84\xB0"` |
| `U+F131` | S | `microphone-slash` | `"\xEF\x84\xB1"` |
| `U+F133` | R | `calendar` | `"\xEF\x84\xB3"` |
| `U+F137` | S | `circle-chevron-left` | `"\xEF\x84\xB7"` |
| `U+F138` | S | `circle-chevron-right` | `"\xEF\x84\xB8"` |
| `U+F139` | S | `circle-chevron-up` | `"\xEF\x84\xB9"` |
| `U+F13A` | S | `circle-chevron-down` | `"\xEF\x84\xBA"` |
| `U+F13E` | S | `unlock-keyhole` | `"\xEF\x84\xBE"` |
| `U+F143` | S | `square-rss` | `"\xEF\x85\x83"` |
| `U+F144` | S, R | `circle-play` | `"\xEF\x85\x84"` |
| `U+F146` | S, R | `square-minus` | `"\xEF\x85\x86"` |
| `U+F147` | S, R | `square-minus` | `"\xEF\x85\x87"` |
| `U+F14A` | S, R | `square-check` | `"\xEF\x85\x8A"` |
| `U+F14B` | S | `square-pen` | `"\xEF\x85\x8B"` |
| `U+F14C` | S | `square-arrow-up-right` | `"\xEF\x85\x8C"` |
| `U+F14D` | S, R | `share-from-square` | `"\xEF\x85\x8D"` |
| `U+F14E` | R | `compass` | `"\xEF\x85\x8E"` |
| `U+F150` | S, R | `square-caret-down` | `"\xEF\x85\x90"` |
| `U+F151` | S, R | `square-caret-up` | `"\xEF\x85\x91"` |
| `U+F152` | S, R | `square-caret-right` | `"\xEF\x85\x92"` |
| `U+F15B` | S, R | `file` | `"\xEF\x85\x9B"` |
| `U+F15C` | R | `file-lines` | `"\xEF\x85\x9C"` |
| `U+F164` | R | `thumbs-up` | `"\xEF\x85\xA4"` |
| `U+F165` | R | `thumbs-down` | `"\xEF\x85\xA5"` |
| `U+F185` | S, R | `sun` | `"\xEF\x86\x85"` |
| `U+F186` | S, R | `moon` | `"\xEF\x86\x86"` |
| `U+F188` | S | `bug` | `"\xEF\x86\x88"` |
| `U+F18E` | R | `circle-right` | `"\xEF\x86\x8E"` |
| `U+F190` | R | `circle-left` | `"\xEF\x86\x90"` |
| `U+F191` | S, R | `square-caret-left` | `"\xEF\x86\x91"` |
| `U+F192` | R | `circle-dot` | `"\xEF\x86\x92"` |
| `U+F196` | S, R | `square-plus` | `"\xEF\x86\x96"` |
| `U+F199` | S | `square-envelope` | `"\xEF\x86\x99"` |
| `U+F1AD` | R | `building` | `"\xEF\x86\xAD"` |
| `U+F1C1` | R | `file-pdf` | `"\xEF\x87\x81"` |
| `U+F1C2` | R | `file-word` | `"\xEF\x87\x82"` |
| `U+F1C3` | R | `file-excel` | `"\xEF\x87\x83"` |
| `U+F1C4` | S, R | `file-powerpoint` | `"\xEF\x87\x84"` |
| `U+F1C5` | R | `file-image` | `"\xEF\x87\x85"` |
| `U+F1C6` | R | `file-zipper` | `"\xEF\x87\x86"` |
| `U+F1C7` | R | `file-audio` | `"\xEF\x87\x87"` |
| `U+F1C8` | R | `file-video` | `"\xEF\x87\x88"` |
| `U+F1C9` | S, R | `file-code` | `"\xEF\x87\x89"` |
| `U+F1CD` | R | `life-ring` | `"\xEF\x87\x8D"` |
| `U+F1D8` | R | `paper-plane` | `"\xEF\x87\x98"` |
| `U+F1D9` | R | `paper-plane` | `"\xEF\x87\x99"` |
| `U+F1DA` | S | `clock-rotate-left` | `"\xEF\x87\x9A"` |
| `U+F1DB` | R | `circle` | `"\xEF\x87\x9B"` |
| `U+F1DE` | S | `sliders` | `"\xEF\x87\x9E"` |
| `U+F1E1` | S | `square-share-nodes` | `"\xEF\x87\xA1"` |
| `U+F1E3` | R | `futbol` | `"\xEF\x87\xA3"` |
| `U+F1E6` | S | `plug` | `"\xEF\x87\xA6"` |
| `U+F1EA` | R | `newspaper` | `"\xEF\x87\xAA"` |
| `U+F1EB` | S | `wifi` | `"\xEF\x87\xAB"` |
| `U+F1F6` | R | `bell-slash` | `"\xEF\x87\xB6"` |
| `U+F1F7` | R | `bell-slash` | `"\xEF\x87\xB7"` |
| `U+F1F8` | S | `trash` | `"\xEF\x87\xB8"` |
| `U+F1F9` | R | `copyright` | `"\xEF\x87\xB9"` |
| `U+F1FB` | S | `eye-dropper` | `"\xEF\x87\xBB"` |
| `U+F201` | S | `chart-line` | `"\xEF\x88\x81"` |
| `U+F20A` | R | `closed-captioning` | `"\xEF\x88\x8A"` |
| `U+F234` | S | `user-plus` | `"\xEF\x88\xB4"` |
| `U+F235` | S | `user-xmark` | `"\xEF\x88\xB5"` |
| `U+F238` | S | `train` | `"\xEF\x88\xB8"` |
| `U+F240` | S | `battery-full` | `"\xEF\x89\x80"` |
| `U+F241` | S | `battery-three-quarters` | `"\xEF\x89\x81"` |
| `U+F242` | S | `battery-half` | `"\xEF\x89\x82"` |
| `U+F243` | S | `battery-quarter` | `"\xEF\x89\x83"` |
| `U+F244` | S | `battery-empty` | `"\xEF\x89\x84"` |
| `U+F247` | R | `object-group` | `"\xEF\x89\x87"` |
| `U+F248` | R | `object-ungroup` | `"\xEF\x89\x88"` |
| `U+F249` | R | `note-sticky` | `"\xEF\x89\x89"` |
| `U+F24A` | R | `note-sticky` | `"\xEF\x89\x8A"` |
| `U+F24D` | R | `clone` | `"\xEF\x89\x8D"` |
| `U+F24E` | S | `scale-balanced` | `"\xEF\x89\x8E"` |
| `U+F250` | R | `hourglass` | `"\xEF\x89\x90"` |
| `U+F252` | R | `hourglass-half` | `"\xEF\x89\x92"` |
| `U+F254` | R | `hourglass` | `"\xEF\x89\x94"` |
| `U+F255` | R | `hand-back-fist` | `"\xEF\x89\x95"` |
| `U+F256` | R | `hand` | `"\xEF\x89\x96"` |
| `U+F257` | R | `hand-scissors` | `"\xEF\x89\x97"` |
| `U+F258` | R | `hand-lizard` | `"\xEF\x89\x98"` |
| `U+F259` | R | `hand-spock` | `"\xEF\x89\x99"` |
| `U+F25A` | R | `hand-pointer` | `"\xEF\x89\x9A"` |
| `U+F25B` | R | `hand-peace` | `"\xEF\x89\x9B"` |
| `U+F25D` | R | `registered` | `"\xEF\x89\x9D"` |
| `U+F271` | S, R | `calendar-plus` | `"\xEF\x89\xB1"` |
| `U+F272` | S, R | `calendar-minus` | `"\xEF\x89\xB2"` |
| `U+F273` | S, R | `calendar-xmark` | `"\xEF\x89\xB3"` |
| `U+F274` | S, R | `calendar-check` | `"\xEF\x89\xB4"` |
| `U+F276` | S | `map-pin` | `"\xEF\x89\xB6"` |
| `U+F278` | S, R | `map` | `"\xEF\x89\xB8"` |
| `U+F279` | S, R | `map` | `"\xEF\x89\xB9"` |
| `U+F27A` | R | `message` | `"\xEF\x89\xBA"` |
| `U+F27B` | R | `comment-dots` | `"\xEF\x89\xBB"` |
| `U+F283` | R | `credit-card` | `"\xEF\x8A\x83"` |
| `U+F28B` | S, R | `circle-pause` | `"\xEF\x8A\x8B"` |
| `U+F28C` | S, R | `circle-pause` | `"\xEF\x8A\x8C"` |
| `U+F28D` | S, R | `circle-stop` | `"\xEF\x8A\x8D"` |
| `U+F28E` | S, R | `circle-stop` | `"\xEF\x8A\x8E"` |
| `U+F29C` | R | `circle-question` | `"\xEF\x8A\x9C"` |
| `U+F2A0` | S | `phone-volume` | `"\xEF\x8A\xA0"` |
| `U+F2B4` | R | `font-awesome` | `"\xEF\x8A\xB4"` |
| `U+F2B5` | R | `handshake` | `"\xEF\x8A\xB5"` |
| `U+F2B6` | S, R | `envelope-open` | `"\xEF\x8A\xB6"` |
| `U+F2B7` | S, R | `envelope-open` | `"\xEF\x8A\xB7"` |
| `U+F2B9` | R | `address-book` | `"\xEF\x8A\xB9"` |
| `U+F2BA` | R | `address-book` | `"\xEF\x8A\xBA"` |
| `U+F2BB` | R | `address-card` | `"\xEF\x8A\xBB"` |
| `U+F2BC` | R | `address-card` | `"\xEF\x8A\xBC"` |
| `U+F2BD` | S, R | `circle-user` | `"\xEF\x8A\xBD"` |
| `U+F2BE` | S, R | `circle-user` | `"\xEF\x8A\xBE"` |
| `U+F2C0` | S, R | `user` | `"\xEF\x8B\x80"` |
| `U+F2C1` | R | `id-badge` | `"\xEF\x8B\x81"` |
| `U+F2C2` | R | `id-card` | `"\xEF\x8B\x82"` |
| `U+F2C3` | R | `id-card` | `"\xEF\x8B\x83"` |
| `U+F2C9` | S | `temperature-half` | `"\xEF\x8B\x89"` |
| `U+F2D0` | R | `window-maximize` | `"\xEF\x8B\x90"` |
| `U+F2D1` | R | `window-minimize` | `"\xEF\x8B\x91"` |
| `U+F2D2` | R | `window-restore` | `"\xEF\x8B\x92"` |
| `U+F2D3` | S | `square-xmark` | `"\xEF\x8B\x93"` |
| `U+F2D4` | R | `rectangle-xmark` | `"\xEF\x8B\x94"` |
| `U+F2DB` | S | `microchip` | `"\xEF\x8B\x9B"` |
| `U+F2DC` | R | `snowflake` | `"\xEF\x8B\x9C"` |
| `U+F2ED` | S, R | `trash-can` | `"\xEF\x8B\xAD"` |
| `U+F302` | R | `images` | `"\xEF\x8C\x82"` |
| `U+F303` | S | `pencil` | `"\xEF\x8C\x83"` |
| `U+F304` | S | `pen` | `"\xEF\x8C\x84"` |
| `U+F31C` | S | `file-pen` | `"\xEF\x8C\x9C"` |
| `U+F328` | R | `clipboard` | `"\xEF\x8C\xA8"` |
| `U+F332` | R | `camera` | `"\xEF\x8C\xB2"` |
| `U+F34E` | S, R | `alarm-clock` | `"\xEF\x8D\x8E"` |
| `U+F358` | R | `circle-down` | `"\xEF\x8D\x98"` |
| `U+F359` | R | `circle-left` | `"\xEF\x8D\x99"` |
| `U+F35A` | R | `circle-right` | `"\xEF\x8D\x9A"` |
| `U+F35B` | R | `circle-up` | `"\xEF\x8D\x9B"` |
| `U+F381` | S | `cloud-arrow-down` | `"\xEF\x8E\x81"` |
| `U+F382` | S | `cloud-arrow-up` | `"\xEF\x8E\x82"` |
| `U+F3A5` | R | `gem` | `"\xEF\x8E\xA5"` |
| `U+F3C1` | S | `lock-open` | `"\xEF\x8F\x81"` |
| `U+F3C9` | S | `microphone-lines` | `"\xEF\x8F\x89"` |
| `U+F3D1` | R | `money-bill-1` | `"\xEF\x8F\x91"` |
| `U+F3FA` | S | `tablet-screen-button` | `"\xEF\x8F\xBA"` |
| `U+F406` | S, R | `user` | `"\xEF\x90\x86"` |
| `U+F410` | R | `rectangle-xmark` | `"\xEF\x90\x90"` |
| `U+F425` | R | `font-awesome` | `"\xEF\x90\xA5"` |
| `U+F43A` | R | `chess-bishop` | `"\xEF\x90\xBA"` |
| `U+F43F` | R | `chess-king` | `"\xEF\x90\xBF"` |
| `U+F441` | R | `chess-knight` | `"\xEF\x91\x81"` |
| `U+F443` | R | `chess-pawn` | `"\xEF\x91\x83"` |
| `U+F445` | R | `chess-queen` | `"\xEF\x91\x85"` |
| `U+F447` | R | `chess-rook` | `"\xEF\x91\x87"` |
| `U+F45C` | R | `square-full` | `"\xEF\x91\x9C"` |
| `U+F46A` | S | `fire-flame-simple` | `"\xEF\x91\xAA"` |
| `U+F478` | S | `file-waveform` | `"\xEF\x91\xB8"` |
| `U+F47D` | R | `hospital` | `"\xEF\x91\xBD"` |
| `U+F491` | S | `thermometer` | `"\xEF\x92\x91"` |
| `U+F4AD` | R | `comment-dots` | `"\xEF\x92\xAD"` |
| `U+F4C6` | R | `handshake` | `"\xEF\x93\x86"` |
| `U+F4DA` | R | `face-smile-wink` | `"\xEF\x93\x9A"` |
| `U+F4E6` | R | `font-awesome` | `"\xEF\x93\xA6"` |
| `U+F4FC` | S | `user-check` | `"\xEF\x93\xBC"` |
| `U+F4FD` | S | `user-clock` | `"\xEF\x93\xBD"` |
| `U+F4FE` | S | `user-gear` | `"\xEF\x93\xBE"` |
| `U+F4FF` | S | `user-pen` | `"\xEF\x93\xBF"` |
| `U+F502` | S | `user-lock` | `"\xEF\x94\x82"` |
| `U+F503` | S | `user-minus` | `"\xEF\x94\x83"` |
| `U+F505` | S | `user-shield` | `"\xEF\x94\x85"` |
| `U+F509` | S | `users-gear` | `"\xEF\x94\x89"` |
| `U+F515` | S | `scale-unbalanced` | `"\xEF\x94\x95"` |
| `U+F516` | S | `scale-unbalanced-flip` | `"\xEF\x94\x96"` |
| `U+F539` | S | `microphone-lines-slash` | `"\xEF\x94\xB9"` |
| `U+F556` | R | `face-angry` | `"\xEF\x95\x96"` |
| `U+F55A` | S | `delete-left` | `"\xEF\x95\x9A"` |
| `U+F567` | R | `face-dizzy` | `"\xEF\x95\xA7"` |
| `U+F56D` | S | `file-arrow-down` | `"\xEF\x95\xAD"` |
| `U+F574` | S | `file-arrow-up` | `"\xEF\x95\xB4"` |
| `U+F579` | R | `face-flushed` | `"\xEF\x95\xB9"` |
| `U+F57A` | R | `face-frown-open` | `"\xEF\x95\xBA"` |
| `U+F57F` | R | `face-grimace` | `"\xEF\x95\xBF"` |
| `U+F580` | R | `face-grin` | `"\xEF\x96\x80"` |
| `U+F581` | R | `face-grin-wide` | `"\xEF\x96\x81"` |
| `U+F582` | R | `face-grin-beam` | `"\xEF\x96\x82"` |
| `U+F583` | R | `face-grin-beam-sweat` | `"\xEF\x96\x83"` |
| `U+F584` | R | `face-grin-hearts` | `"\xEF\x96\x84"` |
| `U+F585` | R | `face-grin-squint` | `"\xEF\x96\x85"` |
| `U+F586` | R | `face-grin-squint-tears` | `"\xEF\x96\x86"` |
| `U+F587` | R | `face-grin-stars` | `"\xEF\x96\x87"` |
| `U+F588` | R | `face-grin-tears` | `"\xEF\x96\x88"` |
| `U+F589` | R | `face-grin-tongue` | `"\xEF\x96\x89"` |
| `U+F58A` | R | `face-grin-tongue-squint` | `"\xEF\x96\x8A"` |
| `U+F58B` | R | `face-grin-tongue-wink` | `"\xEF\x96\x8B"` |
| `U+F58C` | R | `face-grin-wink` | `"\xEF\x96\x8C"` |
| `U+F58F` | R | `headphones` | `"\xEF\x96\x8F"` |
| `U+F596` | R | `face-kiss` | `"\xEF\x96\x96"` |
| `U+F597` | R | `face-kiss-beam` | `"\xEF\x96\x97"` |
| `U+F598` | R | `face-kiss-wink-heart` | `"\xEF\x96\x98"` |
| `U+F599` | R | `face-laugh` | `"\xEF\x96\x99"` |
| `U+F59A` | R | `face-laugh-beam` | `"\xEF\x96\x9A"` |
| `U+F59B` | R | `face-laugh-squint` | `"\xEF\x96\x9B"` |
| `U+F59C` | R | `face-laugh-wink` | `"\xEF\x96\x9C"` |
| `U+F5A4` | R | `face-meh-blank` | `"\xEF\x96\xA4"` |
| `U+F5A5` | R | `face-rolling-eyes` | `"\xEF\x96\xA5"` |
| `U+F5B3` | R | `face-sad-cry` | `"\xEF\x96\xB3"` |
| `U+F5B4` | R | `face-sad-tear` | `"\xEF\x96\xB4"` |
| `U+F5B8` | R | `face-smile-beam` | `"\xEF\x96\xB8"` |
| `U+F5C0` | R | `star-half-stroke` | `"\xEF\x97\x80"` |
| `U+F5C2` | R | `face-surprise` | `"\xEF\x97\x82"` |
| `U+F5C8` | R | `face-tired` | `"\xEF\x97\x88"` |
| `U+F5D2` | S | `atom` | `"\xEF\x97\x92"` |
| `U+F5DC` | S | `brain` | `"\xEF\x97\x9C"` |
| `U+F624` | S | `gauge` | `"\xEF\x98\xA4"` |
| `U+F625` | S | `gauge-high` | `"\xEF\x98\xA5"` |
| `U+F654` | S | `cross` | `"\xEF\x99\x94"` |
| `U+F658` | S | `envelope-open-text` | `"\xEF\x99\x98"` |
| `U+F65D` | S | `folder-minus` | `"\xEF\x99\x9D"` |
| `U+F65E` | S | `folder-plus` | `"\xEF\x99\x9E"` |
| `U+F662` | S | `filter-circle-dollar` | `"\xEF\x99\xA2"` |
| `U+F6A9` | S | `volume-xmark` | `"\xEF\x9A\xA9"` |
| `U+F6C3` | S | `cloud-moon` | `"\xEF\x9B\x83"` |
| `U+F6C4` | S | `cloud-sun` | `"\xEF\x9B\x84"` |
| `U+F72E` | S | `wind` | `"\xEF\x9C\xAE"` |
| `U+F73B` | S | `cloud-meatball` | `"\xEF\x9C\xBB"` |
| `U+F73C` | S | `cloud-moon-rain` | `"\xEF\x9C\xBC"` |
| `U+F73D` | S | `cloud-rain` | `"\xEF\x9C\xBD"` |
| `U+F740` | S | `cloud-showers-heavy` | `"\xEF\x9D\x80"` |
| `U+F743` | S | `cloud-sun-rain` | `"\xEF\x9D\x83"` |
| `U+F76C` | S | `cloud-bolt` | `"\xEF\x9D\xAC"` |
| `U+F773` | S | `water` | `"\xEF\x9D\xB3"` |
| `U+F7C2` | S | `sd-card` | `"\xEF\x9F\x82"` |
| `U+F7E4` | S | `fire-flame-curved` | `"\xEF\x9F\xA4"` |
| `U+F80A` | S, R | `house` | `"\xEF\xA0\x8A"` |
| `U+F80C` | S, R | `house` | `"\xEF\xA0\x8C"` |
| `U+F829` | S | `trash-arrow-up` | `"\xEF\xA0\xA9"` |
| `U+F82A` | S | `trash-can-arrow-up` | `"\xEF\xA0\xAA"` |
| `U+F83E` | S | `wave-square` | `"\xEF\xA0\xBE"` |
| `U+F87B` | S | `square-phone-flip` | `"\xEF\xA1\xBB"` |
| `U+F8D7` | S | `radio` | `"\xEF\xA3\x97"` |

---

## 3. Lucide (`icon_lucide_regular`) — 300 icons

| Codepoint | Semantic Name | C UTF-8 Literal |
| :--- | :--- | :--- |
| `U+E038` | `activity` | `"\xEE\x80\xB8"` |
| `U+E03A` | `alarm-clock` | `"\xEE\x80\xBA"` |
| `U+E04F` | `award` | `"\xEE\x81\x8F"` |
| `U+E053` | `battery` | `"\xEE\x81\x93"` |
| `U+E054` | `battery-charging` | `"\xEE\x81\x94"` |
| `U+E055` | `battery-full` | `"\xEE\x81\x95"` |
| `U+E056` | `battery-low` | `"\xEE\x81\x96"` |
| `U+E057` | `battery-medium` | `"\xEE\x81\x97"` |
| `U+E059` | `bell` | `"\xEE\x81\x99"` |
| `U+E05C` | `bluetooth` | `"\xEE\x81\x9C"` |
| `U+E05E` | `book` | `"\xEE\x81\x9E"` |
| `U+E063` | `calendar` | `"\xEE\x81\xA3"` |
| `U+E06C` | `check` | `"\xEE\x81\xAC"` |
| `U+E06D` | `chevron-down` | `"\xEE\x81\xAD"` |
| `U+E06E` | `chevron-left` | `"\xEE\x81\xAE"` |
| `U+E06F` | `chevron-right` | `"\xEE\x81\xAF"` |
| `U+E070` | `chevron-up` | `"\xEE\x81\xB0"` |
| `U+E072` | `chevrons-left` | `"\xEE\x81\xB2"` |
| `U+E073` | `chevrons-right` | `"\xEE\x81\xB3"` |
| `U+E074` | `chevrons-up` | `"\xEE\x81\xB4"` |
| `U+E077` | `alert-circle` | `"\xEE\x81\xB7"` |
| `U+E07C` | `check-circle` | `"\xEE\x81\xBC"` |
| `U+E07E` | `minus-circle` | `"\xEE\x81\xBE"` |
| `U+E07F` | `pause-circle` | `"\xEE\x81\xBF"` |
| `U+E080` | `play-circle` | `"\xEE\x82\x80"` |
| `U+E081` | `plus-circle` | `"\xEE\x82\x81"` |
| `U+E083` | `stop-circle` | `"\xEE\x82\x83"` |
| `U+E087` | `clock` | `"\xEE\x82\x87"` |
| `U+E088` | `cloud` | `"\xEE\x82\x88"` |
| `U+E089` | `download-cloud` | `"\xEE\x82\x89"` |
| `U+E08A` | `cloud-drizzle` | `"\xEE\x82\x8A"` |
| `U+E08B` | `cloud-hail` | `"\xEE\x82\x8B"` |
| `U+E08C` | `cloud-lightning` | `"\xEE\x82\x8C"` |
| `U+E08D` | `cloud-off` | `"\xEE\x82\x8D"` |
| `U+E08E` | `cloud-rain` | `"\xEE\x82\x8E"` |
| `U+E08F` | `cloud-rain-wind` | `"\xEE\x82\x8F"` |
| `U+E090` | `cloud-snow` | `"\xEE\x82\x90"` |
| `U+E091` | `upload-cloud` | `"\xEE\x82\x91"` |
| `U+E09E` | `copy` | `"\xEE\x82\x9E"` |
| `U+E0A9` | `cpu` | `"\xEE\x82\xA9"` |
| `U+E0AD` | `database` | `"\xEE\x82\xAD"` |
| `U+E0B4` | `droplet` | `"\xEE\x82\xB4"` |
| `U+E0B5` | `droplets` | `"\xEE\x82\xB5"` |
| `U+E0BA` | `eye` | `"\xEE\x82\xBA"` |
| `U+E0C1` | `file-check` | `"\xEE\x83\x81"` |
| `U+E0C2` | `file-check-2` | `"\xEE\x83\x82"` |
| `U+E0C3` | `file-code` | `"\xEE\x83\x83"` |
| `U+E0C6` | `file-minus` | `"\xEE\x83\x86"` |
| `U+E0C7` | `file-minus-2` | `"\xEE\x83\x87"` |
| `U+E0C9` | `file-plus` | `"\xEE\x83\x89"` |
| `U+E0CA` | `file-plus-2` | `"\xEE\x83\x8A"` |
| `U+E0CB` | `file-search` | `"\xEE\x83\x8B"` |
| `U+E0D2` | `flame` | `"\xEE\x83\x92"` |
| `U+E0D8` | `folder-minus` | `"\xEE\x83\x98"` |
| `U+E0D9` | `folder-plus` | `"\xEE\x83\x99"` |
| `U+E0DF` | `gamepad-2` | `"\xEE\x83\x9F"` |
| `U+E0E5` | `git-pull-request` | `"\xEE\x83\xA5"` |
| `U+E0E8` | `globe` | `"\xEE\x83\xA8"` |
| `U+E0EB` | `grip-vertical` | `"\xEE\x83\xAB"` |
| `U+E0ED` | `hard-drive` | `"\xEE\x83\xAD"` |
| `U+E0F2` | `heart` | `"\xEE\x83\xB2"` |
| `U+E0F5` | `home` | `"\xEE\x83\xB5"` |
| `U+E0F6` | `image` | `"\xEE\x83\xB6"` |
| `U+E0F9` | `info` | `"\xEE\x83\xB9"` |
| `U+E0FC` | `japanese-yen` | `"\xEE\x83\xBC"` |
| `U+E10A` | `loader-2` | `"\xEE\x84\x8A"` |
| `U+E10B` | `lock` | `"\xEE\x84\x8B"` |
| `U+E10C` | `unlock` | `"\xEE\x84\x8C"` |
| `U+E111` | `map-pin` | `"\xEE\x84\x91"` |
| `U+E115` | `menu` | `"\xEE\x84\x95"` |
| `U+E11E` | `moon` | `"\xEE\x84\x9E"` |
| `U+E131` | `pen-tool` | `"\xEE\x84\xB1"` |
| `U+E140` | `power` | `"\xEE\x85\x80"` |
| `U+E142` | `radio` | `"\xEE\x85\x82"` |
| `U+E145` | `refresh-cw` | `"\xEE\x85\x85"` |
| `U+E148` | `rotate-ccw` | `"\xEE\x85\x88"` |
| `U+E14F` | `screen-share` | `"\xEE\x85\x8F"` |
| `U+E151` | `search` | `"\xEE\x85\x91"` |
| `U+E153` | `server` | `"\xEE\x85\x93"` |
| `U+E154` | `settings` | `"\xEE\x85\x94"` |
| `U+E158` | `shield` | `"\xEE\x85\x98"` |
| `U+E159` | `shield-ban` | `"\xEE\x85\x99"` |
| `U+E160` | `skip-forward` | `"\xEE\x85\xA0"` |
| `U+E162` | `sliders` | `"\xEE\x85\xA2"` |
| `U+E167` | `square` | `"\xEE\x85\xA7"` |
| `U+E16A` | `check-square` | `"\xEE\x85\xAA"` |
| `U+E16B` | `code-square` | `"\xEE\x85\xAB"` |
| `U+E171` | `minus-square` | `"\xEE\x85\xB1"` |
| `U+E172` | `pen-square` | `"\xEE\x85\xB2"` |
| `U+E173` | `plus-square` | `"\xEE\x85\xB3"` |
| `U+E178` | `sun` | `"\xEE\x85\xB8"` |
| `U+E179` | `sunrise` | `"\xEE\x85\xB9"` |
| `U+E17A` | `sunset` | `"\xEE\x85\xBA"` |
| `U+E17C` | `switch-camera` | `"\xEE\x85\xBC"` |
| `U+E181` | `terminal` | `"\xEE\x86\x81"` |
| `U+E182` | `align-center` | `"\xEE\x86\x82"` |
| `U+E186` | `thermometer` | `"\xEE\x86\x86"` |
| `U+E187` | `thermometer-snowflake` | `"\xEE\x86\x87"` |
| `U+E188` | `thermometer-sun` | `"\xEE\x86\x88"` |
| `U+E191` | `trending-up` | `"\xEE\x86\x91"` |
| `U+E193` | `alert-triangle` | `"\xEE\x86\x93"` |
| `U+E19D` | `unlink-2` | `"\xEE\x86\x9D"` |
| `U+E19F` | `user` | `"\xEE\x86\x9F"` |
| `U+E1A0` | `user-check` | `"\xEE\x86\xA0"` |
| `U+E1A1` | `user-minus` | `"\xEE\x86\xA1"` |
| `U+E1A2` | `user-plus` | `"\xEE\x86\xA2"` |
| `U+E1A8` | `voicemail` | `"\xEE\x86\xA8"` |
| `U+E1AA` | `volume-1` | `"\xEE\x86\xAA"` |
| `U+E1AB` | `volume-2` | `"\xEE\x86\xAB"` |
| `U+E1AE` | `wifi` | `"\xEE\x86\xAE"` |
| `U+E1B0` | `wind` | `"\xEE\x86\xB0"` |
| `U+E1B2` | `x` | `"\xEE\x86\xB2"` |
| `U+E1B4` | `zap` | `"\xEE\x86\xB4"` |
| `U+E1BF` | `gauge` | `"\xEE\x86\xBF"` |
| `U+E1D0` | `list-checks` | `"\xEE\x87\x90"` |
| `U+E1D8` | `laptop-2` | `"\xEE\x87\x98"` |
| `U+E1EC` | `alarm-check` | `"\xEE\x87\xAC"` |
| `U+E1ED` | `alarm-minus` | `"\xEE\x87\xAD"` |
| `U+E1EE` | `alarm-plus` | `"\xEE\x87\xAE"` |
| `U+E1F0` | `bell-minus` | `"\xEE\x87\xB0"` |
| `U+E1F1` | `bell-plus` | `"\xEE\x87\xB1"` |
| `U+E1F5` | `rotate-ccw-clock` | `"\xEE\x87\xB5"` |
| `U+E1F9` | `pencil` | `"\xEE\x87\xB9"` |
| `U+E1FA` | `mic-signal` | `"\xEE\x87\xBA"` |
| `U+E1FB` | `radio-receiver` | `"\xEE\x87\xBB"` |
| `U+E1FE` | `shield-alert` | `"\xEE\x87\xBE"` |
| `U+E1FF` | `shield-check` | `"\xEE\x87\xBF"` |
| `U+E200` | `shield-close` | `"\xEE\x88\x80"` |
| `U+E202` | `inspect` | `"\xEE\x88\x82"` |
| `U+E214` | `cloud-fog` | `"\xEE\x88\x94"` |
| `U+E215` | `cloud-moon` | `"\xEE\x88\x95"` |
| `U+E216` | `cloud-sun` | `"\xEE\x88\x96"` |
| `U+E217` | `cloudy` | `"\xEE\x88\x97"` |
| `U+E23B` | `alarm-clock-off` | `"\xEE\x88\xBB"` |
| `U+E23E` | `list-minus` | `"\xEE\x88\xBE"` |
| `U+E23F` | `list-plus` | `"\xEE\x88\xBF"` |
| `U+E247` | `folder-open` | `"\xEE\x89\x87"` |
| `U+E24B` | `clock-1` | `"\xEE\x89\x8B"` |
| `U+E24C` | `clock-10` | `"\xEE\x89\x8C"` |
| `U+E24D` | `clock-11` | `"\xEE\x89\x8D"` |
| `U+E24E` | `clock-12` | `"\xEE\x89\x8E"` |
| `U+E24F` | `clock-2` | `"\xEE\x89\x8F"` |
| `U+E250` | `clock-3` | `"\xEE\x89\x90"` |
| `U+E251` | `clock-4` | `"\xEE\x89\x91"` |
| `U+E252` | `clock-5` | `"\xEE\x89\x92"` |
| `U+E253` | `clock-6` | `"\xEE\x89\x93"` |
| `U+E254` | `clock-7` | `"\xEE\x89\x94"` |
| `U+E255` | `clock-8` | `"\xEE\x89\x95"` |
| `U+E256` | `clock-9` | `"\xEE\x89\x96"` |
| `U+E299` | `sun-dim` | `"\xEE\x8A\x99"` |
| `U+E2A6` | `map-pin-off` | `"\xEE\x8A\xA6"` |
| `U+E2B1` | `sun-medium` | `"\xEE\x8A\xB1"` |
| `U+E2B2` | `sun-moon` | `"\xEE\x8A\xB2"` |
| `U+E2BC` | `calendar-plus` | `"\xEE\x8A\xBC"` |
| `U+E2FA` | `cloud-moon-rain` | `"\xEE\x8B\xBA"` |
| `U+E2FB` | `cloud-sun-rain` | `"\xEE\x8B\xBB"` |
| `U+E304` | `calendar-clock` | `"\xEE\x8C\x84"` |
| `U+E30A` | `cloud-cog` | `"\xEE\x8C\x8A"` |
| `U+E315` | `file-clock` | `"\xEE\x8C\x95"` |
| `U+E316` | `file-cog-2` | `"\xEE\x8C\x96"` |
| `U+E319` | `file-warning` | `"\xEE\x8C\x99"` |
| `U+E31D` | `file-key-2` | `"\xEE\x8C\x9D"` |
| `U+E31E` | `file-lock-2` | `"\xEE\x8C\x9E"` |
| `U+E31F` | `file-edit` | `"\xEE\x8C\x9F"` |
| `U+E324` | `file-search-2` | `"\xEE\x8C\xA4"` |
| `U+E325` | `file-volume-2` | `"\xEE\x8C\xA5"` |
| `U+E327` | `file-symlink` | `"\xEE\x8C\xA7"` |
| `U+E328` | `file-terminal` | `"\xEE\x8C\xA8"` |
| `U+E32C` | `file-volume` | `"\xEE\x8C\xAC"` |
| `U+E32E` | `folder-check` | `"\xEE\x8C\xAE"` |
| `U+E32F` | `folder-clock` | `"\xEE\x8C\xAF"` |
| `U+E331` | `folder-cog-2` | `"\xEE\x8C\xB1"` |
| `U+E335` | `folder-key` | `"\xEE\x8C\xB5"` |
| `U+E336` | `folder-lock` | `"\xEE\x8C\xB6"` |
| `U+E338` | `folder-edit` | `"\xEE\x8C\xB8"` |
| `U+E342` | `user-cog` | `"\xEE\x8D\x82"` |
| `U+E356` | `usb` | `"\xEE\x8D\x96"` |
| `U+E361` | `mail-check` | `"\xEE\x8D\xA1"` |
| `U+E362` | `mail-minus` | `"\xEE\x8D\xA2"` |
| `U+E363` | `mail-open` | `"\xEE\x8D\xA3"` |
| `U+E364` | `mail-plus` | `"\xEE\x8D\xA4"` |
| `U+E366` | `mail-search` | `"\xEE\x8D\xA6"` |
| `U+E367` | `mail-warning` | `"\xEE\x8D\xA7"` |
| `U+E372` | `sun-snow` | `"\xEE\x8D\xB2"` |
| `U+E37A` | `microwave` | `"\xEE\x8D\xBA"` |
| `U+E3AC` | `battery-warning` | `"\xEE\x8E\xAC"` |
| `U+E3C8` | `brain-cog` | `"\xEE\x8F\x88"` |
| `U+E3FB` | `copy-check` | `"\xEE\x8F\xBB"` |
| `U+E3FC` | `copy-minus` | `"\xEE\x8F\xBC"` |
| `U+E3FD` | `copy-plus` | `"\xEE\x8F\xBD"` |
| `U+E40C` | `message-square-plus` | `"\xEE\x90\x8C"` |
| `U+E453` | `menu-square` | `"\xEE\x91\x93"` |
| `U+E45E` | `file-code-2` | `"\xEE\x91\x9E"` |
| `U+E460` | `list-filter` | `"\xEE\x91\xA0"` |
| `U+E461` | `user-circle` | `"\xEE\x91\xA1"` |
| `U+E465` | `user-square` | `"\xEE\x91\xA5"` |
| `U+E469` | `user-check-2` | `"\xEE\x91\xA9"` |
| `U+E46A` | `user-cog-2` | `"\xEE\x91\xAA"` |
| `U+E46B` | `user-minus-2` | `"\xEE\x91\xAB"` |
| `U+E46C` | `user-plus-2` | `"\xEE\x91\xAC"` |
| `U+E481` | `play-square` | `"\xEE\x92\x81"` |
| `U+E485` | `monitor-play` | `"\xEE\x92\x85"` |
| `U+E486` | `monitor-stop` | `"\xEE\x92\x86"` |
| `U+E4A4` | `key-square` | `"\xEE\x92\xA4"` |
| `U+E4AA` | `search-check` | `"\xEE\x92\xAA"` |
| `U+E4AB` | `search-code` | `"\xEE\x92\xAB"` |
| `U+E4C9` | `folder-sync` | `"\xEE\x93\x89"` |
| `U+E4E1` | `gauge-circle` | `"\xEE\x93\xA1"` |
| `U+E4F0` | `pencil-line` | `"\xEE\x93\xB0"` |
| `U+E4F1` | `pencil-ruler` | `"\xEE\x93\xB1"` |
| `U+E50E` | `bug-play` | `"\xEE\x94\x8E"` |
| `U+E518` | `shield-minus` | `"\xEE\x94\x98"` |
| `U+E519` | `shield-plus` | `"\xEE\x94\x99"` |
| `U+E52A` | `layers-2` | `"\xEE\x94\xAA"` |
| `U+E531` | `lock-keyhole` | `"\xEE\x94\xB1"` |
| `U+E532` | `unlock-keyhole` | `"\xEE\x94\xB2"` |
| `U+E53D` | `map-pinned` | `"\xEE\x94\xBD"` |
| `U+E550` | `power-circle` | `"\xEE\x95\x90"` |
| `U+E551` | `power-square` | `"\xEE\x95\x91"` |
| `U+E562` | `message-circle-code` | `"\xEE\x95\xA2"` |
| `U+E567` | `message-circle-plus` | `"\xEE\x95\xA7"` |
| `U+E56A` | `message-circle-warning` | `"\xEE\x95\xAA"` |
| `U+E56C` | `message-square-code` | `"\xEE\x95\xAC"` |
| `U+E574` | `message-square-share` | `"\xEE\x95\xB4"` |
| `U+E576` | `message-square-warning` | `"\xEE\x95\xB6"` |
| `U+E579` | `user-search` | `"\xEE\x95\xB9"` |
| `U+E5A0` | `file-sliders` | `"\xEE\x96\xA0"` |
| `U+E5CD` | `globe-lock` | `"\xEE\x97\x8D"` |
| `U+E5ED` | `calendar-cog` | `"\xEE\x97\xAD"` |
| `U+E5EF` | `pencil-off` | `"\xEE\x97\xAF"` |
| `U+E5F0` | `house-plug` | `"\xEE\x97\xB0"` |
| `U+E5F1` | `house-plus` | `"\xEE\x97\xB1"` |
| `U+E5FA` | `list-check` | `"\xEE\x97\xBA"` |
| `U+E5FB` | `folder-code` | `"\xEE\x97\xBB"` |
| `U+E5FC` | `user-pen` | `"\xEE\x97\xBC"` |
| `U+E600` | `clock-arrow-down` | `"\xEE\x98\x80"` |
| `U+E601` | `clock-arrow-up` | `"\xEE\x98\x81"` |
| `U+E603` | `monitor-cog` | `"\xEE\x98\x83"` |
| `U+E60F` | `map-pin-check` | `"\xEE\x98\x8F"` |
| `U+E610` | `map-pin-check-inside` | `"\xEE\x98\x90"` |
| `U+E611` | `map-pin-minus` | `"\xEE\x98\x91"` |
| `U+E612` | `map-pin-minus-inside` | `"\xEE\x98\x92"` |
| `U+E613` | `map-pin-plus` | `"\xEE\x98\x93"` |
| `U+E614` | `map-pin-plus-inside` | `"\xEE\x98\x94"` |
| `U+E615` | `map-pin-x` | `"\xEE\x98\x95"` |
| `U+E61A` | `microchip` | `"\xEE\x98\x9A"` |
| `U+E61C` | `map-pin-house` | `"\xEE\x98\x9C"` |
| `U+E62A` | `clock-alert` | `"\xEE\x98\xAA"` |
| `U+E62C` | `message-square-lock` | `"\xEE\x98\xAC"` |
| `U+E62D` | `file-user` | `"\xEE\x98\xAD"` |
| `U+E62E` | `eye-closed` | `"\xEE\x98\xAE"` |
| `U+E633` | `cloud-alert` | `"\xEE\x98\xB3"` |
| `U+E639` | `list-filter-plus` | `"\xEE\x98\xB9"` |
| `U+E63C` | `house-wifi` | `"\xEE\x98\xBC"` |
| `U+E63E` | `battery-plus` | `"\xEE\x98\xBE"` |
| `U+E63F` | `map-plus` | `"\xEE\x98\xBF"` |
| `U+E647` | `shield-user` | `"\xEE\x99\x87"` |
| `U+E64A` | `clock-fading` | `"\xEE\x99\x8A"` |
| `U+E660` | `user-lock` | `"\xEE\x99\xA0"` |
| `U+E663` | `wifi-pen` | `"\xEE\x99\xA3"` |
| `U+E667` | `clock-plus` | `"\xEE\x99\xA7"` |
| `U+E66E` | `cloud-check` | `"\xEE\x99\xAE"` |
| `U+E674` | `wifi-cog` | `"\xEE\x99\xB4"` |
| `U+E681` | `wifi-sync` | `"\xEE\x9A\x81"` |
| `U+E684` | `square-pause` | `"\xEE\x9A\x84"` |
| `U+E685` | `square-stop` | `"\xEE\x9A\x85"` |
| `U+E686` | `map-minus` | `"\xEE\x9A\x86"` |
| `U+E699` | `monitor-cloud` | `"\xEE\x9A\x99"` |
| `U+E69E` | `clock-check` | `"\xEE\x9A\x9E"` |
| `U+E6BA` | `message-circle-check` | `"\xEE\x9A\xBA"` |
| `U+E6BB` | `message-square-check` | `"\xEE\x9A\xBB"` |
| `U+E6C8` | `user-key` | `"\xEE\x9B\x88"` |
| `U+E6DE` | `map-pin-search` | `"\xEE\x9B\x9E"` |
| `U+E6E2` | `cloud-backup` | `"\xEE\x9B\xA2"` |
| `U+E6E3` | `cloud-sync` | `"\xEE\x9B\xA3"` |
| `U+E6E7` | `search-alert` | `"\xEE\x9B\xA7"` |
| `U+E6E8` | `shield-cog-corner` | `"\xEE\x9B\xA8"` |
| `U+E6E9` | `shield-cog` | `"\xEE\x9B\xA9"` |
| `U+E6EF` | `bell-check` | `"\xEE\x9B\xAF"` |
| `U+E6FC` | `globe-check` | `"\xEE\x9B\xBC"` |
| `U+E705` | `save-pen` | `"\xEE\x9C\x85"` |
| `U+E706` | `save-plus` | `"\xEE\x9C\x86"` |
| `U+E70D` | `clock-arrow-left` | `"\xEE\x9C\x8D"` |
| `U+E70E` | `clock-arrow-right` | `"\xEE\x9C\x8E"` |
| `U+E710` | `save-check` | `"\xEE\x9C\x90"` |
| `U+E726` | `rotate-cw-fading-clock` | `"\xEE\x9C\xA6"` |
| `U+E729` | `user-shield` | `"\xEE\x9C\xA9"` |
| `U+E731` | `shield-lock` | `"\xEE\x9C\xB1"` |
| `U+E738` | `list-clock` | `"\xEE\x9C\xB8"` |
| `U+E73E` | `mail-clock` | `"\xEE\x9C\xBE"` |
| `U+E746` | `message-circle-dashed-check` | `"\xEE\x9D\x86"` |
| `U+E74E` | `mail-pen` | `"\xEE\x9D\x8E"` |
| `U+E76D` | `globe-code` | `"\xEE\x9D\xAD"` |
| `U+E782` | `rotate-cw-clock` | `"\xEE\x9E\x82"` |
| `U+E788` | `house-cog` | `"\xEE\x9E\x88"` |
| `U+E7A1` | `shield-house` | `"\xEE\x9E\xA1"` |
| `U+E7A3` | `wifi-lock` | `"\xEE\x9E\xA3"` |
| `U+E7AA` | `folder-user` | `"\xEE\x9E\xAA"` |
| `U+E7AB` | `folder-users` | `"\xEE\x9E\xAB"` |
| `U+E832` | `globe-plus` | `"\xEE\xA0\xB2"` |

---

## 4. Phosphor (`icon_phosphor_regular`, `icon_phosphor_bold`, `icon_phosphor_fill`) — 300 icons

| Codepoint | Semantic Name | C UTF-8 Literal |
| :--- | :--- | :--- |
| `U+E000` | `pulse` | `"\xEE\x80\x80"` |
| `U+E002` | `airplane` | `"\xEE\x80\x82"` |
| `U+E006` | `alarm` | `"\xEE\x80\x86"` |
| `U+E00C` | `archive` | `"\xEE\x80\x8C"` |
| `U+E026` | `arrow-bend-up-right` | `"\xEE\x80\xA6"` |
| `U+E028` | `arrow-circle-down` | `"\xEE\x80\xA8"` |
| `U+E02A` | `arrow-circle-down-left` | `"\xEE\x80\xAA"` |
| `U+E02C` | `arrow-circle-down-right` | `"\xEE\x80\xAC"` |
| `U+E02E` | `arrow-circle-right` | `"\xEE\x80\xAE"` |
| `U+E030` | `arrow-circle-up` | `"\xEE\x80\xB0"` |
| `U+E032` | `arrow-circle-up-left` | `"\xEE\x80\xB2"` |
| `U+E034` | `arrow-circle-up-right` | `"\xEE\x80\xB4"` |
| `U+E036` | `arrow-clockwise` | `"\xEE\x80\xB6"` |
| `U+E038` | `arrow-counter-clockwise` | `"\xEE\x80\xB8"` |
| `U+E03E` | `arrow-down` | `"\xEE\x80\xBE"` |
| `U+E058` | `arrow-left` | `"\xEE\x81\x98"` |
| `U+E05A` | `arrow-circle-left` | `"\xEE\x81\x9A"` |
| `U+E06C` | `arrow-right` | `"\xEE\x81\xAC"` |
| `U+E06E` | `arrow-square-down` | `"\xEE\x81\xAE"` |
| `U+E070` | `arrow-square-down-left` | `"\xEE\x81\xB0"` |
| `U+E072` | `arrow-square-down-right` | `"\xEE\x81\xB2"` |
| `U+E074` | `arrow-square-left` | `"\xEE\x81\xB4"` |
| `U+E076` | `arrow-square-right` | `"\xEE\x81\xB6"` |
| `U+E078` | `arrow-square-up` | `"\xEE\x81\xB8"` |
| `U+E07A` | `arrow-square-up-left` | `"\xEE\x81\xBA"` |
| `U+E07C` | `arrow-square-up-right` | `"\xEE\x81\xBC"` |
| `U+E08E` | `arrow-up` | `"\xEE\x82\x8E"` |
| `U+E094` | `arrows-clockwise` | `"\xEE\x82\x94"` |
| `U+E096` | `arrows-counter-clockwise` | `"\xEE\x82\x96"` |
| `U+E098` | `arrows-down-up` | `"\xEE\x82\x98"` |
| `U+E09A` | `arrows-in` | `"\xEE\x82\x9A"` |
| `U+E09C` | `arrows-in-cardinal` | `"\xEE\x82\x9C"` |
| `U+E09E` | `arrows-in-simple` | `"\xEE\x82\x9E"` |
| `U+E0A0` | `arrows-left-right` | `"\xEE\x82\xA0"` |
| `U+E0A4` | `arrows-out-cardinal` | `"\xEE\x82\xA4"` |
| `U+E0BA` | `battery-charging` | `"\xEE\x82\xBA"` |
| `U+E0BE` | `battery-empty` | `"\xEE\x82\xBE"` |
| `U+E0C0` | `battery-full` | `"\xEE\x83\x80"` |
| `U+E0C2` | `battery-high` | `"\xEE\x83\x82"` |
| `U+E0C4` | `battery-low` | `"\xEE\x83\x84"` |
| `U+E0C6` | `battery-medium` | `"\xEE\x83\x86"` |
| `U+E0C8` | `battery-warning` | `"\xEE\x83\x88"` |
| `U+E0CA` | `battery-warning-vertical` | `"\xEE\x83\x8A"` |
| `U+E0CE` | `bell` | `"\xEE\x83\x8E"` |
| `U+E0DA` | `bluetooth` | `"\xEE\x83\x9A"` |
| `U+E0F2` | `broadcast` | `"\xEE\x83\xB2"` |
| `U+E0FE` | `building-apartment` | `"\xEE\x83\xBE"` |
| `U+E108` | `calendar` | `"\xEE\x84\x88"` |
| `U+E116` | `caret-circle-double-down` | `"\xEE\x84\x96"` |
| `U+E118` | `caret-circle-double-left` | `"\xEE\x84\x98"` |
| `U+E11A` | `caret-circle-double-right` | `"\xEE\x84\x9A"` |
| `U+E11C` | `caret-circle-double-up` | `"\xEE\x84\x9C"` |
| `U+E11E` | `caret-circle-down` | `"\xEE\x84\x9E"` |
| `U+E120` | `caret-circle-left` | `"\xEE\x84\xA0"` |
| `U+E122` | `caret-circle-right` | `"\xEE\x84\xA2"` |
| `U+E124` | `caret-circle-up` | `"\xEE\x84\xA4"` |
| `U+E13E` | `caret-circle-up-down` | `"\xEE\x84\xBE"` |
| `U+E14E` | `cell-signal-x` | `"\xEE\x85\x8E"` |
| `U+E150` | `chart-bar` | `"\xEE\x85\x90"` |
| `U+E154` | `chart-line` | `"\xEE\x85\x94"` |
| `U+E15A` | `chart-pie-slice` | `"\xEE\x85\x9A"` |
| `U+E15E` | `chat-slash` | `"\xEE\x85\x9E"` |
| `U+E182` | `check` | `"\xEE\x86\x82"` |
| `U+E184` | `check-circle` | `"\xEE\x86\x84"` |
| `U+E186` | `check-square` | `"\xEE\x86\x86"` |
| `U+E188` | `check-square-offset` | `"\xEE\x86\x88"` |
| `U+E194` | `circles-three-plus` | `"\xEE\x86\x94"` |
| `U+E196` | `clipboard` | `"\xEE\x86\x96"` |
| `U+E19A` | `clock` | `"\xEE\x86\x9A"` |
| `U+E19C` | `clock-afternoon` | `"\xEE\x86\x9C"` |
| `U+E19E` | `clock-clockwise` | `"\xEE\x86\x9E"` |
| `U+E1A0` | `clock-counter-clockwise` | `"\xEE\x86\xA0"` |
| `U+E1AA` | `cloud` | `"\xEE\x86\xAA"` |
| `U+E1AC` | `cloud-arrow-down` | `"\xEE\x86\xAC"` |
| `U+E1AE` | `cloud-arrow-up` | `"\xEE\x86\xAE"` |
| `U+E1B0` | `cloud-check` | `"\xEE\x86\xB0"` |
| `U+E1B2` | `cloud-lightning` | `"\xEE\x86\xB2"` |
| `U+E1B4` | `cloud-rain` | `"\xEE\x86\xB4"` |
| `U+E1B6` | `cloud-slash` | `"\xEE\x86\xB6"` |
| `U+E1B8` | `cloud-snow` | `"\xEE\x86\xB8"` |
| `U+E1BC` | `code` | `"\xEE\x86\xBC"` |
| `U+E1C8` | `compass` | `"\xEE\x87\x88"` |
| `U+E1CA` | `copy` | `"\xEE\x87\x8A"` |
| `U+E1DE` | `database` | `"\xEE\x87\x9E"` |
| `U+E1E6` | `device-tablet` | `"\xEE\x87\xA6"` |
| `U+E1EA` | `device-tablet-speaker` | `"\xEE\x87\xAA"` |
| `U+E1F4` | `dice-six` | `"\xEE\x87\xB4"` |
| `U+E208` | `dots-three-vertical` | `"\xEE\x88\x88"` |
| `U+E20A` | `download` | `"\xEE\x88\x8A"` |
| `U+E210` | `drop` | `"\xEE\x88\x90"` |
| `U+E216` | `envelope-open` | `"\xEE\x88\x96"` |
| `U+E21A` | `envelope-simple-open` | `"\xEE\x88\x9A"` |
| `U+E220` | `eye` | `"\xEE\x88\xA0"` |
| `U+E222` | `eye-closed` | `"\xEE\x88\xA2"` |
| `U+E22C` | `fast-forward-circle` | `"\xEE\x88\xAC"` |
| `U+E230` | `file` | `"\xEE\x88\xB0"` |
| `U+E232` | `file-arrow-down` | `"\xEE\x88\xB2"` |
| `U+E234` | `file-minus` | `"\xEE\x88\xB4"` |
| `U+E236` | `file-plus` | `"\xEE\x88\xB6"` |
| `U+E242` | `fire` | `"\xEE\x89\x82"` |
| `U+E254` | `folder-minus` | `"\xEE\x89\x94"` |
| `U+E256` | `folder-open` | `"\xEE\x89\x96"` |
| `U+E258` | `folder-plus` | `"\xEE\x89\x98"` |
| `U+E25C` | `folder-simple-minus` | `"\xEE\x89\x9C"` |
| `U+E25E` | `folder-simple-plus` | `"\xEE\x89\x9E"` |
| `U+E266` | `funnel` | `"\xEE\x89\xA6"` |
| `U+E270` | `gear` | `"\xEE\x89\xB0"` |
| `U+E272` | `gear-six` | `"\xEE\x89\xB2"` |
| `U+E288` | `globe` | `"\xEE\x8A\x88"` |
| `U+E292` | `google-logo` | `"\xEE\x8A\x92"` |
| `U+E2A0` | `hard-drives` | `"\xEE\x8A\xA0"` |
| `U+E2A6` | `headphones` | `"\xEE\x8A\xA6"` |
| `U+E2AC` | `heartbeat` | `"\xEE\x8A\xAC"` |
| `U+E2B2` | `hourglass` | `"\xEE\x8A\xB2"` |
| `U+E2B8` | `hourglass-medium` | `"\xEE\x8A\xB8"` |
| `U+E2C2` | `house` | `"\xEE\x8B\x82"` |
| `U+E2CE` | `info` | `"\xEE\x8B\x8E"` |
| `U+E2D6` | `key` | `"\xEE\x8B\x96"` |
| `U+E2DA` | `leaf` | `"\xEE\x8B\x9A"` |
| `U+E2DE` | `lightning` | `"\xEE\x8B\x9E"` |
| `U+E2E2` | `link` | `"\xEE\x8B\xA2"` |
| `U+E2F0` | `list` | `"\xEE\x8B\xB0"` |
| `U+E2F8` | `list-plus` | `"\xEE\x8B\xB8"` |
| `U+E2FA` | `lock` | `"\xEE\x8B\xBA"` |
| `U+E2FE` | `lock-key` | `"\xEE\x8B\xBE"` |
| `U+E300` | `lock-key-open` | `"\xEE\x8C\x80"` |
| `U+E304` | `lock-laminated-open` | `"\xEE\x8C\x84"` |
| `U+E306` | `lock-open` | `"\xEE\x8C\x86"` |
| `U+E30A` | `lock-simple-open` | `"\xEE\x8C\x8A"` |
| `U+E30C` | `magnifying-glass` | `"\xEE\x8C\x8C"` |
| `U+E314` | `map-pin-plus` | `"\xEE\x8C\x94"` |
| `U+E316` | `map-pin` | `"\xEE\x8C\x96"` |
| `U+E318` | `map-pin-line` | `"\xEE\x8C\x98"` |
| `U+E326` | `microphone` | `"\xEE\x8C\xA6"` |
| `U+E328` | `microphone-slash` | `"\xEE\x8C\xA8"` |
| `U+E32A` | `minus` | `"\xEE\x8C\xAA"` |
| `U+E32C` | `minus-circle` | `"\xEE\x8C\xAC"` |
| `U+E32E` | `monitor` | `"\xEE\x8C\xAE"` |
| `U+E330` | `moon` | `"\xEE\x8C\xB0"` |
| `U+E336` | `mouse-right-click` | `"\xEE\x8C\xB6"` |
| `U+E34C` | `note-pencil` | `"\xEE\x8D\x8C"` |
| `U+E38C` | `nut` | `"\xEE\x8E\x8C"` |
| `U+E39E` | `pause` | `"\xEE\x8E\x9E"` |
| `U+E3A0` | `pause-circle` | `"\xEE\x8E\xA0"` |
| `U+E3AA` | `pen` | `"\xEE\x8E\xAA"` |
| `U+E3AE` | `pencil` | `"\xEE\x8E\xAE"` |
| `U+E3B0` | `pencil-circle` | `"\xEE\x8E\xB0"` |
| `U+E3B2` | `pencil-line` | `"\xEE\x8E\xB2"` |
| `U+E3B4` | `pencil-simple` | `"\xEE\x8E\xB4"` |
| `U+E3B6` | `percent` | `"\xEE\x8E\xB6"` |
| `U+E3B8` | `phone` | `"\xEE\x8E\xB8"` |
| `U+E3CA` | `phone-pause` | `"\xEE\x8F\x8A"` |
| `U+E3CC` | `phone-list` | `"\xEE\x8F\x8C"` |
| `U+E3D0` | `play` | `"\xEE\x8F\x90"` |
| `U+E3D2` | `play-circle` | `"\xEE\x8F\x92"` |
| `U+E3D4` | `plus` | `"\xEE\x8F\x94"` |
| `U+E3D6` | `plus-circle` | `"\xEE\x8F\x96"` |
| `U+E3D8` | `plus-minus` | `"\xEE\x8F\x98"` |
| `U+E3DA` | `power` | `"\xEE\x8F\x9A"` |
| `U+E3E8` | `question` | `"\xEE\x8F\xA8"` |
| `U+E3FA` | `rewind-circle` | `"\xEE\x8F\xBA"` |
| `U+E400` | `rss` | `"\xEE\x90\x80"` |
| `U+E404` | `screencast` | `"\xEE\x90\x84"` |
| `U+E406` | `share` | `"\xEE\x90\x86"` |
| `U+E40C` | `shield-check` | `"\xEE\x90\x8C"` |
| `U+E40E` | `shield-chevron` | `"\xEE\x90\x8E"` |
| `U+E412` | `shield-warning` | `"\xEE\x90\x92"` |
| `U+E418` | `shopping-bag-open` | `"\xEE\x90\x98"` |
| `U+E428` | `sign-in` | `"\xEE\x90\xA8"` |
| `U+E42E` | `skip-back-circle` | `"\xEE\x90\xAE"` |
| `U+E430` | `skip-forward-circle` | `"\xEE\x90\xB0"` |
| `U+E432` | `sliders` | `"\xEE\x90\xB2"` |
| `U+E46C` | `stop` | `"\xEE\x91\xAC"` |
| `U+E46E` | `stop-circle` | `"\xEE\x91\xAE"` |
| `U+E472` | `sun` | `"\xEE\x91\xB2"` |
| `U+E474` | `sun-dim` | `"\xEE\x91\xB4"` |
| `U+E476` | `table` | `"\xEE\x91\xB6"` |
| `U+E478` | `tag` | `"\xEE\x91\xB8"` |
| `U+E47C` | `target` | `"\xEE\x91\xBC"` |
| `U+E47E` | `terminal` | `"\xEE\x91\xBE"` |
| `U+E480` | `text-align-center` | `"\xEE\x92\x80"` |
| `U+E482` | `text-align-justify` | `"\xEE\x92\x82"` |
| `U+E492` | `timer` | `"\xEE\x92\x92"` |
| `U+E496` | `train` | `"\xEE\x92\x96"` |
| `U+E4A6` | `trash` | `"\xEE\x92\xA6"` |
| `U+E4AC` | `trend-down` | `"\xEE\x92\xAC"` |
| `U+E4AE` | `trend-up` | `"\xEE\x92\xAE"` |
| `U+E4BE` | `upload` | `"\xEE\x92\xBE"` |
| `U+E4C2` | `user` | `"\xEE\x93\x82"` |
| `U+E4C4` | `user-circle` | `"\xEE\x93\x84"` |
| `U+E4C6` | `user-circle-gear` | `"\xEE\x93\x86"` |
| `U+E4C8` | `user-circle-minus` | `"\xEE\x93\x88"` |
| `U+E4CA` | `user-circle-plus` | `"\xEE\x93\x8A"` |
| `U+E4CC` | `user-gear` | `"\xEE\x93\x8C"` |
| `U+E4CE` | `user-minus` | `"\xEE\x93\x8E"` |
| `U+E4D0` | `user-plus` | `"\xEE\x93\x90"` |
| `U+E4D4` | `user-square` | `"\xEE\x93\x94"` |
| `U+E4D6` | `users` | `"\xEE\x93\x96"` |
| `U+E4E0` | `warning` | `"\xEE\x93\xA0"` |
| `U+E4E2` | `warning-circle` | `"\xEE\x93\xA2"` |
| `U+E4EA` | `wifi-high` | `"\xEE\x93\xAA"` |
| `U+E4EC` | `wifi-low` | `"\xEE\x93\xAC"` |
| `U+E4EE` | `wifi-medium` | `"\xEE\x93\xAE"` |
| `U+E4F0` | `wifi-none` | `"\xEE\x93\xB0"` |
| `U+E4F2` | `wifi-slash` | `"\xEE\x93\xB2"` |
| `U+E4F4` | `wifi-x` | `"\xEE\x93\xB4"` |
| `U+E4F6` | `x` | `"\xEE\x93\xB6"` |
| `U+E4F8` | `x-circle` | `"\xEE\x93\xB8"` |
| `U+E53C` | `cloud-fog` | `"\xEE\x94\xBC"` |
| `U+E53E` | `cloud-moon` | `"\xEE\x94\xBE"` |
| `U+E540` | `cloud-sun` | `"\xEE\x95\x80"` |
| `U+E566` | `drop-half` | `"\xEE\x95\xA6"` |
| `U+E568` | `eyedropper` | `"\xEE\x95\xA8"` |
| `U+E58A` | `monitor-arrow-up` | `"\xEE\x96\x8A"` |
| `U+E58C` | `monitor-play` | `"\xEE\x96\x8C"` |
| `U+E59A` | `rainbow-cloud` | `"\xEE\x96\x9A"` |
| `U+E5A6` | `skip-forward` | `"\xEE\x96\xA6"` |
| `U+E5AA` | `snowflake` | `"\xEE\x96\xAA"` |
| `U+E5B6` | `sun-horizon` | `"\xEE\x96\xB6"` |
| `U+E5C6` | `thermometer` | `"\xEE\x97\x86"` |
| `U+E5C8` | `thermometer-cold` | `"\xEE\x97\x88"` |
| `U+E5CA` | `thermometer-hot` | `"\xEE\x97\x8A"` |
| `U+E5CC` | `thermometer-simple` | `"\xEE\x97\x8C"` |
| `U+E5D2` | `wind` | `"\xEE\x97\x92"` |
| `U+E5D4` | `wrench` | `"\xEE\x97\x94"` |
| `U+E5DC` | `arrow-square-in` | `"\xEE\x97\x9C"` |
| `U+E5DE` | `arrow-square-out` | `"\xEE\x97\x9E"` |
| `U+E5E4` | `atom` | `"\xEE\x97\xA4"` |
| `U+E5F4` | `bug` | `"\xEE\x97\xB4"` |
| `U+E60C` | `seal-warning` | `"\xEE\x98\x8C"` |
| `U+E610` | `cpu` | `"\xEE\x98\x90"` |
| `U+E61E` | `file-arrow-up` | `"\xEE\x98\x9E"` |
| `U+E624` | `flame` | `"\xEE\x98\xA4"` |
| `U+E628` | `gauge` | `"\xEE\x98\xA8"` |
| `U+E65A` | `projector-screen-chart` | `"\xEE\x99\x9A"` |
| `U+E6AA` | `playlist` | `"\xEE\x9A\xAA"` |
| `U+E6DE` | `waves` | `"\xEE\x9B\x9E"` |
| `U+E706` | `shield-plus` | `"\xEE\x9C\x86"` |
| `U+E708` | `shield-checkered` | `"\xEE\x9C\x88"` |
| `U+E710` | `files` | `"\xEE\x9C\x90"` |
| `U+E712` | `calendar-check` | `"\xEE\x9C\x92"` |
| `U+E714` | `calendar-plus` | `"\xEE\x9C\x94"` |
| `U+E73C` | `user-list` | `"\xEE\x9C\xBC"` |
| `U+E74E` | `brain` | `"\xEE\x9D\x8E"` |
| `U+E750` | `scales` | `"\xEE\x9D\x90"` |
| `U+E756` | `user-switch` | `"\xEE\x9D\x96"` |
| `U+E75C` | `microphone-stage` | `"\xEE\x9D\x9C"` |
| `U+E77E` | `radio` | `"\xEE\x9D\xBE"` |
| `U+E79E` | `flask` | `"\xEE\x9E\x9E"` |
| `U+E808` | `battery-plus` | `"\xEE\xA0\x88"` |
| `U+E816` | `sunglasses` | `"\xEE\xA0\x96"` |
| `U+E8A0` | `cross` | `"\xEE\xA2\xA0"` |
| `U+E8BE` | `play-pause` | `"\xEE\xA2\xBE"` |
| `U+E8DE` | `soundcloud-logo` | `"\xEE\xA3\x9E"` |
| `U+E906` | `pencil-ruler` | `"\xEE\xA4\x86"` |
| `U+E914` | `file-code` | `"\xEE\xA4\x94"` |
| `U+E946` | `plug` | `"\xEE\xA5\x86"` |
| `U+E956` | `usb` | `"\xEE\xA5\x96"` |
| `U+E95C` | `file-lock` | `"\xEE\xA5\x9C"` |
| `U+E95E` | `file-cloud` | `"\xEE\xA5\x9E"` |
| `U+E978` | `codepen-logo` | `"\xEE\xA5\xB8"` |
| `U+E9C4` | `memory` | `"\xEE\xA7\x84"` |
| `U+E9F2` | `fan` | `"\xEE\xA7\xB2"` |
| `U+EA0E` | `compass-tool` | `"\xEE\xA8\x8E"` |
| `U+EA14` | `calendar-minus` | `"\xEE\xA8\x94"` |
| `U+EA3C` | `folder-lock` | `"\xEE\xA8\xBC"` |
| `U+EA44` | `stool` | `"\xEE\xA9\x84"` |
| `U+EA96` | `cloud-x` | `"\xEE\xAA\x96"` |
| `U+EA98` | `cloud-warning` | `"\xEE\xAA\x98"` |
| `U+EA9E` | `wave-square` | `"\xEE\xAA\x9E"` |
| `U+EAA0` | `wave-triangle` | `"\xEE\xAA\xA0"` |
| `U+EAC4` | `eyedropper-sample` | `"\xEE\xAB\x84"` |
| `U+EACE` | `microsoft-powerpoint-logo` | `"\xEE\xAB\x8E"` |
| `U+EADC` | `list-checks` | `"\xEE\xAB\x9C"` |
| `U+EADE` | `navigation-arrow` | `"\xEE\xAB\x9E"` |
| `U+EAE8` | `terminal-window` | `"\xEE\xAB\xA8"` |
| `U+EAFA` | `user-check` | `"\xEE\xAB\xBA"` |
| `U+EAFE` | `code-block` | `"\xEE\xAB\xBE"` |
| `U+EB46` | `folder-user` | `"\xEE\xAD\x86"` |
| `U+EB58` | `graph` | `"\xEE\xAD\x98"` |
| `U+EB5E` | `folder-simple-lock` | `"\xEE\xAD\x9E"` |
| `U+EB60` | `folder-simple-user` | `"\xEE\xAD\xA0"` |
| `U+EBC6` | `pencil-simple-line` | `"\xEE\xAF\x86"` |
| `U+EC36` | `user-circle-dashed` | `"\xEE\xB0\xB6"` |
| `U+EC38` | `user-circle-check` | `"\xEE\xB0\xB8"` |
| `U+EC50` | `battery-plus-vertical` | `"\xEE\xB1\x90"` |
| `U+EC56` | `phone-plus` | `"\xEE\xB1\x96"` |
| `U+ECF6` | `pencil-simple-slash` | `"\xEE\xB3\xB6"` |
| `U+ECF8` | `pencil-slash` | `"\xEE\xB3\xB8"` |
| `U+ED2C` | `clock-countdown` | `"\xEE\xB4\xAC"` |
| `U+ED4A` | `plus-square` | `"\xEE\xB5\x8A"` |
| `U+ED4C` | `minus-square` | `"\xEE\xB5\x8C"` |
| `U+EDE0` | `book-open-user` | `"\xEE\xB7\xA0"` |
| `U+EDEC` | `clock-user` | `"\xEE\xB7\xAC"` |
| `U+EE38` | `map-pin-simple-line` | `"\xEE\xB8\xB8"` |
| `U+EE3A` | `map-pin-area` | `"\xEE\xB8\xBA"` |
| `U+EE3C` | `map-pin-simple-area` | `"\xEE\xB8\xBC"` |
| `U+EE3E` | `map-pin-simple` | `"\xEE\xB8\xBE"` |
| `U+EE5C` | `eyes` | `"\xEE\xB9\x9C"` |
| `U+EE74` | `speedometer` | `"\xEE\xB9\xB4"` |

---

## 5. Tabler Outline (`icon_tabler_regular`) — 300 icons

| Codepoint | Semantic Name | C UTF-8 Literal |
| :--- | :--- | :--- |
| `U+EA02` | `ad` | `"\xEE\xA8\x82"` |
| `U+EA05` | `alert-circle` | `"\xEE\xA8\x85"` |
| `U+EA06` | `alert-triangle` | `"\xEE\xA8\x86"` |
| `U+EA08` | `align-justified` | `"\xEE\xA8\x88"` |
| `U+EA09` | `align-left` | `"\xEE\xA8\x89"` |
| `U+EA16` | `arrow-down` | `"\xEE\xA8\x96"` |
| `U+EA19` | `arrow-left` | `"\xEE\xA8\x99"` |
| `U+EA1F` | `arrow-right` | `"\xEE\xA8\x9F"` |
| `U+EA20` | `arrow-up-circle` | `"\xEE\xA8\xA0"` |
| `U+EA25` | `arrow-up` | `"\xEE\xA8\xA5"` |
| `U+EA2F` | `battery-1` | `"\xEE\xA8\xAF"` |
| `U+EA30` | `battery-2` | `"\xEE\xA8\xB0"` |
| `U+EA31` | `battery-3` | `"\xEE\xA8\xB1"` |
| `U+EA32` | `battery-4` | `"\xEE\xA8\xB2"` |
| `U+EA33` | `battery-charging` | `"\xEE\xA8\xB3"` |
| `U+EA34` | `battery` | `"\xEE\xA8\xB4"` |
| `U+EA35` | `bell` | `"\xEE\xA8\xB5"` |
| `U+EA37` | `bluetooth` | `"\xEE\xA8\xB7"` |
| `U+EA38` | `bolt` | `"\xEE\xA8\xB8"` |
| `U+EA3A` | `bookmark` | `"\xEE\xA8\xBA"` |
| `U+EA3D` | `border-horizontal` | `"\xEE\xA8\xBD"` |
| `U+EA52` | `calendar-event` | `"\xEE\xA9\x92"` |
| `U+EA53` | `calendar` | `"\xEE\xA9\x93"` |
| `U+EA59` | `chart-bar` | `"\xEE\xA9\x99"` |
| `U+EA5B` | `chart-donut` | `"\xEE\xA9\x9B"` |
| `U+EA5C` | `chart-line` | `"\xEE\xA9\x9C"` |
| `U+EA5E` | `check` | `"\xEE\xA9\x9E"` |
| `U+EA69` | `circle-plus` | `"\xEE\xA9\xA9"` |
| `U+EA70` | `clock` | `"\xEE\xA9\xB0"` |
| `U+EA71` | `cloud-download` | `"\xEE\xA9\xB1"` |
| `U+EA72` | `cloud-rain` | `"\xEE\xA9\xB2"` |
| `U+EA73` | `cloud-snow` | `"\xEE\xA9\xB3"` |
| `U+EA74` | `cloud-storm` | `"\xEE\xA9\xB4"` |
| `U+EA75` | `cloud-upload` | `"\xEE\xA9\xB5"` |
| `U+EA76` | `cloud` | `"\xEE\xA9\xB6"` |
| `U+EA7A` | `copy` | `"\xEE\xA9\xBA"` |
| `U+EA88` | `database` | `"\xEE\xAA\x88"` |
| `U+EA97` | `droplet` | `"\xEE\xAA\x97"` |
| `U+EA98` | `edit` | `"\xEE\xAA\x98"` |
| `U+EA9A` | `eye` | `"\xEE\xAA\x9A"` |
| `U+EA9C` | `file-check` | `"\xEE\xAA\x9C"` |
| `U+EA9E` | `file-minus` | `"\xEE\xAA\x9E"` |
| `U+EAA0` | `file-plus` | `"\xEE\xAA\xA0"` |
| `U+EAA4` | `file` | `"\xEE\xAA\xA4"` |
| `U+EAAB` | `folder-plus` | `"\xEE\xAA\xAB"` |
| `U+EAAE` | `folders` | `"\xEE\xAA\xAE"` |
| `U+EAB1` | `gauge` | `"\xEE\xAA\xB1"` |
| `U+EAC1` | `home` | `"\xEE\xAB\x81"` |
| `U+EAC5` | `info-circle` | `"\xEE\xAB\x85"` |
| `U+EAC6` | `info-square` | `"\xEE\xAB\x86"` |
| `U+EACB` | `layers-union` | `"\xEE\xAB\x8B"` |
| `U+EAE1` | `lock-open` | `"\xEE\xAB\xA1"` |
| `U+EAE2` | `lock` | `"\xEE\xAB\xA2"` |
| `U+EAE4` | `mail-opened` | `"\xEE\xAB\xA4"` |
| `U+EAE8` | `map-pin` | `"\xEE\xAB\xA8"` |
| `U+EAEC` | `message-2` | `"\xEE\xAB\xAC"` |
| `U+EAF0` | `microphone` | `"\xEE\xAB\xB0"` |
| `U+EAF2` | `minus` | `"\xEE\xAB\xB2"` |
| `U+EAF8` | `moon` | `"\xEE\xAB\xB8"` |
| `U+EB04` | `pencil` | `"\xEE\xAC\x84"` |
| `U+EB08` | `phone-pause` | `"\xEE\xAC\x88"` |
| `U+EB09` | `phone` | `"\xEE\xAC\x89"` |
| `U+EB0D` | `power` | `"\xEE\xAC\x8D"` |
| `U+EB10` | `puzzle` | `"\xEE\xAC\x90"` |
| `U+EB13` | `refresh` | `"\xEE\xAC\x93"` |
| `U+EB15` | `rotate-clockwise` | `"\xEE\xAC\x95"` |
| `U+EB1C` | `search` | `"\xEE\xAC\x9C"` |
| `U+EB1F` | `server` | `"\xEE\xAC\x9F"` |
| `U+EB20` | `settings` | `"\xEE\xAC\xA0"` |
| `U+EB24` | `shield` | `"\xEE\xAC\xA4"` |
| `U+EB2A` | `square-plus` | `"\xEE\xAC\xAA"` |
| `U+EB30` | `sun` | `"\xEE\xAC\xB0"` |
| `U+EB3D` | `ticket` | `"\xEE\xAC\xBD"` |
| `U+EB43` | `trending-up` | `"\xEE\xAD\x83"` |
| `U+EB47` | `upload` | `"\xEE\xAD\x87"` |
| `U+EB49` | `user-check` | `"\xEE\xAD\x89"` |
| `U+EB4A` | `user-minus` | `"\xEE\xAD\x8A"` |
| `U+EB4B` | `user-plus` | `"\xEE\xAD\x8B"` |
| `U+EB4D` | `user` | `"\xEE\xAD\x8D"` |
| `U+EB4E` | `viewfinder` | `"\xEE\xAD\x8E"` |
| `U+EB52` | `wifi` | `"\xEE\xAD\x92"` |
| `U+EB54` | `world` | `"\xEE\xAD\x94"` |
| `U+EB55` | `x` | `"\xEE\xAD\x95"` |
| `U+EB6A` | `list-check` | `"\xEE\xAD\xAA"` |
| `U+EBB5` | `rotate-clockwise-2` | `"\xEE\xAE\xB5"` |
| `U+EBD0` | `file-code` | `"\xEE\xAF\x90"` |
| `U+EBEF` | `terminal-2` | `"\xEE\xAF\xAF"` |
| `U+EC06` | `phone-plus` | `"\xEE\xB0\x86"` |
| `U+EC2C` | `flame` | `"\xEE\xB0\xAC"` |
| `U+EC31` | `sunset` | `"\xEE\xB0\xB1"` |
| `U+EC34` | `wind` | `"\xEE\xB0\xB4"` |
| `U+EC42` | `menu-2` | `"\xEE\xB1\x82"` |
| `U+ECD9` | `cloud-fog` | `"\xEE\xB3\x99"` |
| `U+ECDC` | `file-phone` | `"\xEE\xB3\x9C"` |
| `U+ECE8` | `triangle-square-circle` | `"\xEE\xB3\xA8"` |
| `U+ED23` | `activity` | `"\xEE\xB4\xA3"` |
| `U+ED3E` | `cloud-off` | `"\xEE\xB4\xBE"` |
| `U+ED49` | `player-skip-forward` | `"\xEE\xB5\x89"` |
| `U+ED5E` | `map-pins` | `"\xEE\xB5\x9E"` |
| `U+ED63` | `sun-off` | `"\xEE\xB5\xA3"` |
| `U+EDE2` | `bell-minus` | `"\xEE\xB7\xA2"` |
| `U+EDE3` | `bell-plus` | `"\xEE\xB7\xA3"` |
| `U+EDE6` | `file-alert` | `"\xEE\xB7\xA6"` |
| `U+EDEC` | `file-info` | `"\xEE\xB7\xAC"` |
| `U+EE30` | `chart-infographic` | `"\xEE\xB8\xB0"` |
| `U+EE42` | `code-minus` | `"\xEE\xB9\x82"` |
| `U+EE43` | `code-plus` | `"\xEE\xB9\x83"` |
| `U+EE88` | `eye-check` | `"\xEE\xBA\x88"` |
| `U+EEC0` | `playlist` | `"\xEE\xBB\x80"` |
| `U+EF09` | `zoom-check` | `"\xEE\xBC\x89"` |
| `U+EF1C` | `sunrise` | `"\xEE\xBC\x9C"` |
| `U+EF5E` | `eye-table` | `"\xEE\xBD\x9E"` |
| `U+EF67` | `thermometer` | `"\xEE\xBD\xA7"` |
| `U+EF82` | `map-search` | `"\xEE\xBE\x82"` |
| `U+EF8E` | `cpu` | `"\xEE\xBE\x8E"` |
| `U+EFDA` | `cloud-lock-open` | `"\xEE\xBF\x9A"` |
| `U+EFDB` | `cloud-lock` | `"\xEE\xBF\x9B"` |
| `U+F009` | `playlist-x` | `"\xEF\x80\x89"` |
| `U+F00C` | `usb` | `"\xEF\x80\x8C"` |
| `U+F036` | `file-chart` | `"\xEF\x80\xB6"` |
| `U+F039` | `file-pencil` | `"\xEF\x80\xB9"` |
| `U+F03A` | `file-power` | `"\xEF\x80\xBA"` |
| `U+F03B` | `file-rss` | `"\xEF\x80\xBB"` |
| `U+F074` | `checklist` | `"\xEF\x81\xB4"` |
| `U+F07F` | `zoom-code` | `"\xEF\x81\xBF"` |
| `U+F099` | `clock-2` | `"\xEF\x82\x99"` |
| `U+F0CF` | `clock-off` | `"\xEF\x83\x8F"` |
| `U+F173` | `pencil-off` | `"\xEF\x85\xB3"` |
| `U+F1EB` | `pencil-minus` | `"\xEF\x87\xAB"` |
| `U+F1EC` | `pencil-plus` | `"\xEF\x87\xAC"` |
| `U+F236` | `sun-high` | `"\xEF\x88\xB6"` |
| `U+F237` | `sun-low` | `"\xEF\x88\xB7"` |
| `U+F238` | `sun-wind` | `"\xEF\x88\xB8"` |
| `U+F239` | `sunglasses` | `"\xEF\x88\xB9"` |
| `U+F23A` | `sunset-2` | `"\xEF\x88\xBA"` |
| `U+F248` | `microwave` | `"\xEF\x89\x88"` |
| `U+F2A3` | `mickey` | `"\xEF\x8A\xA3"` |
| `U+F336` | `home-bolt` | `"\xEF\x8C\xB6"` |
| `U+F337` | `home-check` | `"\xEF\x8C\xB7"` |
| `U+F338` | `home-cog` | `"\xEF\x8C\xB8"` |
| `U+F33D` | `home-minus` | `"\xEF\x8C\xBD"` |
| `U+F33F` | `home-plus` | `"\xEF\x8C\xBF"` |
| `U+F342` | `home-share` | `"\xEF\x8D\x82"` |
| `U+F352` | `home-edit` | `"\xEF\x8D\x92"` |
| `U+F354` | `home-link` | `"\xEF\x8D\x94"` |
| `U+F4A3` | `sun-moon` | `"\xEF\x92\xA3"` |
| `U+F547` | `clock-edit` | `"\xEF\x95\x87"` |
| `U+F548` | `clock-pause` | `"\xEF\x95\x88"` |
| `U+F549` | `clock-play` | `"\xEF\x95\x89"` |
| `U+F54B` | `clock-stop` | `"\xEF\x95\x8B"` |
| `U+F631` | `alarm-plus` | `"\xEF\x98\xB1"` |
| `U+F633` | `circle-key` | `"\xEF\x98\xB3"` |
| `U+F638` | `square-key` | `"\xEF\x98\xB8"` |
| `U+F795` | `map-pin-share` | `"\xEF\x9E\x95"` |
| `U+F7AE` | `plus-minus` | `"\xEF\x9E\xAE"` |
| `U+F7C1` | `clock-check` | `"\xEF\x9F\x81"` |
| `U+F7C2` | `clock-cog` | `"\xEF\x9F\x82"` |
| `U+F7C3` | `clock-down` | `"\xEF\x9F\x83"` |
| `U+F7C5` | `clock-plus` | `"\xEF\x9F\x85"` |
| `U+F7C7` | `clock-search` | `"\xEF\x9F\x87"` |
| `U+F7C8` | `clock-shield` | `"\xEF\x9F\x88"` |
| `U+F7C9` | `clock-star` | `"\xEF\x9F\x89"` |
| `U+F7CA` | `clock-up` | `"\xEF\x9F\x8A"` |
| `U+F7CB` | `clock-x` | `"\xEF\x9F\x8B"` |
| `U+F7CC` | `user-edit` | `"\xEF\x9F\x8C"` |
| `U+F7CE` | `user-pin` | `"\xEF\x9F\x8E"` |
| `U+F7EC` | `eye-closed` | `"\xEF\x9F\xAC"` |
| `U+F7ED` | `eye-cog` | `"\xEF\x9F\xAD"` |
| `U+F7EE` | `eye-edit` | `"\xEF\x9F\xAE"` |
| `U+F812` | `bell-bolt` | `"\xEF\xA0\x92"` |
| `U+F814` | `bell-check` | `"\xEF\xA0\x94"` |
| `U+F815` | `bell-code` | `"\xEF\xA0\x95"` |
| `U+F816` | `bell-cog` | `"\xEF\xA0\x96"` |
| `U+F81B` | `bell-pause` | `"\xEF\xA0\x9B"` |
| `U+F81C` | `bell-pin` | `"\xEF\xA0\x9C"` |
| `U+F81F` | `bell-share` | `"\xEF\xA0\x9F"` |
| `U+F844` | `clock-bolt` | `"\xEF\xA1\x84"` |
| `U+F845` | `clock-code` | `"\xEF\xA1\x85"` |
| `U+F848` | `clock-minus` | `"\xEF\xA1\x88"` |
| `U+F849` | `clock-pin` | `"\xEF\xA1\x89"` |
| `U+F84A` | `clock-share` | `"\xEF\xA1\x8A"` |
| `U+F84B` | `cloud-bolt` | `"\xEF\xA1\x8B"` |
| `U+F84D` | `cloud-check` | `"\xEF\xA1\x8D"` |
| `U+F84E` | `cloud-code` | `"\xEF\xA1\x8E"` |
| `U+F84F` | `cloud-cog` | `"\xEF\xA1\x8F"` |
| `U+F851` | `cloud-down` | `"\xEF\xA1\x91"` |
| `U+F854` | `cloud-minus` | `"\xEF\xA1\x94"` |
| `U+F855` | `cloud-pause` | `"\xEF\xA1\x95"` |
| `U+F856` | `cloud-pin` | `"\xEF\xA1\x96"` |
| `U+F857` | `cloud-plus` | `"\xEF\xA1\x97"` |
| `U+F859` | `cloud-search` | `"\xEF\xA1\x99"` |
| `U+F85A` | `cloud-share` | `"\xEF\xA1\x9A"` |
| `U+F85B` | `cloud-star` | `"\xEF\xA1\x9B"` |
| `U+F85C` | `cloud-up` | `"\xEF\xA1\x9C"` |
| `U+F85D` | `cloud-x` | `"\xEF\xA1\x9D"` |
| `U+F910` | `folder-cog` | `"\xEF\xA4\x90"` |
| `U+F916` | `folder-pin` | `"\xEF\xA4\x96"` |
| `U+F924` | `lock-bolt` | `"\xEF\xA4\xA4"` |
| `U+F926` | `lock-check` | `"\xEF\xA4\xA6"` |
| `U+F927` | `lock-code` | `"\xEF\xA4\xA7"` |
| `U+F928` | `lock-cog` | `"\xEF\xA4\xA8"` |
| `U+F92D` | `lock-minus` | `"\xEF\xA4\xAD"` |
| `U+F92E` | `lock-pause` | `"\xEF\xA4\xAE"` |
| `U+F92F` | `lock-pin` | `"\xEF\xA4\xAF"` |
| `U+F930` | `lock-plus` | `"\xEF\xA4\xB0"` |
| `U+F933` | `lock-share` | `"\xEF\xA4\xB3"` |
| `U+F937` | `mail-bolt` | `"\xEF\xA4\xB7"` |
| `U+F939` | `mail-check` | `"\xEF\xA4\xB9"` |
| `U+F93A` | `mail-code` | `"\xEF\xA4\xBA"` |
| `U+F93B` | `mail-cog` | `"\xEF\xA4\xBB"` |
| `U+F940` | `mail-minus` | `"\xEF\xA5\x80"` |
| `U+F941` | `mail-pause` | `"\xEF\xA5\x81"` |
| `U+F942` | `mail-pin` | `"\xEF\xA5\x82"` |
| `U+F943` | `mail-plus` | `"\xEF\xA5\x83"` |
| `U+F946` | `mail-share` | `"\xEF\xA5\x86"` |
| `U+F94A` | `map-pin-bolt` | `"\xEF\xA5\x8A"` |
| `U+F94C` | `map-pin-check` | `"\xEF\xA5\x8C"` |
| `U+F94D` | `map-pin-code` | `"\xEF\xA5\x8D"` |
| `U+F94E` | `map-pin-cog` | `"\xEF\xA5\x8E"` |
| `U+F953` | `map-pin-minus` | `"\xEF\xA5\x93"` |
| `U+F954` | `map-pin-pause` | `"\xEF\xA5\x94"` |
| `U+F956` | `map-pin-plus` | `"\xEF\xA5\x96"` |
| `U+F958` | `map-pin-search` | `"\xEF\xA5\x98"` |
| `U+F95A` | `map-pin-up` | `"\xEF\xA5\x9A"` |
| `U+F95B` | `map-pin-x` | `"\xEF\xA5\x9B"` |
| `U+F970` | `message-circle-bolt` | `"\xEF\xA5\xB0"` |
| `U+F972` | `message-circle-check` | `"\xEF\xA5\xB2"` |
| `U+F973` | `message-circle-code` | `"\xEF\xA5\xB3"` |
| `U+F974` | `message-circle-cog` | `"\xEF\xA5\xB4"` |
| `U+F979` | `message-circle-minus` | `"\xEF\xA5\xB9"` |
| `U+F97A` | `message-circle-pause` | `"\xEF\xA5\xBA"` |
| `U+F97B` | `message-circle-pin` | `"\xEF\xA5\xBB"` |
| `U+F97C` | `message-circle-plus` | `"\xEF\xA5\xBC"` |
| `U+F97E` | `message-circle-search` | `"\xEF\xA5\xBE"` |
| `U+F97F` | `message-circle-share` | `"\xEF\xA5\xBF"` |
| `U+F9C3` | `shield-cog` | `"\xEF\xA7\x83"` |
| `U+F9CA` | `shield-pin` | `"\xEF\xA7\x8A"` |
| `U+F9D1` | `user-bolt` | `"\xEF\xA7\x91"` |
| `U+F9D3` | `user-code` | `"\xEF\xA7\x93"` |
| `U+F9D4` | `user-cog` | `"\xEF\xA7\x94"` |
| `U+F9D7` | `user-pause` | `"\xEF\xA7\x97"` |
| `U+F9D8` | `user-share` | `"\xEF\xA7\x98"` |
| `U+F9FE` | `filter-cog` | `"\xEF\xA7\xBE"` |
| `U+FA0F` | `users-plus` | `"\xEF\xA8\x8F"` |
| `U+FA1F` | `table-plus` | `"\xEF\xA8\x9F"` |
| `U+FB6D` | `eye-bolt` | `"\xEF\xAD\xAD"` |
| `U+FB6F` | `eye-code` | `"\xEF\xAD\xAF"` |
| `U+FB73` | `eye-minus` | `"\xEF\xAD\xB3"` |
| `U+FB74` | `eye-pause` | `"\xEF\xAD\xB4"` |
| `U+FB75` | `eye-pin` | `"\xEF\xAD\xB5"` |
| `U+FB76` | `eye-plus` | `"\xEF\xAD\xB6"` |
| `U+FB78` | `eye-search` | `"\xEF\xAD\xB8"` |
| `U+FB79` | `eye-share` | `"\xEF\xAD\xB9"` |
| `U+FB85` | `filter-pin` | `"\xEF\xAE\x85"` |
| `U+FBC3` | `map-bolt` | `"\xEF\xAF\x83"` |
| `U+FBC5` | `map-check` | `"\xEF\xAF\x85"` |
| `U+FBC6` | `map-code` | `"\xEF\xAF\x86"` |
| `U+FBC7` | `map-cog` | `"\xEF\xAF\x87"` |
| `U+FBCD` | `map-minus` | `"\xEF\xAF\x8D"` |
| `U+FBCE` | `map-pause` | `"\xEF\xAF\x8E"` |
| `U+FBCF` | `map-plus` | `"\xEF\xAF\x8F"` |
| `U+FBD1` | `map-share` | `"\xEF\xAF\x91"` |
| `U+FBFD` | `pencil-bolt` | `"\xEF\xAF\xBD"` |
| `U+FBFF` | `pencil-check` | `"\xEF\xAF\xBF"` |
| `U+FC00` | `pencil-code` | `"\xEF\xB0\x80"` |
| `U+FC01` | `pencil-cog` | `"\xEF\xB0\x81"` |
| `U+FC07` | `pencil-pause` | `"\xEF\xB0\x87"` |
| `U+FC08` | `pencil-pin` | `"\xEF\xB0\x88"` |
| `U+FC0A` | `pencil-search` | `"\xEF\xB0\x8A"` |
| `U+FC0B` | `pencil-share` | `"\xEF\xB0\x8B"` |
| `U+FC0D` | `pencil-up` | `"\xEF\xB0\x8D"` |
| `U+FC0E` | `pencil-x` | `"\xEF\xB0\x8E"` |
| `U+FC48` | `map-pin-2` | `"\xEF\xB1\x88"` |
| `U+FC56` | `clock-12` | `"\xEF\xB1\x96"` |
| `U+FC57` | `clock-24` | `"\xEF\xB1\x97"` |
| `U+FD16` | `link-minus` | `"\xEF\xB4\x96"` |
| `U+FD17` | `link-plus` | `"\xEF\xB4\x97"` |
| `U+FD2E` | `calendar-clock` | `"\xEF\xB4\xAE"` |
| `U+FDA4` | `temperature-sun` | `"\xEF\xB6\xA4"` |
| `U+FDAE` | `copy-plus` | `"\xEF\xB6\xAE"` |
| `U+FDAF` | `copy-minus` | `"\xEF\xB6\xAF"` |
| `U+FDB0` | `copy-check` | `"\xEF\xB6\xB0"` |
| `U+FEA5` | `shareplay` | `"\xEF\xBA\xA5"` |
| `U+FEC5` | `message-circle-user` | `"\xEF\xBB\x85"` |
| `U+101EA` | `user-key` | `"\xF0\x90\x87\xAA"` |
| `U+101F4` | `codeblock` | `"\xF0\x90\x87\xB4"` |
| `U+10202` | `map-shield` | `"\xF0\x90\x88\x82"` |
| `U+10203` | `map-lock` | `"\xF0\x90\x88\x83"` |
| `U+10204` | `home-lock` | `"\xF0\x90\x88\x84"` |
| `U+10205` | `circle-plus-minus` | `"\xF0\x90\x88\x85"` |
| `U+10206` | `circle-open-arrow-up` | `"\xF0\x90\x88\x86"` |
| `U+10207` | `circle-open-arrow-right` | `"\xF0\x90\x88\x87"` |
| `U+10208` | `circle-open-arrow-left` | `"\xF0\x90\x88\x88"` |
| `U+10209` | `circle-open-arrow-down` | `"\xF0\x90\x88\x89"` |
| `U+10249` | `leaf-maple` | `"\xF0\x90\x89\x89"` |
| `U+1028C` | `play-bugs` | `"\xF0\x90\x8A\x8C"` |
| `U+1028D` | `play-bug` | `"\xF0\x90\x8A\x8D"` |
| `U+10298` | `map-pinned` | `"\xF0\x90\x8A\x98"` |
| `U+102A5` | `pencil-ai` | `"\xF0\x90\x8A\xA5"` |
| `U+102BB` | `file-lock` | `"\xF0\x90\x8A\xBB"` |

---

## 6. Tabler Filled (`icon_tabler_filled`) — 300 icons

| Codepoint | Semantic Name | C UTF-8 Literal |
| :--- | :--- | :--- |
| `U+EE80` | `droplet-filled` | `"\xEE\xBA\x80"` |
| `U+F667` | `badge-filled` | `"\xEF\x99\xA7"` |
| `U+F668` | `battery-filled` | `"\xEF\x99\xA8"` |
| `U+F669` | `bell-filled` | `"\xEF\x99\xA9"` |
| `U+F66A` | `bulb-filled` | `"\xEF\x99\xAA"` |
| `U+F66B` | `chart-area-filled` | `"\xEF\x99\xAB"` |
| `U+F66C` | `chart-area-line-filled` | `"\xEF\x99\xAC"` |
| `U+F66D` | `chart-bubble-filled` | `"\xEF\x99\xAD"` |
| `U+F66E` | `chart-candle-filled` | `"\xEF\x99\xAE"` |
| `U+F66F` | `chart-donut-filled` | `"\xEF\x99\xAF"` |
| `U+F670` | `chart-pie-filled` | `"\xEF\x99\xB0"` |
| `U+F671` | `circle-filled` | `"\xEF\x99\xB1"` |
| `U+F672` | `circles-filled` | `"\xEF\x99\xB2"` |
| `U+F673` | `cloud-filled` | `"\xEF\x99\xB3"` |
| `U+F674` | `clubs-filled` | `"\xEF\x99\xB4"` |
| `U+F675` | `cross-filled` | `"\xEF\x99\xB5"` |
| `U+F676` | `diamonds-filled` | `"\xEF\x99\xB6"` |
| `U+F678` | `egg-filled` | `"\xEF\x99\xB8"` |
| `U+F679` | `eye-filled` | `"\xEF\x99\xB9"` |
| `U+F67A` | `flag-filled` | `"\xEF\x99\xBA"` |
| `U+F67B` | `guitar-pick-filled` | `"\xEF\x99\xBB"` |
| `U+F67C` | `heart-filled` | `"\xEF\x99\xBC"` |
| `U+F67D` | `hexagon-filled` | `"\xEF\x99\xBD"` |
| `U+F67E` | `jewish-star-filled` | `"\xEF\x99\xBE"` |
| `U+F67F` | `location-filled` | `"\xEF\x99\xBF"` |
| `U+F680` | `map-pin-filled` | `"\xEF\x9A\x80"` |
| `U+F681` | `medical-cross-filled` | `"\xEF\x9A\x81"` |
| `U+F683` | `mickey-filled` | `"\xEF\x9A\x83"` |
| `U+F684` | `moon-filled` | `"\xEF\x9A\x84"` |
| `U+F685` | `navigation-filled` | `"\xEF\x9A\x85"` |
| `U+F686` | `octagon-filled` | `"\xEF\x9A\x86"` |
| `U+F687` | `oval-filled` | `"\xEF\x9A\x87"` |
| `U+F688` | `oval-vertical-filled` | `"\xEF\x9A\x88"` |
| `U+F689` | `paw-filled` | `"\xEF\x9A\x89"` |
| `U+F68A` | `pennant-2-filled` | `"\xEF\x9A\x8A"` |
| `U+F68B` | `pennant-filled` | `"\xEF\x9A\x8B"` |
| `U+F68C` | `pentagon-filled` | `"\xEF\x9A\x8C"` |
| `U+F68D` | `pin-filled` | `"\xEF\x9A\x8D"` |
| `U+F68E` | `pinned-filled` | `"\xEF\x9A\x8E"` |
| `U+F68F` | `player-eject-filled` | `"\xEF\x9A\x8F"` |
| `U+F690` | `player-pause-filled` | `"\xEF\x9A\x90"` |
| `U+F691` | `player-play-filled` | `"\xEF\x9A\x91"` |
| `U+F692` | `player-record-filled` | `"\xEF\x9A\x92"` |
| `U+F693` | `player-skip-back-filled` | `"\xEF\x9A\x93"` |
| `U+F694` | `player-skip-forward-filled` | `"\xEF\x9A\x94"` |
| `U+F695` | `player-stop-filled` | `"\xEF\x9A\x95"` |
| `U+F696` | `player-track-next-filled` | `"\xEF\x9A\x96"` |
| `U+F697` | `player-track-prev-filled` | `"\xEF\x9A\x97"` |
| `U+F698` | `point-filled` | `"\xEF\x9A\x98"` |
| `U+F699` | `puzzle-filled` | `"\xEF\x9A\x99"` |
| `U+F69A` | `rectangle-filled` | `"\xEF\x9A\x9A"` |
| `U+F69B` | `rectangle-vertical-filled` | `"\xEF\x9A\x9B"` |
| `U+F69C` | `replace-filled` | `"\xEF\x9A\x9C"` |
| `U+F69D` | `rosette-filled` | `"\xEF\x9A\x9D"` |
| `U+F69E` | `settings-filled` | `"\xEF\x9A\x9E"` |
| `U+F69F` | `shield-filled` | `"\xEF\x9A\x9F"` |
| `U+F6A0` | `shirt-filled` | `"\xEF\x9A\xA0"` |
| `U+F6A1` | `sign-left-filled` | `"\xEF\x9A\xA1"` |
| `U+F6A2` | `sign-right-filled` | `"\xEF\x9A\xA2"` |
| `U+F6A3` | `spade-filled` | `"\xEF\x9A\xA3"` |
| `U+F6A4` | `square-rotated-filled` | `"\xEF\x9A\xA4"` |
| `U+F6A5` | `square-rounded-filled` | `"\xEF\x9A\xA5"` |
| `U+F6A6` | `star-filled` | `"\xEF\x9A\xA6"` |
| `U+F6A7` | `star-half-filled` | `"\xEF\x9A\xA7"` |
| `U+F6A8` | `stars-filled` | `"\xEF\x9A\xA8"` |
| `U+F6A9` | `sun-filled` | `"\xEF\x9A\xA9"` |
| `U+F6AA` | `thumb-down-filled` | `"\xEF\x9A\xAA"` |
| `U+F6AB` | `thumb-up-filled` | `"\xEF\x9A\xAB"` |
| `U+F6AC` | `transform-filled` | `"\xEF\x9A\xAC"` |
| `U+F6AD` | `triangle-filled` | `"\xEF\x9A\xAD"` |
| `U+F6AE` | `triangle-inverted-filled` | `"\xEF\x9A\xAE"` |
| `U+F6AF` | `trophy-filled` | `"\xEF\x9A\xAF"` |
| `U+F6B0` | `umbrella-filled` | `"\xEF\x9A\xB0"` |
| `U+F6B1` | `versions-filled` | `"\xEF\x9A\xB1"` |
| `U+F6B2` | `windmill-filled` | `"\xEF\x9A\xB2"` |
| `U+F6C6` | `arrow-big-down-filled` | `"\xEF\x9B\x86"` |
| `U+F6C9` | `arrow-big-left-filled` | `"\xEF\x9B\x89"` |
| `U+F6CC` | `arrow-big-right-filled` | `"\xEF\x9B\x8C"` |
| `U+F6CF` | `arrow-big-up-filled` | `"\xEF\x9B\x8F"` |
| `U+F6D8` | `info-circle-filled` | `"\xEF\x9B\x98"` |
| `U+F6D9` | `info-square-rounded-filled` | `"\xEF\x9B\x99"` |
| `U+F6DA` | `lock-square-rounded-filled` | `"\xEF\x9B\x9A"` |
| `U+F6DB` | `square-rounded-arrow-down-filled` | `"\xEF\x9B\x9B"` |
| `U+F6DC` | `square-rounded-arrow-left-filled` | `"\xEF\x9B\x9C"` |
| `U+F6DD` | `square-rounded-arrow-right-filled` | `"\xEF\x9B\x9D"` |
| `U+F6DE` | `square-rounded-arrow-up-filled` | `"\xEF\x9B\x9E"` |
| `U+F6DF` | `square-rounded-check-filled` | `"\xEF\x9B\x9F"` |
| `U+F6E0` | `square-rounded-chevron-down-filled` | `"\xEF\x9B\xA0"` |
| `U+F6E1` | `square-rounded-chevron-left-filled` | `"\xEF\x9B\xA1"` |
| `U+F6E2` | `square-rounded-chevron-right-filled` | `"\xEF\x9B\xA2"` |
| `U+F6E3` | `square-rounded-chevron-up-filled` | `"\xEF\x9B\xA3"` |
| `U+F6E4` | `square-rounded-chevrons-down-filled` | `"\xEF\x9B\xA4"` |
| `U+F6E5` | `square-rounded-chevrons-left-filled` | `"\xEF\x9B\xA5"` |
| `U+F6E6` | `square-rounded-chevrons-right-filled` | `"\xEF\x9B\xA6"` |
| `U+F6E7` | `square-rounded-chevrons-up-filled` | `"\xEF\x9B\xA7"` |
| `U+F6E8` | `square-rounded-plus-filled` | `"\xEF\x9B\xA8"` |
| `U+F6EE` | `alert-circle-filled` | `"\xEF\x9B\xAE"` |
| `U+F6F0` | `alert-triangle-filled` | `"\xEF\x9B\xB0"` |
| `U+F6F4` | `circle-arrow-down-filled` | `"\xEF\x9B\xB4"` |
| `U+F6F5` | `circle-arrow-down-left-filled` | `"\xEF\x9B\xB5"` |
| `U+F6F7` | `circle-arrow-down-right-filled` | `"\xEF\x9B\xB7"` |
| `U+F6FA` | `circle-arrow-left-filled` | `"\xEF\x9B\xBA"` |
| `U+F6FC` | `circle-arrow-right-filled` | `"\xEF\x9B\xBC"` |
| `U+F6FE` | `circle-arrow-up-filled` | `"\xEF\x9B\xBE"` |
| `U+F6FF` | `circle-arrow-up-left-filled` | `"\xEF\x9B\xBF"` |
| `U+F701` | `circle-arrow-up-right-filled` | `"\xEF\x9C\x81"` |
| `U+F704` | `circle-check-filled` | `"\xEF\x9C\x84"` |
| `U+F706` | `circle-key-filled` | `"\xEF\x9C\x86"` |
| `U+F709` | `alarm-filled` | `"\xEF\x9C\x89"` |
| `U+F70A` | `alarm-minus-filled` | `"\xEF\x9C\x8A"` |
| `U+F70B` | `alarm-plus-filled` | `"\xEF\x9C\x8B"` |
| `U+F71B` | `atom-2-filled` | `"\xEF\x9C\x9B"` |
| `U+F71C` | `award-filled` | `"\xEF\x9C\x9C"` |
| `U+F71E` | `battery-1-filled` | `"\xEF\x9C\x9E"` |
| `U+F71F` | `battery-2-filled` | `"\xEF\x9C\x9F"` |
| `U+F720` | `battery-3-filled` | `"\xEF\x9C\xA0"` |
| `U+F721` | `battery-4-filled` | `"\xEF\x9C\xA1"` |
| `U+F722` | `bell-minus-filled` | `"\xEF\x9C\xA2"` |
| `U+F723` | `bell-plus-filled` | `"\xEF\x9C\xA3"` |
| `U+F726` | `bell-x-filled` | `"\xEF\x9C\xA6"` |
| `U+F727` | `bell-z-filled` | `"\xEF\x9C\xA7"` |
| `U+F739` | `circle-x-filled` | `"\xEF\x9C\xB9"` |
| `U+F73A` | `clock-filled` | `"\xEF\x9C\xBA"` |
| `U+F747` | `file-filled` | `"\xEF\x9D\x87"` |
| `U+F748` | `file-x-filled` | `"\xEF\x9D\x88"` |
| `U+F749` | `folder-filled` | `"\xEF\x9D\x89"` |
| `U+F756` | `hourglass-filled` | `"\xEF\x9D\x96"` |
| `U+F760` | `radioactive-filled` | `"\xEF\x9D\xA0"` |
| `U+F761` | `shield-check-filled` | `"\xEF\x9D\xA1"` |
| `U+F762` | `shield-checkered-filled` | `"\xEF\x9D\xA2"` |
| `U+F763` | `shield-lock-filled` | `"\xEF\x9D\xA3"` |
| `U+F76D` | `square-check-filled` | `"\xEF\x9D\xAD"` |
| `U+F782` | `table-filled` | `"\xEF\x9E\x82"` |
| `U+F783` | `trash-filled` | `"\xEF\x9E\x83"` |
| `U+F784` | `trash-x-filled` | `"\xEF\x9E\x84"` |
| `U+F785` | `yin-yang-filled` | `"\xEF\x9E\x85"` |
| `U+F786` | `zoom-check-filled` | `"\xEF\x9E\x86"` |
| `U+F787` | `zoom-filled` | `"\xEF\x9E\x87"` |
| `U+F789` | `zoom-in-filled` | `"\xEF\x9E\x89"` |
| `U+FA35` | `alert-square-filled` | `"\xEF\xA8\xB5"` |
| `U+FA36` | `alert-square-rounded-filled` | `"\xEF\xA8\xB6"` |
| `U+FA37` | `camera-filled` | `"\xEF\xA8\xB7"` |
| `U+FA39` | `device-mobile-filled` | `"\xEF\xA8\xB9"` |
| `U+FA3B` | `dialpad-filled` | `"\xEF\xA8\xBB"` |
| `U+FA3D` | `help-circle-filled` | `"\xEF\xA8\xBD"` |
| `U+FA45` | `info-square-filled` | `"\xEF\xA9\x85"` |
| `U+FA46` | `info-triangle-filled` | `"\xEF\xA9\x86"` |
| `U+FA47` | `mail-filled` | `"\xEF\xA9\x87"` |
| `U+FA48` | `mail-opened-filled` | `"\xEF\xA9\x88"` |
| `U+FA49` | `phone-filled` | `"\xEF\xA9\x89"` |
| `U+FA4A` | `photo-filled` | `"\xEF\xA9\x8A"` |
| `U+FA82` | `archive-filled` | `"\xEF\xAA\x82"` |
| `U+FA85` | `ballpen-filled` | `"\xEF\xAA\x85"` |
| `U+FA88` | `bookmark-filled` | `"\xEF\xAA\x88"` |
| `U+FB27` | `calendar-filled` | `"\xEF\xAC\xA7"` |
| `U+FB31` | `square-arrow-down-filled` | `"\xEF\xAC\xB1"` |
| `U+FB32` | `square-arrow-left-filled` | `"\xEF\xAC\xB2"` |
| `U+FB33` | `square-arrow-right-filled` | `"\xEF\xAC\xB3"` |
| `U+FB34` | `square-arrow-up-filled` | `"\xEF\xAC\xB4"` |
| `U+FB36` | `square-chevron-down-filled` | `"\xEF\xAC\xB6"` |
| `U+FB37` | `square-chevron-left-filled` | `"\xEF\xAC\xB7"` |
| `U+FB38` | `square-chevron-right-filled` | `"\xEF\xAC\xB8"` |
| `U+FB39` | `square-chevron-up-filled` | `"\xEF\xAC\xB9"` |
| `U+FB3A` | `square-chevrons-down-filled` | `"\xEF\xAC\xBA"` |
| `U+FB3B` | `square-chevrons-left-filled` | `"\xEF\xAC\xBB"` |
| `U+FB3C` | `square-chevrons-right-filled` | `"\xEF\xAC\xBC"` |
| `U+FB3D` | `square-chevrons-up-filled` | `"\xEF\xAC\xBD"` |
| `U+FB3F` | `square-minus-filled` | `"\xEF\xAC\xBF"` |
| `U+FB40` | `square-rounded-minus-filled` | `"\xEF\xAD\x80"` |
| `U+FB42` | `triangle-square-circle-filled` | `"\xEF\xAD\x82"` |
| `U+FC27` | `filter-filled` | `"\xEF\xB0\xA7"` |
| `U+FC29` | `forbid-filled` | `"\xEF\xB0\xA9"` |
| `U+FC2C` | `gauge-filled` | `"\xEF\xB0\xAC"` |
| `U+FC2F` | `globe-filled` | `"\xEF\xB0\xAF"` |
| `U+FC3F` | `shopping-cart-filled` | `"\xEF\xB0\xBF"` |
| `U+FC40` | `square-filled` | `"\xEF\xB1\x80"` |
| `U+FD00` | `briefcase-filled` | `"\xEF\xB4\x80"` |
| `U+FD01` | `bug-filled` | `"\xEF\xB4\x81"` |
| `U+FD05` | `chart-grid-dots-filled` | `"\xEF\xB4\x85"` |
| `U+FD10` | `compass-filled` | `"\xEF\xB4\x90"` |
| `U+FD11` | `credit-card-filled` | `"\xEF\xB4\x91"` |
| `U+FD13` | `flask-filled` | `"\xEF\xB4\x93"` |
| `U+FD14` | `gift-filled` | `"\xEF\xB4\x94"` |
| `U+FD15` | `graph-filled` | `"\xEF\xB4\x95"` |
| `U+FD19` | `user-filled` | `"\xEF\xB4\x99"` |
| `U+FDC5` | `zoom-code-filled` | `"\xEF\xB7\x85"` |
| `U+FE0D` | `radar-filled` | `"\xEF\xB8\x8D"` |
| `U+FE0E` | `microwave-filled` | `"\xEF\xB8\x8E"` |
| `U+FE0F` | `microphone-filled` | `"\xEF\xB8\x8F"` |
| `U+FE12` | `magnet-filled` | `"\xEF\xB8\x92"` |
| `U+FE15` | `lock-filled` | `"\xEF\xB8\x95"` |
| `U+FE1F` | `layout-dashboard-filled` | `"\xEF\xB8\x9F"` |
| `U+FE28` | `key-filled` | `"\xEF\xB8\xA8"` |
| `U+FE50` | `copy-x-filled` | `"\xEF\xB9\x90"` |
| `U+FE51` | `copy-plus-filled` | `"\xEF\xB9\x91"` |
| `U+FE52` | `copy-minus-filled` | `"\xEF\xB9\x92"` |
| `U+FE53` | `copy-check-filled` | `"\xEF\xB9\x93"` |
| `U+FE5A` | `clock-hour-9-filled` | `"\xEF\xB9\x9A"` |
| `U+FE5B` | `clock-hour-8-filled` | `"\xEF\xB9\x9B"` |
| `U+FE5C` | `clock-hour-7-filled` | `"\xEF\xB9\x9C"` |
| `U+FE5D` | `clock-hour-6-filled` | `"\xEF\xB9\x9D"` |
| `U+FE5E` | `clock-hour-5-filled` | `"\xEF\xB9\x9E"` |
| `U+FE5F` | `clock-hour-4-filled` | `"\xEF\xB9\x9F"` |
| `U+FE60` | `clock-hour-3-filled` | `"\xEF\xB9\xA0"` |
| `U+FE61` | `clock-hour-2-filled` | `"\xEF\xB9\xA1"` |
| `U+FE62` | `clock-hour-12-filled` | `"\xEF\xB9\xA2"` |
| `U+FE63` | `clock-hour-11-filled` | `"\xEF\xB9\xA3"` |
| `U+FE64` | `clock-hour-10-filled` | `"\xEF\xB9\xA4"` |
| `U+FE65` | `clock-hour-1-filled` | `"\xEF\xB9\xA5"` |
| `U+FEC8` | `sunglasses-filled` | `"\xEF\xBB\x88"` |
| `U+FECD` | `message-filled` | `"\xEF\xBB\x8D"` |
| `U+FECF` | `message-circle-filled` | `"\xEF\xBB\x8F"` |
| `U+FED3` | `code-circle-filled` | `"\xEF\xBB\x93"` |
| `U+FED4` | `code-circle-2-filled` | `"\xEF\xBB\x94"` |
| `U+FED5` | `circle-percentage-filled` | `"\xEF\xBB\x95"` |
| `U+FEF9` | `circle-plus-filled` | `"\xEF\xBB\xB9"` |
| `U+FF02` | `tag-filled` | `"\xEF\xBC\x82"` |
| `U+FF5C` | `presentation-filled` | `"\xEF\xBD\x9C"` |
| `U+10019` | `dashboard-filled` | `"\xF0\x90\x80\x99"` |
| `U+10021` | `bolt-filled` | `"\xF0\x90\x80\xA1"` |
| `U+1002B` | `arrow-up-square-filled` | `"\xF0\x90\x80\xAB"` |
| `U+1002D` | `arrow-up-circle-filled` | `"\xF0\x90\x80\xAD"` |
| `U+1002E` | `arrow-right-square-filled` | `"\xF0\x90\x80\xAE"` |
| `U+10030` | `arrow-right-circle-filled` | `"\xF0\x90\x80\xB0"` |
| `U+10035` | `arrow-left-square-filled` | `"\xF0\x90\x80\xB5"` |
| `U+10037` | `arrow-left-circle-filled` | `"\xF0\x90\x80\xB7"` |
| `U+10039` | `arrow-down-square-filled` | `"\xF0\x90\x80\xB9"` |
| `U+1003B` | `arrow-down-circle-filled` | `"\xF0\x90\x80\xBB"` |
| `U+1003E` | `disc-filled` | `"\xF0\x90\x80\xBE"` |
| `U+10040` | `device-watch-filled` | `"\xF0\x90\x81\x80"` |
| `U+10043` | `device-tv-filled` | `"\xF0\x90\x81\x83"` |
| `U+10045` | `device-speaker-filled` | `"\xF0\x90\x81\x85"` |
| `U+1004A` | `device-desktop-filled` | `"\xF0\x90\x81\x8A"` |
| `U+1006B` | `sitemap-filled` | `"\xF0\x90\x81\xAB"` |
| `U+1009B` | `video-filled` | `"\xF0\x90\x82\x9B"` |
| `U+1009D` | `palette-filled` | `"\xF0\x90\x82\x9D"` |
| `U+100C6` | `flame-filled` | `"\xF0\x90\x83\x86"` |
| `U+100CF` | `circle-chevron-up-filled` | `"\xF0\x90\x83\x8F"` |
| `U+100D0` | `circle-chevron-right-filled` | `"\xF0\x90\x83\x90"` |
| `U+100D1` | `circle-chevron-left-filled` | `"\xF0\x90\x83\x91"` |
| `U+100D2` | `circle-chevron-down-filled` | `"\xF0\x90\x83\x92"` |
| `U+100D3` | `circle-caret-up-filled` | `"\xF0\x90\x83\x93"` |
| `U+100D4` | `circle-caret-right-filled` | `"\xF0\x90\x83\x94"` |
| `U+100D5` | `circle-caret-left-filled` | `"\xF0\x90\x83\x95"` |
| `U+100D6` | `circle-caret-down-filled` | `"\xF0\x90\x83\x96"` |
| `U+100EC` | `circle-chevrons-up-filled` | `"\xF0\x90\x83\xAC"` |
| `U+100ED` | `circle-chevrons-right-filled` | `"\xF0\x90\x83\xAD"` |
| `U+100EE` | `circle-chevrons-left-filled` | `"\xF0\x90\x83\xAE"` |
| `U+100EF` | `circle-chevrons-down-filled` | `"\xF0\x90\x83\xAF"` |
| `U+100F3` | `truck-filled` | `"\xF0\x90\x83\xB3"` |
| `U+100F5` | `train-filled` | `"\xF0\x90\x83\xB5"` |
| `U+10102` | `temperature-plus-filled` | `"\xF0\x90\x84\x82"` |
| `U+10103` | `temperature-minus-filled` | `"\xF0\x90\x84\x83"` |
| `U+10104` | `sunset-filled` | `"\xF0\x90\x84\x84"` |
| `U+10105` | `sunset-2-filled` | `"\xF0\x90\x84\x85"` |
| `U+10106` | `sunrise-filled` | `"\xF0\x90\x84\x86"` |
| `U+10107` | `sun-low-filled` | `"\xF0\x90\x84\x87"` |
| `U+10108` | `sun-high-filled` | `"\xF0\x90\x84\x88"` |
| `U+1010C` | `cloud-data-connection-filled` | `"\xF0\x90\x84\x8C"` |
| `U+1010D` | `cloud-computing-filled` | `"\xF0\x90\x84\x8D"` |
| `U+10118` | `file-power-filled` | `"\xF0\x90\x84\x98"` |
| `U+1011A` | `file-minus-filled` | `"\xF0\x90\x84\x9A"` |
| `U+10123` | `eye-table-filled` | `"\xF0\x90\x84\xA3"` |
| `U+10126` | `file-rss-filled` | `"\xF0\x90\x84\xA6"` |
| `U+10127` | `file-phone-filled` | `"\xF0\x90\x84\xA7"` |
| `U+10128` | `file-percent-filled` | `"\xF0\x90\x84\xA8"` |
| `U+1012A` | `file-download-filled` | `"\xF0\x90\x84\xAA"` |
| `U+1012D` | `file-code-2-filled` | `"\xF0\x90\x84\xAD"` |
| `U+1012E` | `file-check-filled` | `"\xF0\x90\x84\xAE"` |
| `U+10137` | `drop-circle-filled` | `"\xF0\x90\x84\xB7"` |
| `U+1016B` | `file-typography-filled` | `"\xF0\x90\x85\xAB"` |
| `U+1016C` | `file-info-filled` | `"\xF0\x90\x85\xAC"` |
| `U+10170` | `file-code-filled` | `"\xF0\x90\x85\xB0"` |
| `U+10190` | `files-filled` | `"\xF0\x90\x86\x90"` |
| `U+10192` | `file-upload-filled` | `"\xF0\x90\x86\x92"` |
| `U+10195` | `file-signal-filled` | `"\xF0\x90\x86\x95"` |
| `U+10196` | `file-settings-filled` | `"\xF0\x90\x86\x96"` |
| `U+10197` | `file-scissors-filled` | `"\xF0\x90\x86\x97"` |
| `U+10198` | `file-pencil-filled` | `"\xF0\x90\x86\x98"` |
| `U+10199` | `file-music-filled` | `"\xF0\x90\x86\x99"` |
| `U+101B7` | `playlist-filled` | `"\xF0\x90\x86\xB7"` |
| `U+101BE` | `phone-check-filled` | `"\xF0\x90\x86\xBE"` |
| `U+101C2` | `leaf-filled` | `"\xF0\x90\x87\x82"` |
| `U+101C3` | `folder-open-filled` | `"\xF0\x90\x87\x83"` |
| `U+101C4` | `crown-filled` | `"\xF0\x90\x87\x84"` |
| `U+101CA` | `send-filled` | `"\xF0\x90\x87\x8A"` |
| `U+101CB` | `search-filled` | `"\xF0\x90\x87\x8B"` |
| `U+101CD` | `scale-filled` | `"\xF0\x90\x87\x8D"` |
| `U+101CE` | `plus-filled` | `"\xF0\x90\x87\x8E"` |
| `U+101CF` | `pencil-filled` | `"\xF0\x90\x87\x8F"` |
| `U+101D1` | `menu-2-filled` | `"\xF0\x90\x87\x91"` |
| `U+101D2` | `list-filled` | `"\xF0\x90\x87\x92"` |
| `U+101D4` | `list-check-filled` | `"\xF0\x90\x87\x94"` |
| `U+101D5` | `link-filled` | `"\xF0\x90\x87\x95"` |
| `U+101D7` | `home-2-filled` | `"\xF0\x90\x87\x97"` |
| `U+101DB` | `edit-filled` | `"\xF0\x90\x87\x9B"` |
| `U+101E0` | `device-floppy-filled` | `"\xF0\x90\x87\xA0"` |
| `U+101E2` | `copy-filled` | `"\xF0\x90\x87\xA2"` |
| `U+101E6` | `check-filled` | `"\xF0\x90\x87\xA6"` |
| `U+102B3` | `home-filled` | `"\xF0\x90\x8A\xB3"` |
