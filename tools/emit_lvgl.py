"""Direct LVGL v9+ C/H Emitter, Strike Vault & Metrics Serializers (SPEC-EPD-TILE-001 v2.0)."""

from __future__ import annotations

import csv
import gzip
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from runner.epd_audit import StrikeGlyph


@dataclass
class EmittedGlyph:
    codepoint: int
    glyph_id: int
    name: str
    advance_px: int
    box_w: int
    box_h: int
    ofs_x: int
    ofs_y: int
    bitmap: np.ndarray  # bool or uint8 (box_h, box_w)
    profile: str = "A"

    @property
    def adv_w_fp4(self) -> int:
        return int(self.advance_px) * 16

    @property
    def rows(self) -> list[str]:
        if self.box_w <= 0 or self.box_h <= 0:
            return []
        arr = np.asarray(self.bitmap, dtype=bool)
        return ["".join("#" if px else "." for px in row) for row in arr]

    def pack_1bpp_bytes(self) -> bytes:
        return pack_1bpp_msb(self.bitmap)


@dataclass
class EmittedStrike:
    symbol_name: str
    family: str
    style: str
    size_px: int
    line_height: int
    base_line: int
    cap_height: int
    x_height: int
    glyphs: list[EmittedGlyph]
    codepoint_to_gid: dict[int, int] = field(default_factory=dict)
    kern_pairs: list[tuple[int, int, int, int, int]] = field(default_factory=list)
    fallback_symbol: str | None = None

    def __post_init__(self) -> None:
        if not self.codepoint_to_gid:
            self.codepoint_to_gid = {g.codepoint: g.glyph_id for g in self.glyphs}


