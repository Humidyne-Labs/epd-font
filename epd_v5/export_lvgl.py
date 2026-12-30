"""LVGL >= 9.6.0 1-bpp C/H Font Exporter, CMake Component & Icon Macro Emitter (H1OS v5.0.0)."""

from __future__ import annotations

__all__ = [
    "EXPORT_VERSION",
    "LVGLClipError",
    "LVGLCmapSubtable",
    "LVGLCmapType",
    "build_lvgl_cmaps",
    "emit_lvgl_strike",
    "emit_pack_headers_and_cmake",
    "emit_strike_metrics_csv",
    "pack_1bpp_msb",
]

import csv
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import numpy as np

from epd_v5.pack_config import ConfigError, IconsManifestConfig, PackConfig

if TYPE_CHECKING:
    from pathlib import Path

    from numpy.typing import NDArray

    from epd_v5.bitmap_source import CompiledGlyph, CompiledStrike

EXPORT_VERSION = "5.1.0"
UINT16_MAX = 0xFFFF
MIN_FORMAT0_RUN_LEN = 8
UINT8_MAX_GID = 255


class LVGLClipError(ValueError):
    """Raised when a glyph bounding box exceeds the strike's LVGL [0, line_height] clip box."""

    def __init__(self, symbol_name: str, detail: str) -> None:
        """Initialize with strike symbol name and clipping violation detail."""
        super().__init__(f"LVGL vertical clipping in {symbol_name}: {detail}")


LVGLCmapType = Literal[
    "LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY", "LV_FONT_FMT_TXT_CMAP_SPARSE_TINY"
]


@dataclass(frozen=True, slots=True)
class LVGLCmapSubtable:
    """Typed LVGL v9 cmap subtable descriptor."""

    cmap_type: LVGLCmapType
    range_start: int
    range_length: int
    glyph_id_start: int
    codes: tuple[int, ...] = ()


def pack_1bpp_msb(bitmap: NDArray[np.uint8] | NDArray[np.bool_]) -> bytes:
    """Pack a (box_h, box_w) uint8/bool bitmap into continuous MSB-first 1-bpp LVGL bytes."""
    if bitmap.size == 0:
        return b""
    flat = (np.asarray(bitmap, dtype=np.uint8).ravel() > 0).astype(np.uint8)
    pad = (-len(flat)) % 8
    if pad:
        flat = np.pad(flat, (0, pad), mode="constant", constant_values=0)
    return np.packbits(flat, bitorder="big").tobytes()


def _make_sparse_cmap(chunk: list[tuple[int, int]]) -> LVGLCmapSubtable:
    return LVGLCmapSubtable(
        cmap_type="LV_FONT_FMT_TXT_CMAP_SPARSE_TINY",
        range_start=chunk[0][0],
        range_length=chunk[-1][0] - chunk[0][0] + 1,
        glyph_id_start=chunk[0][1],
        codes=tuple(c for c, _ in chunk),
    )


def build_lvgl_cmaps(sorted_cp_gid: list[tuple[int, int]]) -> list[LVGLCmapSubtable]:
    """Partition sorted (codepoint, gid) pairs into uint16-safe LVGL v9 cmap subtables."""
    if not sorted_cp_gid:
        return []

    runs: list[list[tuple[int, int]]] = []
    cur: list[tuple[int, int]] = [sorted_cp_gid[0]]
    for cp, gid in sorted_cp_gid[1:]:
        prev_cp, prev_gid = cur[-1]
        if cp == prev_cp + 1 and gid == prev_gid + 1:
            cur.append((cp, gid))
        else:
            runs.append(cur)
            cur = [(cp, gid)]
    runs.append(cur)

    cmaps: list[LVGLCmapSubtable] = []
    sparse_buf: list[tuple[int, int]] = []

    def _flush_sparse() -> None:
        nonlocal sparse_buf
        if not sparse_buf:
            return
        chunk: list[tuple[int, int]] = [sparse_buf[0]]
        for cp, gid in sparse_buf[1:]:
            if (cp - chunk[0][0]) <= UINT16_MAX and gid == chunk[-1][1] + 1:
                chunk.append((cp, gid))
            else:
                cmaps.append(_make_sparse_cmap(chunk))
                chunk = [(cp, gid)]
        cmaps.append(_make_sparse_cmap(chunk))
        sparse_buf = []

    for run in runs:
        if len(run) >= MIN_FORMAT0_RUN_LEN:
            _flush_sparse()
            cmaps.append(
                LVGLCmapSubtable(
                    cmap_type="LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY",
                    range_start=run[0][0],
                    range_length=len(run),
                    glyph_id_start=run[0][1],
                )
            )
        else:
            sparse_buf.extend(run)
    _flush_sparse()
    return cmaps


