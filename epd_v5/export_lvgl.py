"""LVGL >= 9.6.0 1-bpp C/H Font Exporter, CMake Component & Icon Macro Emitter (H1OS v5.0.0)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from epd_v5.bitmap_source import CompiledStrike

EXPORT_VERSION = "5.0.0"


def pack_1bpp_msb(bitmap: np.ndarray) -> bytes:
    """Pack a (box_h, box_w) uint8/bool bitmap into continuous MSB-first 1-bpp LVGL bytes."""
    if bitmap.size == 0:
        return b""
    flat = (np.asarray(bitmap, dtype=np.uint8).ravel() > 0).astype(np.uint8)
    pad = (-len(flat)) % 8
    if pad:
        flat = np.pad(flat, (0, pad), mode="constant", constant_values=0)
    packed = np.packbits(flat, bitorder="big")
    return packed.tobytes()


def build_lvgl_cmaps(sorted_cp_gid: list[tuple[int, int]]) -> list[dict[str, Any]]:
    """Partition sorted (codepoint, gid) pairs into uint16-safe LVGL v9 cmap subtables."""
    if not sorted_cp_gid:
        return []

    # Group into contiguous blocks (FORMAT0_TINY) or sparse chunks within 0xFFFF span (SPARSE_TINY)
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

    cmaps: list[dict[str, Any]] = []
    sparse_buf: list[tuple[int, int]] = []

    def _flush_sparse() -> None:
        nonlocal sparse_buf
        if not sparse_buf:
            return
        # Chunk so every cp - range_start fits in uint16_t AND gids are contiguous per chunk
        chunk: list[tuple[int, int]] = [sparse_buf[0]]
        for cp, gid in sparse_buf[1:]:
            if (cp - chunk[0][0]) <= 0xFFFF and gid == chunk[-1][1] + 1:
                chunk.append((cp, gid))
            else:
                cmaps.append(
                    {
                        "type": "LV_FONT_FMT_TXT_CMAP_SPARSE_TINY",
                        "range_start": chunk[0][0],
                        "range_length": chunk[-1][0] - chunk[0][0] + 1,
                        "glyph_id_start": chunk[0][1],
                        "codes": [c for c, _ in chunk],
                    }
                )
                chunk = [(cp, gid)]
        cmaps.append(
            {
                "type": "LV_FONT_FMT_TXT_CMAP_SPARSE_TINY",
                "range_start": chunk[0][0],
                "range_length": chunk[-1][0] - chunk[0][0] + 1,
                "glyph_id_start": chunk[0][1],
                "codes": [c for c, _ in chunk],
            }
        )
        sparse_buf = []

    for run in runs:
        if len(run) >= 8:
            _flush_sparse()
            cmaps.append(
                {
                    "type": "LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY",
                    "range_start": run[0][0],
                    "range_length": len(run),
                    "glyph_id_start": run[0][1],
                    "codes": [],
                }
            )
        else:
            sparse_buf.extend(run)
    _flush_sparse()
    return cmaps


def emit_lvgl_strike(strike: CompiledStrike, src_dir: Path, inc_dir: Path) -> tuple[Path, Path, int]:
    """Emit LVGL >= 9.6.0 1-bpp .c/.h files for one CompiledStrike; return (c_path, h_path, rodata_bytes)."""
    src_dir.mkdir(parents=True, exist_ok=True)
    inc_dir.mkdir(parents=True, exist_ok=True)

    sym = strike.symbol_name
    guard = sym.upper()
    c_path = src_dir / f"{sym}.c"
    h_path = inc_dir / f"{sym}.h"

    glyphs = sorted(strike.glyphs, key=lambda g: g.codepoint)
    cp_to_gid = {g.codepoint: idx + 1 for idx, g in enumerate(glyphs)}

    bmp_offsets: list[int] = []
    bmp_lines: list[str] = []
    total_bmp = 0
    for idx, g in enumerate(glyphs):
        gid = idx + 1
        bmp_offsets.append(total_bmp)
        packed = pack_1bpp_msb(g.bitmap)
        bmp_lines.append(f"    /* GID {gid} U+{g.codepoint:04X} {g.name} ({g.box_w}x{g.box_h}) */")
        for off in range(0, len(packed), 12):
            bmp_lines.append(
                "    " + ", ".join(f"0x{b:02x}" for b in packed[off : off + 12]) + ","
            )
        total_bmp += len(packed)
    if total_bmp == 0:
        bmp_lines.append("    0x00")

    cmaps = build_lvgl_cmaps([(g.codepoint, cp_to_gid[g.codepoint]) for g in glyphs])
    cmap_arrays: list[str] = []
    cmap_bytes = len(cmaps) * 24
    for c_idx, cm in enumerate(cmaps):
        if cm["codes"]:
            offs = [f"0x{c - cm['range_start']:04x}" for c in cm["codes"]]
            cmap_arrays.append(f"static const uint16_t unicode_list_{c_idx}[] = {{")
            for k in range(0, len(offs), 10):
                cmap_arrays.append("    " + ", ".join(offs[k : k + 10]) + ",")
            cmap_arrays.append("};")
            cmap_bytes += len(offs) * 2

    # Build sorted LVGL kerning pair table
    valid_kerns: list[tuple[int, int, int]] = []
    for l_cp, r_cp, k_px in strike.kern_pairs:
        l_gid = cp_to_gid.get(l_cp)
        r_gid = cp_to_gid.get(r_cp)
        if l_gid is not None and r_gid is not None and k_px != 0:
            clamped = max(-128, min(127, int(k_px)))
            valid_kerns.append((l_gid, r_gid, clamped))
    valid_kerns.sort(key=lambda t: (t[0], t[1]))

    max_gid = len(glyphs)
    kern_id_type = "uint8_t" if max_gid <= 255 else "uint16_t"
    kern_id_flag = 0 if max_gid <= 255 else 1
    kern_bytes = 0
    kern_lines: list[str] = []
    if valid_kerns:
        id_elems = [f"{lg}, {rg}" for lg, rg, _ in valid_kerns]
        val_elems = [str(kv) for _, _, kv in valid_kerns]
        kern_lines.append(f"static const {kern_id_type} kern_pair_glyph_ids[] = {{")
        for k in range(0, len(id_elems), 8):
            kern_lines.append("    " + ", ".join(id_elems[k : k + 8]) + ",")
        kern_lines.extend(["};", "", "static const int8_t kern_pair_values[] = {"])
        for k in range(0, len(val_elems), 16):
            kern_lines.append("    " + ", ".join(val_elems[k : k + 16]) + ",")
        kern_lines.extend(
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
        kern_bytes = len(valid_kerns) * ((2 if max_gid <= 255 else 4) + 1) + 16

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
        "    {.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0},",
    ]
    for idx, g in enumerate(glyphs):
        comma = "," if idx + 1 < len(glyphs) else ""
        c_lines.append(
            f"    {{.bitmap_index = {bmp_offsets[idx]}, .adv_w = {g.advance_px * 16}, "
            f".box_w = {g.box_w}, .box_h = {g.box_h}, .ofs_x = {g.ofs_x}, .ofs_y = {g.ofs_y}}}{comma}"
        )
    c_lines.extend(["};", ""])

    if cmap_arrays:
        c_lines.extend(cmap_arrays)
        c_lines.append("")

    if cmaps:
        c_lines.append("static const lv_font_fmt_txt_cmap_t cmaps[] = {")
        for c_idx, cm in enumerate(cmaps):
            comma = "," if c_idx + 1 < len(cmaps) else ""
            u_list = f"unicode_list_{c_idx}" if cm["codes"] else "NULL"
            c_lines.extend(
                [
                    "    {",
                    f"        .range_start = {cm['range_start']}, .range_length = {cm['range_length']}, .glyph_id_start = {cm['glyph_id_start']},",
                    f"        .unicode_list = {u_list}, .glyph_id_ofs_list = NULL, .list_length = {len(cm['codes'])}, .type = {cm['type']}",
                    f"    }}{comma}",
                ]
            )
        c_lines.extend(["};", ""])

    if kern_lines:
        c_lines.extend(kern_lines)

    kern_dsc = "&kern_pairs" if valid_kerns else "NULL"
    kern_scale = 16 if valid_kerns else 0
    kern_classes = 0
    fb_decl = [f"LV_FONT_DECLARE({strike.fallback_symbol});", ""] if strike.fallback_symbol else []
    fb_expr = f"&{strike.fallback_symbol}" if strike.fallback_symbol else "NULL"

    c_lines.extend(
        [
            *fb_decl,
            "static const lv_font_fmt_txt_dsc_t font_dsc = {",
            "    .glyph_bitmap = glyph_bitmap,",
            "    .glyph_dsc = glyph_dsc,",
            f"    .cmaps = {'cmaps' if cmaps else 'NULL'},",
            f"    .kern_dsc = {kern_dsc},",
            f"    .kern_scale = {kern_scale},",
            f"    .cmap_num = {len(cmaps)},",
            "    .bpp = 1,",
            f"    .kern_classes = {kern_classes},",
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
    )
    c_path.write_text("\n".join(c_lines), encoding="utf-8")

    h_lines = [
        f"/* Auto-generated by epd-font v{EXPORT_VERSION} — {sym} */",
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


def _utf8_c_escape(cp: int) -> str:
    return "".join(f"\\x{b:02x}" for b in chr(cp).encode("utf-8"))


def emit_pack_headers_and_cmake(
    strikes: list[CompiledStrike],
    pack_cfg: dict[str, Any],
    icons_cfg: dict[str, Any],
    dist_dir: Path,
) -> tuple[Path, Path, Path]:
    """Emit umbrella h1os_fonts.h, humid1_fonts.h shim, and ESP-IDF CMakeLists.txt."""
    inc_dir = dist_dir / "include"
    inc_dir.mkdir(parents=True, exist_ok=True)

    primary_h = inc_dir / str(pack_cfg["output"]["primary_header"])
    compat_h = inc_dir / str(pack_cfg["output"]["compat_header"])
    cmake_path = dist_dir / "CMakeLists.txt"

    spdx = str(pack_cfg.get("spdx_license", "MIT AND OFL-1.1"))
    h_lines = [
        f"/* Auto-generated by epd-font v{EXPORT_VERSION} — H1OS v5.0.0 1-BPP EPD Font Pack */",
        f"/* SPDX-License-Identifier: {spdx} */",
        "/* Third-party license texts bundled in ./licenses/ and ./NOTICE.txt */",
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
        "/* ── Font Declarations ─────────────────────────────────────────────────── */",
    ]
    for st in strikes:
        h_lines.append(f"LV_FONT_DECLARE({st.symbol_name});")

    h_lines.extend(["", "/* ── Semantic H1OS UI Roles ────────────────────────────────────────────── */"])
    sym_set = {st.symbol_name for st in strikes}
    for role, target in pack_cfg.get("semantic_roles", {}).items():
        if target in sym_set:
            h_lines.append(f"#define {role} (&{target})")

    h_lines.extend(["", "/* ── Tier-1 UI Icon UTF-8 String Literals ──────────────────────────────── */"])
    for suite in icons_cfg.get("suites", []):
        prefix = str(suite["prefix"])
        for g in suite.get("glyphs", []):
            cp = int(g["cp"], 16)
            macro = f"{prefix}{g['name']}"
            h_lines.append(f'#define {macro} "{_utf8_c_escape(cp)}" /* U+{cp:04X} */')

    h_lines.extend(["", "#ifdef __cplusplus", "}", "#endif", ""])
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