def strike_glyphs_to_emitted_strike(
    glyphs: dict[str, StrikeGlyph],
    symbol_name: str,
    family: str,
    style: str,
    cap_px: int,
    headroom_px: int = 0,
    gap_px: int | None = None,
    alias_map: dict[int, int] | None = None,
    fallback_symbol: str | None = None,
) -> EmittedStrike:
    """Convert solved StrikeGlyphs into a tightly cropped LVGL v9 EmittedStrike."""
    if gap_px is None:
        if style == "italic":
            inter_gap = max(2, round(cap_px * 0.20))
        elif style == "bold":
            inter_gap = max(2, round(cap_px * 0.14))
        else:
            inter_gap = max(1, round(cap_px * 0.12))
    else:
        inter_gap = int(gap_px)
    if glyphs:
        sample_h = next(iter(glyphs.values())).height
    else:
        sample_h = headroom_px + cap_px + round(cap_px * 0.25)
    desc_px = max(0, sample_h - headroom_px - cap_px)

    emitted_glyphs: list[EmittedGlyph] = []
    codepoint_to_gid: dict[int, int] = {}

    for gid, ch in enumerate(sorted(glyphs.keys(), key=ord), start=1):
        g = glyphs[ch]
        cp = ord(ch)
        if ch in (" ", "\u00a0") or not np.any(g.bmp):
            adv = g.advance_px if g.advance_px > 0 else max(3, round(cap_px * 0.35))
            emitted_glyphs.append(
                EmittedGlyph(
                    codepoint=cp,
                    glyph_id=gid,
                    name=f"U+{cp:04X}",
                    advance_px=adv,
                    box_w=0,
                    box_h=0,
                    ofs_x=0,
                    ofs_y=0,
                    bitmap=np.zeros((0, 0), dtype=bool),
                )
            )
        else:
            ys, xs = np.where(g.bmp)
            r0, r1 = int(ys.min()), int(ys.max())
            c0, c1 = int(xs.min()), int(xs.max())
            cropped = np.asarray(g.bmp[r0 : r1 + 1, c0 : c1 + 1], dtype=bool)
            box_h = r1 - r0 + 1
            box_w = c1 - c0 + 1
            ofs_y = int(g.headroom_px + g.cap_px) - (r1 + 1)
            if "0" <= ch <= "9":
                tab_cell = max(int(g.advance_px), box_w)
                ofs_x = max(0, (tab_cell - box_w) // 2)
                adv = tab_cell + inter_gap
            else:
                ofs_x = 0
                adv = box_w + inter_gap
            emitted_glyphs.append(
                EmittedGlyph(
                    codepoint=cp,
                    glyph_id=gid,
                    name=f"U+{cp:04X}",
                    advance_px=adv,
                    box_w=box_w,
                    box_h=box_h,
                    ofs_x=ofs_x,
                    ofs_y=ofs_y,
                    bitmap=cropped,
                )
            )
        codepoint_to_gid[cp] = gid

    for alias_cp, canon_cp in (alias_map or {}).items():
        if canon_cp in codepoint_to_gid and alias_cp not in codepoint_to_gid:
            codepoint_to_gid[alias_cp] = codepoint_to_gid[canon_cp]

    return EmittedStrike(
        symbol_name=symbol_name,
        family=family,
        style=style,
        size_px=cap_px,
        line_height=sample_h,
        base_line=desc_px,
        cap_height=cap_px,
        x_height=round(cap_px * 0.72),
        glyphs=emitted_glyphs,
        codepoint_to_gid=codepoint_to_gid,
        fallback_symbol=fallback_symbol,
    )


def pack_1bpp_msb(bmp: np.ndarray) -> bytes:
    """
    Pack 1-bpp bitmap MSB-first row-by-row as a continuous bitstream with no per-row padding,
    padded with trailing zero bits to a byte boundary only at the end of the glyph.
    """
    arr = np.asarray(bmp, dtype=bool)
    if arr.size == 0 or arr.shape[0] == 0 or arr.shape[1] == 0:
        return b""
    flat = arr.reshape(-1)
    out = bytearray()
    cur = 0
    bit_cnt = 0
    for val in flat:
        cur = (cur << 1) | (1 if val else 0)
        bit_cnt += 1
        if bit_cnt == 8:
            out.append(cur)
            cur = 0
            bit_cnt = 0
    if bit_cnt > 0:
        out.append(cur << (8 - bit_cnt))
    return bytes(out)


def build_lvgl_cmaps(codepoint_to_gid: dict[int, int]) -> list[dict[str, Any]]:
    """
    Partition sorted codepoints -> glyph_ids into LVGL v9 cmap subtables.
    Enforces uint16_t offset limits (cp - range_start <= 0xFFFF) for 32-bit PUA ranges
    and uses SPARSE_FULL whenever homoglyph aliasing creates non-consecutive glyph_ids.
    """
    if not codepoint_to_gid:
        return []
    items = sorted(codepoint_to_gid.items(), key=lambda kv: kv[0])
    subtables: list[dict[str, Any]] = []
    i = 0
    n = len(items)

    while i < n:
        # Check for contiguous codepoint + consecutive glyph_id run >= 8
        j = i
        while (
            j + 1 < n
            and items[j + 1][0] == items[j][0] + 1
            and items[j + 1][1] == items[j][1] + 1
            and (items[j + 1][0] - items[i][0]) <= 0xFFFF
        ):
            j += 1
        run_len = j - i + 1
        if run_len >= 8:
            subtables.append(
                {
                    "type": "LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY",
                    "range_start": items[i][0],
                    "range_length": run_len,
                    "glyph_id_start": items[i][1],
                    "codes": [],
                    "gid_offsets": [],
                }
            )
            i = j + 1
            continue

        # Otherwise build a sparse chunk within uint16_t codepoint offset span
        start_code = items[i][0]
        chunk: list[tuple[int, int]] = []
        while i < n:
            # Break before a >=8 contiguous FORMAT0_TINY run
            k = i
            while (
                k + 1 < n
                and items[k + 1][0] == items[k][0] + 1
                and items[k + 1][1] == items[k][1] + 1
                and (items[k + 1][0] - items[i][0]) <= 0xFFFF
            ):
                k += 1
            if (k - i + 1) >= 8:
                break
            if items[i][0] - start_code > 0xFFFF:
                break
            chunk.append(items[i])
            i += 1

        min_gid = min(gid for _, gid in chunk)
        is_consecutive_gids = all(gid == min_gid + idx for idx, (_, gid) in enumerate(chunk)) and (
            chunk[0][1] == min_gid
        )
        if is_consecutive_gids:
            subtables.append(
                {
                    "type": "LV_FONT_FMT_TXT_CMAP_SPARSE_TINY",
                    "range_start": start_code,
                    "range_length": chunk[-1][0] - start_code + 1,
                    "glyph_id_start": min_gid,
                    "codes": [cp for cp, _ in chunk],
                    "gid_offsets": [],
                }
            )
        else:
            subtables.append(
                {
                    "type": "LV_FONT_FMT_TXT_CMAP_SPARSE_FULL",
                    "range_start": start_code,
                    "range_length": chunk[-1][0] - start_code + 1,
                    "glyph_id_start": min_gid,
                    "codes": [cp for cp, _ in chunk],
                    "gid_offsets": [gid - min_gid for _, gid in chunk],
                }
            )
    return subtables


def emit_lvgl_c_and_h(strike: EmittedStrike, out_c_path: Path) -> int:
    """Emit bit-exact LVGL >= 9.6.0 1-bpp C/H font files and return .rodata footprint in bytes."""
    out_c_path.parent.mkdir(parents=True, exist_ok=True)
    sym = strike.symbol_name
    guard = sym.upper()

    bmp_offsets: list[int] = []
    total_bmp = 0
    bmp_lines: list[str] = []
    needs_large_fmt = False
    for g in strike.glyphs:
        bmp_offsets.append(total_bmp)
        packed = g.pack_1bpp_bytes()
        if g.box_w > 255 or g.box_h > 255 or g.ofs_x < -128 or g.ofs_x > 127 or g.ofs_y < -128 or g.ofs_y > 127:
            needs_large_fmt = True
        bmp_lines.append(f"    /* GID {g.glyph_id} U+{g.codepoint:04X} ({g.box_w}x{g.box_h}) */")
        for idx in range(0, len(packed), 12):
            bmp_lines.append("    " + ", ".join(f"0x{b:02x}" for b in packed[idx : idx + 12]) + ",")
        total_bmp += len(packed)
    if total_bmp == 0:
        bmp_lines.append("    0x00")

    cmaps = build_lvgl_cmaps(strike.codepoint_to_gid)
    cmap_arrays: list[str] = []
    cmap_rom_bytes = len(cmaps) * 24
    for c_idx, cm in enumerate(cmaps):
        if cm["codes"]:
            offsets = [f"0x{c - cm['range_start']:04x}" for c in cm["codes"]]
            cmap_arrays.append(f"static const uint16_t unicode_list_{c_idx}[] = {{")
            for k in range(0, len(offsets), 10):
                cmap_arrays.append("    " + ", ".join(offsets[k : k + 10]) + ",")
            cmap_arrays.append("};")
            cmap_rom_bytes += len(offsets) * 2
        if cm["gid_offsets"]:
            g_offs = [str(v) for v in cm["gid_offsets"]]
            cmap_arrays.append(f"static const uint16_t glyph_id_ofs_list_{c_idx}[] = {{")
            for k in range(0, len(g_offs), 12):
                cmap_arrays.append("    " + ", ".join(g_offs[k : k + 12]) + ",")
            cmap_arrays.append("};")
            cmap_rom_bytes += len(g_offs) * 2

    lines = [
        f"/* Auto-generated by epd-font v4.1.0 (SPEC-EPD-TILE-001 v2.0) — {sym} ({strike.size_px} px, 1-bpp) */",
        "#ifdef __has_include",
        '    #if __has_include("lvgl.h")',
        '        #include "lvgl.h"',
        "    #else",
        '        #include "lvgl/lvgl.h"',
        "    #endif",
        "#else",
        '    #include "lvgl/lvgl.h"',
        "#endif",
        "",
        f"#ifndef {guard}",
        f"#define {guard} 1",
        "#endif",
        f"#if {guard}",
        "",
    ]
    if needs_large_fmt:
        lines.extend(
            [
                "#if !defined(LV_FONT_FMT_TXT_LARGE) || !LV_FONT_FMT_TXT_LARGE",
                '#error "This font requires LV_FONT_FMT_TXT_LARGE=1 in lv_conf.h"',
                "#endif",
                "",
            ]
        )

    lines.extend(
        [
            "static LV_ATTRIBUTE_LARGE_CONST const uint8_t glyph_bitmap[] = {",
            *bmp_lines,
            "};",
            "",
            "static const lv_font_fmt_txt_glyph_dsc_t glyph_dsc[] = {",
            "    {.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0},",
        ]
    )
    for idx, g in enumerate(strike.glyphs):
        comma = "," if idx + 1 < len(strike.glyphs) else ""
        lines.append(
            f"    {{.bitmap_index = {bmp_offsets[idx]}, .adv_w = {g.adv_w_fp4}, "
            f".box_w = {g.box_w}, .box_h = {g.box_h}, .ofs_x = {g.ofs_x}, .ofs_y = {g.ofs_y}}}{comma}"
        )
    lines.extend(["};", ""])
    if cmap_arrays:
        lines.extend(cmap_arrays)
        lines.append("")

    if cmaps:
        lines.append("static const lv_font_fmt_txt_cmap_t cmaps[] = {")
        for c_idx, cm in enumerate(cmaps):
            comma = "," if c_idx + 1 < len(cmaps) else ""
            u_list = f"unicode_list_{c_idx}" if cm["codes"] else "NULL"
            g_list = f"glyph_id_ofs_list_{c_idx}" if cm["gid_offsets"] else "NULL"
            lines.extend(
                [
                    "    {",
                    f"        .range_start = {cm['range_start']}, .range_length = {cm['range_length']}, .glyph_id_start = {cm['glyph_id_start']},",
                    f"        .unicode_list = {u_list}, .glyph_id_ofs_list = {g_list}, .list_length = {len(cm['codes'])}, .type = {cm['type']}",
                    f"    }}{comma}",
                ]
            )
        lines.extend(["};", ""])

    cmaps_ptr = "cmaps" if cmaps else "NULL"
    fb_sym = strike.fallback_symbol if (strike.fallback_symbol and strike.fallback_symbol != sym) else None
    fb_extern = f"extern const lv_font_t {fb_sym};\n" if fb_sym else ""
    fb_ptr = f"&{fb_sym}" if fb_sym else "NULL"

    lines.extend(
        [
            fb_extern + "static const lv_font_fmt_txt_dsc_t font_dsc = {",
            "    .glyph_bitmap = glyph_bitmap,",
            "    .glyph_dsc = glyph_dsc,",
            f"    .cmaps = {cmaps_ptr},",
            "    .kern_dsc = NULL,",
            "    .kern_scale = 0,",
            f"    .cmap_num = {len(cmaps)},",
            "    .bpp = 1,",
            "    .kern_classes = 0,",
            "    .bitmap_format = 0,",
            "};",
            "",
            f"const lv_font_t {sym} = {{",
            "    .get_glyph_dsc = lv_font_get_glyph_dsc_fmt_txt,",
            "    .get_glyph_bitmap = lv_font_get_bitmap_fmt_txt,",
            f"    .line_height = {strike.line_height},",
            f"    .base_line = {strike.base_line},",
            "#if LV_VERSION_CHECK(9, 6, 0) || LVGL_VERSION_MAJOR >= 10",
            f"    .cap_height = {strike.cap_height},",
            f"    .x_height = {strike.x_height},",
            "#endif",
            "    .subpx = LV_FONT_SUBPX_NONE,",
            "    .underline_position = -1,",
            "    .underline_thickness = 1,",
            "#if LV_VERSION_CHECK(9, 3, 0) || (LVGL_VERSION_MAJOR == 9 && LVGL_VERSION_MINOR >= 3) || LVGL_VERSION_MAJOR > 9",
            "    .static_bitmap = 0,",
            "#endif",
            "    .dsc = &font_dsc,",
            "#if LVGL_VERSION_MAJOR >= 9",
            f"    .fallback = {fb_ptr},",
            "#endif",
            "    .user_data = NULL,",
            "};",
            "",
            f"#endif /* {guard} */",
        ]
    )
    out_c_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    h_path = out_c_path.with_suffix(".h")
    h_guard = f"LV_FONT_{guard}_H"
    h_lines = [
        f"#ifndef {h_guard}",
        f"#define {h_guard}",
        "",
        "#ifdef __has_include",
        '    #if __has_include("lvgl.h")',
        '        #include "lvgl.h"',
        "    #else",
        '        #include "lvgl/lvgl.h"',
        "    #endif",
        "#else",
        '    #include "lvgl/lvgl.h"',
        "#endif",
        "",
        f"extern const lv_font_t {sym};",
        "",
        f"#endif /* {h_guard} */",
    ]
    h_path.write_text("\n".join(h_lines) + "\n", encoding="utf-8")

    return total_bmp + (len(strike.glyphs) + 1) * 8 + cmap_rom_bytes + 64


def export_strike_vault(strikes: list[EmittedStrike], out_path: Path) -> Path:
    """Serialize all compiled strikes into build/dist/humid1_epd_vault.json.gz."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "schema_version": "4.1.0",
        "spec_id": "SPEC-EPD-TILE-001",
        "strikes": {},
    }
    for s in strikes:
        gid_map = {g.glyph_id: g for g in s.glyphs}
        glyph_records = []
        for cp, gid in sorted(s.codepoint_to_gid.items()):
            g = gid_map[gid]
            glyph_records.append(
                {
                    "cp": cp,
                    "gid": gid,
                    "adv_w_fp4": g.adv_w_fp4,
                    "box_w": g.box_w,
                    "box_h": g.box_h,
                    "ofs_x": g.ofs_x,
                    "ofs_y": g.ofs_y,
                    "rows": g.rows,
                    "profile": g.profile,
                }
            )
        payload["strikes"][s.symbol_name] = {
            "family": s.family,
            "style": s.style,
            "size_px": s.size_px,
            "line_height": s.line_height,
            "base_line": s.base_line,
            "cap_height": s.cap_height,
            "x_height": s.x_height,
            "source_ttf": "hybrid_binpack_v4.1",
            "glyphs": glyph_records,
            "kern_pairs": [],
        }

    with gzip.open(out_path, "wt", encoding="utf-8") as gz:
        json.dump(payload, gz, separators=(",", ":"))
    return out_path


def export_metrics_csv(strike: EmittedStrike, out_dir: Path) -> Path:
    """Export per-strike character width CSV manifest including all aliased codepoints."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w_path = out_dir / f"char_widths_{strike.symbol_name}.csv"
    gid_map = {g.glyph_id: g for g in strike.glyphs}
    with w_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["codepoint_hex", "codepoint_dec", "glyph_id", "adv_w_fp4", "adv_px", "box_w", "box_h", "ofs_x", "ofs_y"])
        for cp, gid in sorted(strike.codepoint_to_gid.items()):
            g = gid_map[gid]
            writer.writerow([f"0x{cp:04X}", cp, gid, g.adv_w_fp4, g.advance_px, g.box_w, g.box_h, g.ofs_x, g.ofs_y])

    k_path = out_dir / f"kern_pairs_{strike.symbol_name}.csv"
    with k_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["left_cp_hex", "right_cp_hex", "left_gid", "right_gid", "kern_px"])
    return w_path