def _lvgl_header_preamble(banner_lines: list[str]) -> list[str]:
    return [
        *banner_lines,
        "#pragma once",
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
        "#ifdef __cplusplus",
        'extern "C" {',
        "#endif",
        "",
    ]


def _format_bitmap_and_dsc(
    glyphs: list[CompiledGlyph],
) -> tuple[list[str], list[str], int]:
    bmp_lines: list[str] = []
    dsc_lines: list[str] = [
        "    {.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0},"
    ]
    total_bmp = 0
    for idx, g in enumerate(glyphs):
        packed = pack_1bpp_msb(g.bitmap)
        bmp_lines.append(
            f"    /* GID {idx + 1} U+{g.codepoint:04X} {g.name} ({g.box_w}x{g.box_h}) */"
        )
        bmp_lines.extend(
            "    " + ", ".join(f"0x{b:02x}" for b in packed[off : off + 12]) + ","
            for off in range(0, len(packed), 12)
        )
        comma = "," if idx + 1 < len(glyphs) else ""
        dsc_lines.append(
            f"    {{.bitmap_index = {total_bmp}, .adv_w = {g.advance_px * 16}, "
            f".box_w = {g.box_w}, .box_h = {g.box_h}, .ofs_x = {g.ofs_x}, .ofs_y = {g.ofs_y}}}{comma}"
        )
        total_bmp += len(packed)
    if total_bmp == 0:
        bmp_lines.append("    0x00")
    return bmp_lines, dsc_lines, total_bmp


def _format_cmaps_section(cmaps: list[LVGLCmapSubtable]) -> tuple[list[str], int]:
    lines: list[str] = []
    cmap_bytes = len(cmaps) * 24
    for c_idx, cm in enumerate(cmaps):
        if cm.codes:
            offs = [f"0x{c - cm.range_start:04x}" for c in cm.codes]
            lines.append(f"static const uint16_t unicode_list_{c_idx}[] = {{")
            lines.extend(
                "    " + ", ".join(offs[k : k + 10]) + ","
                for k in range(0, len(offs), 10)
            )
            lines.extend(["};", ""])
            cmap_bytes += len(offs) * 2

    if cmaps:
        lines.append("static const lv_font_fmt_txt_cmap_t cmaps[] = {")
        for c_idx, cm in enumerate(cmaps):
            comma = "," if c_idx + 1 < len(cmaps) else ""
            u_list = f"unicode_list_{c_idx}" if cm.codes else "NULL"
            lines.extend(
                [
                    "    {",
                    f"        .range_start = {cm.range_start}, .range_length = {cm.range_length}, .glyph_id_start = {cm.glyph_id_start},",
                    f"        .unicode_list = {u_list}, .glyph_id_ofs_list = NULL, .list_length = {len(cm.codes)}, .type = {cm.cmap_type}",
                    f"    }}{comma}",
                ]
            )
        lines.extend(["};", ""])
    return lines, cmap_bytes


def _format_kerning_section(
    kern_pairs: tuple[tuple[int, int, int], ...],
    cp_to_gid: dict[int, int],
    max_gid: int,
) -> tuple[list[str], int, bool]:
    valid_kerns = sorted(
        (cp_to_gid[l_cp], cp_to_gid[r_cp], max(-128, min(127, int(k_px))))
        for l_cp, r_cp, k_px in kern_pairs
        if l_cp in cp_to_gid and r_cp in cp_to_gid and k_px != 0
    )
    if not valid_kerns:
        return [], 0, False

    kern_id_type = "uint8_t" if max_gid <= UINT8_MAX_GID else "uint16_t"
    kern_id_flag = 0 if max_gid <= UINT8_MAX_GID else 1
    id_elems = [f"{lg}, {rg}" for lg, rg, _ in valid_kerns]
    val_elems = [str(kv) for _, _, kv in valid_kerns]

    lines = [f"static const {kern_id_type} kern_pair_glyph_ids[] = {{"]
    lines.extend(
        "    " + ", ".join(id_elems[k : k + 8]) + ","
        for k in range(0, len(id_elems), 8)
    )
    lines.extend(["};", "", "static const int8_t kern_pair_values[] = {"])
    lines.extend(
        "    " + ", ".join(val_elems[k : k + 16]) + ","
        for k in range(0, len(val_elems), 16)
    )
    lines.extend(
        [
            "};",
            "",
            "static const lv_font_fmt_txt_kern_pair_t kern_pairs = {",
            "    .glyph_ids = kern_pair_glyph_ids,",
            "    .values = kern_pair_values,",
            f"    .pair_cnt = {len(valid_kerns)},",
            f"    .glyph_ids_size = {kern_id_flag},",
            "};",
            "",
        ]
    )
    kern_bytes = len(valid_kerns) * ((2 if max_gid <= UINT8_MAX_GID else 4) + 1) + 16
    return lines, kern_bytes, True


def _validate_zero_clipping(strike: CompiledStrike) -> None:
    """Enforce LVGL zero-clipping bounds: -base_line <= ofs_y and ofs_y + box_h <= ascent."""
    ascent = strike.line_height - strike.base_line
    for g in strike.glyphs:
        if g.box_h <= 0:
            continue
        top = g.ofs_y + g.box_h
        if top > ascent:
            raise LVGLClipError(
                strike.symbol_name,
                f"U+{g.codepoint:04X} top {top} > ascent {ascent} "
                f"(line_height={strike.line_height}, base_line={strike.base_line})",
            )
        if g.ofs_y < -strike.base_line:
            raise LVGLClipError(
                strike.symbol_name,
                f"U+{g.codepoint:04X} ofs_y {g.ofs_y} < -base_line {-strike.base_line}",
            )


def emit_lvgl_strike(
    strike: CompiledStrike, src_dir: Path, inc_dir: Path
) -> tuple[Path, Path, int]:
    """Emit LVGL >= 9.6.0 1-bpp .c/.h files for one CompiledStrike; return (c_path, h_path, rodata_bytes)."""
    _validate_zero_clipping(strike)
    src_dir.mkdir(parents=True, exist_ok=True)
    inc_dir.mkdir(parents=True, exist_ok=True)

    sym, guard = strike.symbol_name, strike.symbol_name.upper()
    c_path, h_path = src_dir / f"{sym}.c", inc_dir / f"{sym}.h"

    glyphs = sorted(strike.glyphs, key=lambda g: g.codepoint)
    cp_to_gid = {g.codepoint: idx + 1 for idx, g in enumerate(glyphs)}
    bmp_lines, dsc_lines, total_bmp = _format_bitmap_and_dsc(glyphs)
    cmaps = build_lvgl_cmaps([(g.codepoint, cp_to_gid[g.codepoint]) for g in glyphs])
    cmap_lines, cmap_bytes = _format_cmaps_section(cmaps)
    kern_lines, kern_bytes, has_kerns = _format_kerning_section(
        strike.kern_pairs, cp_to_gid, len(glyphs)
    )

    fb_decl = (
        [f"LV_FONT_DECLARE({strike.fallback_symbol});", ""]
        if strike.fallback_symbol
        else []
    )
    fb_expr = f"&{strike.fallback_symbol}" if strike.fallback_symbol else "NULL"

    c_lines = [
        f"/* Auto-generated by epd-font v{EXPORT_VERSION} — {sym} ({strike.size_px} px, 1-bpp) */",
        f'#include "{sym}.h"',
        "",
        f"#ifndef {guard}",
        f"#define {guard} 1",
        "#endif",
        f"#if {guard}",
        "",
        "static LV_ATTRIBUTE_LARGE_CONST const uint8_t glyph_bitmap[] = {",
        *bmp_lines,
        "};",
        "",
        "static const lv_font_fmt_txt_glyph_dsc_t glyph_dsc[] = {",
        *dsc_lines,
        "};",
        "",
        *cmap_lines,
        *kern_lines,
        *fb_decl,
        "static const lv_font_fmt_txt_dsc_t font_dsc = {",
        "    .glyph_bitmap = glyph_bitmap,",
        "    .glyph_dsc = glyph_dsc,",
        f"    .cmaps = {'cmaps' if cmaps else 'NULL'},",
        f"    .kern_dsc = {'&kern_pairs' if has_kerns else 'NULL'},",
        f"    .kern_scale = {16 if has_kerns else 0},",
        f"    .cmap_num = {len(cmaps)},",
        "    .bpp = 1,",
        "    .kern_classes = 0,",
        "    .bitmap_format = LV_FONT_FMT_TXT_PLAIN,",
        "};",
        "",
        f"const lv_font_t {sym} = {{",
        "    .get_glyph_dsc = lv_font_get_glyph_dsc_fmt_txt,",
        "    .get_glyph_bitmap = lv_font_get_bitmap_fmt_txt,",
        "    .release_glyph = NULL,",
        f"    .line_height = {strike.line_height},",
        f"    .base_line = {strike.base_line},",
        "    .subpx = LV_FONT_SUBPX_NONE,",
        "    .underline_position = -1,",
        "    .underline_thickness = 1,",
        "    .dsc = &font_dsc,",
        f"    .fallback = {fb_expr},",
        "    .user_data = NULL,",
        "};",
        "",
        f"#endif /* {guard} */",
        "",
    ]
    c_path.write_text("\n".join(c_lines), encoding="utf-8")

    h_lines = [
        *_lvgl_header_preamble(
            [f"/* Auto-generated by epd-font v{EXPORT_VERSION} — {sym} */"]
        ),
        f"LV_FONT_DECLARE({sym});",
        "",
        "#ifdef __cplusplus",
        "}",
        "#endif",
        "",
    ]
    h_path.write_text("\n".join(h_lines), encoding="utf-8")

    # Estimate .rodata size: bitmap + glyph_dsc (8 bytes/entry) + cmaps + kern + structs
    rodata_bytes = total_bmp + (len(glyphs) + 1) * 8 + cmap_bytes + kern_bytes + 88
    return c_path, h_path, rodata_bytes