def write_pbm_p1(bitmap: np.ndarray, out_path: Path) -> None:
    """Write ASCII P1 Portable Bitmap (1 = ink, 0 = white)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(bitmap, dtype=np.uint8)
    h, w = arr.shape if arr.size > 0 else (1, 1)
    if arr.size == 0:
        arr = np.zeros((1, 1), dtype=np.uint8)
    rows = [" ".join("1" if v else "0" for v in arr[r]) for r in range(h)]
    out_path.write_text(f"P1\n{w} {h}\n" + "\n".join(rows) + "\n", encoding="utf-8")


def export_bdf(strike: EmittedStrike, out_path: Path, dpi: float = 188.15) -> Path:
    """Serialize strike to Adobe BDF 2.2 format."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    dpi_i = round(dpi)
    font_ascent = strike.line_height - strike.base_line
    font_descent = strike.base_line
    gid_map = {g.glyph_id: g for g in strike.glyphs}
    mapped = sorted(strike.codepoint_to_gid.items())

    lines = [
        "STARTFONT 2.2",
        f"COMMENT Generated by epd-font v4.1.0 ({strike.symbol_name})",
        f"FONT -Humidyne-{strike.symbol_name}-R-Normal--{strike.size_px}-{strike.size_px * 10}-{dpi_i}-{dpi_i}-P-0-ISO10646-1",
        f"SIZE {strike.size_px} {dpi_i} {dpi_i}",
        f"FONTBOUNDINGBOX {strike.size_px} {strike.line_height} 0 {-font_descent}",
        "STARTPROPERTIES 4",
        f"FONT_ASCENT {font_ascent}",
        f"FONT_DESCENT {font_descent}",
        f"PIXEL_SIZE {strike.size_px}",
        f"RESOLUTION_Y {dpi_i}",
        "ENDPROPERTIES",
        f"CHARS {len(mapped)}",
    ]

    for cp, gid in mapped:
        g = gid_map[gid]
        swidth = round(g.advance_px * 72000.0 / (max(1, strike.size_px) * max(1, dpi_i)))
        lines.extend(
            [
                f"STARTCHAR U+{cp:04X}",
                f"ENCODING {cp}",
                f"SWIDTH {swidth} 0",
                f"DWIDTH {g.advance_px} 0",
                f"BBX {g.box_w} {g.box_h} {g.ofs_x} {g.ofs_y}",
                "BITMAP",
            ]
        )
        if g.box_w == 0 or g.box_h == 0:
            lines.append("00")
        else:
            arr = np.asarray(g.bitmap, dtype=bool)
            row_bytes = (g.box_w + 7) // 8
            for r in range(g.box_h):
                bits = "".join("1" if arr[r, c] else "0" for c in range(g.box_w)).ljust(row_bytes * 8, "0")
                hex_row = "".join(f"{int(bits[b * 8 : (b + 1) * 8], 2):02X}" for b in range(row_bytes))
                lines.append(hex_row)
        lines.append("ENDCHAR")

    lines.append("ENDFONT")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