def emit_strike_metrics_csv(
    strike: CompiledStrike, metrics_dir: Path
) -> tuple[Path, Path]:
    """Emit per-strike char_widths_<sym>.csv and kern_pairs_<sym>.csv for offline/MCP audits."""
    metrics_dir.mkdir(parents=True, exist_ok=True)
    sym = strike.symbol_name
    widths_path = metrics_dir / f"char_widths_{sym}.csv"
    kerns_path = metrics_dir / f"kern_pairs_{sym}.csv"

    with widths_path.open("w", encoding="utf-8", newline="") as wf:
        writer = csv.writer(wf)
        writer.writerow(
            [
                "unicode_dec",
                "char",
                "adv_w_raw",
                "width_px",
                "box_w",
                "box_h",
                "ofs_x",
                "ofs_y",
            ]
        )
        for g in sorted(strike.glyphs, key=lambda item: item.codepoint):
            adv_raw = g.advance_px * 16
            writer.writerow(
                [
                    g.codepoint,
                    chr(g.codepoint),
                    adv_raw,
                    f"{adv_raw / 16.0:.2f}",
                    g.box_w,
                    g.box_h,
                    g.ofs_x,
                    g.ofs_y,
                ]
            )

    with kerns_path.open("w", encoding="utf-8", newline="") as kf:
        writer = csv.writer(kf)
        writer.writerow(
            [
                "left_code",
                "right_code",
                "left_char",
                "right_char",
                "kern_raw_16th",
                "kern_px",
            ]
        )
        for l_cp, r_cp, k_px in sorted(strike.kern_pairs):
            if k_px == 0:
                continue
            writer.writerow(
                [
                    l_cp,
                    r_cp,
                    chr(l_cp),
                    chr(r_cp),
                    k_px * 16,
                    f"{float(k_px):.2f}",
                ]
            )
    return widths_path, kerns_path


def _utf8_c_escape(cp: int) -> str:
    return "".join(f"\\x{b:02x}" for b in chr(cp).encode("utf-8"))


def emit_pack_headers_and_cmake(
    strikes: list[CompiledStrike],
    pack_cfg: PackConfig,
    icons_cfg: IconsManifestConfig,
    *,
    dist_dir: Path,
) -> tuple[Path, Path, Path]:
    """Emit LV_CONF_INTERNAL_H-safe h1os_fonts.h, humid1_fonts.h shim, and ESP-IDF CMakeLists.txt."""
    inc_dir = dist_dir / "include"
    inc_dir.mkdir(parents=True, exist_ok=True)

    primary_h = inc_dir / pack_cfg.output.primary_header
    compat_h = inc_dir / pack_cfg.output.compat_header
    cmake_path = dist_dir / "CMakeLists.txt"

    sym_set = {st.symbol_name for st in strikes}
    for role, target in pack_cfg.semantic_roles.items():
        if target not in sym_set:
            raise ConfigError.invalid_field(
                "semantic_roles",
                f"role {role!r} targets unknown font symbol {target!r}",
            )

    default_sym = pack_cfg.semantic_roles.get(
        "H1OS_FONT_UI_BODY",
        strikes[0].symbol_name if strikes else "h1os_font_epd_sans_normal_14",
    )
    custom_decl_items = " \\\n    ".join(
        f"LV_FONT_DECLARE({st.symbol_name})" for st in strikes
    )

    h_lines = [
        f"/* Auto-generated by epd-font v{EXPORT_VERSION} — H1OS v5.1.0 1-BPP EPD Font Pack */",
        f"/* SPDX-License-Identifier: {pack_cfg.spdx_license} */",
        "/* Third-party license texts bundled in ./licenses/ and ./NOTICE.txt */",
        "",
        "/* Split include guards allow h1os_fonts.h to be included both by lv_conf_internal.h",
        " * (via CONFIG_LV_FONT_CUSTOM_INCLUDE, before lv_font.h) and again by application code. */",
        "#if defined(LV_CONF_INTERNAL_H) && !defined(LV_FONT_H)",
        "",
        "#ifndef H1OS_FONTS_LV_CONF_GUARD",
        "#define H1OS_FONTS_LV_CONF_GUARD",
        "",
        "#ifndef LV_FONT_CUSTOM_DECLARE",
        f"#define LV_FONT_CUSTOM_DECLARE \\\n    {custom_decl_items}",
        "#endif",
        "",
        "#ifndef LV_FONT_DEFAULT",
        f"#define LV_FONT_DEFAULT (&{default_sym})",
        "#endif",
        "",
        "#endif /* H1OS_FONTS_LV_CONF_GUARD */",
        "",
        "#else /* !(defined(LV_CONF_INTERNAL_H) && !defined(LV_FONT_H)) */",
        "",
        "#ifndef H1OS_FONTS_APP_GUARD",
        "#define H1OS_FONTS_APP_GUARD",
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
        "#ifdef __cplusplus",
        'extern "C" {',
        "#endif",
        "",
        "/* ── Font Declarations ─────────────────────────────────────────────────── */",
        *(f"LV_FONT_DECLARE({st.symbol_name});" for st in strikes),
        "",
        "/* ── Semantic H1OS UI Roles ────────────────────────────────────────────── */",
        *(
            f"#define {role} (&{target})"
            for role, target in pack_cfg.semantic_roles.items()
        ),
        "",
        "/* ── Tier-1 UI Icon UTF-8 String Literals ──────────────────────────────── */",
    ]
    for suite in icons_cfg.suites:
        h_lines.extend(
            f'#define {suite.prefix}{glyph.name} "{_utf8_c_escape(glyph.codepoint)}" /* U+{glyph.codepoint:04X} */'
            for glyph in suite.glyphs
        )
    h_lines.extend(
        [
            "",
            "#ifdef __cplusplus",
            "}",
            "#endif",
            "",
            "#endif /* H1OS_FONTS_APP_GUARD */",
            "",
            "#endif /* defined(LV_CONF_INTERNAL_H) && !defined(LV_FONT_H) */",
            "",
        ]
    )
    primary_h.write_text("\n".join(h_lines), encoding="utf-8")

    compat_h.write_text(
        f'/* Compatibility shim for H1OS v5.0.0 */\n#pragma once\n#include "{primary_h.name}"\n',
        encoding="utf-8",
    )

    src_list = "\n".join(f'        "src/{st.symbol_name}.c"' for st in strikes)
    cmake_lines = [
        "# Auto-generated ESP-IDF component for H1OS v5.0.0 1-BPP EPD Font Pack",
        "idf_component_register(",
        "    SRCS",
        src_list,
        '    INCLUDE_DIRS "include"',
        "    REQUIRES lvgl",
        ")",
        "",
    ]
    cmake_path.write_text("\n".join(cmake_lines), encoding="utf-8")
    return primary_h, compat_h, cmake_path
