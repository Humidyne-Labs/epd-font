"""Native BDF (Terminus 12b) and OTF/TTF (Tier-1 Icons) 1-bpp rasterizer (zero UFO/Skia deps)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from epd_v5.sdf_direct import _remove_isolated_pixels


@dataclass(frozen=True)
class CompiledGlyph:
    """Single compiled 1-bpp glyph ready for LVGL v9.6+ C emission."""

    codepoint: int
    name: str
    advance_px: int
    box_w: int
    box_h: int
    ofs_x: int
    ofs_y: int
    bitmap: np.ndarray  # (box_h, box_w) uint8 in {0, 1}


@dataclass(frozen=True)
class CompiledStrike:
    """Complete compiled 1-bpp font strike ready for LVGL v9.6+ export."""

    symbol_name: str
    family: str
    style: str
    size_px: int
    line_height: int
    base_line: int
    cap_height: int
    x_height: int
    glyphs: tuple[CompiledGlyph, ...]
    kern_pairs: tuple[tuple[int, int, int], ...] = ()  # (left_cp, right_cp, kern_px)
    is_icon: bool = False
    fallback_symbol: str | None = None


def _trim_bitmap(bmp: np.ndarray) -> tuple[np.ndarray, int, int]:
    """Trim empty borders and return (trimmed, r_min, c_min)."""
    rows = np.where(bmp.any(axis=1))[0]
    cols = np.where(bmp.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0
    r0, r1 = int(rows.min()), int(rows.max()) + 1
    c0, c1 = int(cols.min()), int(cols.max()) + 1
    return bmp[r0:r1, c0:c1], r0, c0


def rasterize_terminus_bdf(
    bdf_path: Path,
    symbol_name: str,
    size_px: int,
    codepoints: list[int],
) -> CompiledStrike:
    """Parse native Terminus .bdf bit-for-bit into a 1-bpp CompiledStrike (zero resampling)."""
    want = set(codepoints)
    ascent = size_px - 2
    descent = 2
    compiled_by_cp: dict[int, CompiledGlyph] = {}

    cur_name = ""
    cur_cp: int | None = None
    cur_dwidth = 6
    cur_bbx = (0, 0, 0, 0)
    in_bitmap = False
    hex_rows: list[str] = []

    for raw_line in bdf_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if line.startswith("FONT_ASCENT "):
            ascent = int(line.split()[1])
        elif line.startswith("FONT_DESCENT "):
            descent = int(line.split()[1])
        elif line.startswith("STARTCHAR "):
            cur_name = line.split(maxsplit=1)[1]
            cur_cp = None
            cur_dwidth = 6
            cur_bbx = (0, 0, 0, 0)
            in_bitmap = False
            hex_rows = []
        elif line.startswith("ENCODING "):
            cur_cp = int(line.split()[1])
        elif line.startswith("DWIDTH "):
            cur_dwidth = max(1, int(line.split()[1]))
        elif line.startswith("BBX "):
            parts = line.split()
            cur_bbx = (int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]))
        elif line == "BITMAP":
            in_bitmap = True
        elif line == "ENDCHAR":
            if cur_cp is not None and cur_cp in want:
                bw, bh, xoff, yoff = cur_bbx
                if cur_cp == 32 or bw <= 0 or bh <= 0:
                    compiled_by_cp[cur_cp] = CompiledGlyph(
                        codepoint=cur_cp,
                        name=cur_name or "space",
                        advance_px=cur_dwidth,
                        box_w=0,
                        box_h=0,
                        ofs_x=0,
                        ofs_y=0,
                        bitmap=np.zeros((0, 0), dtype=np.uint8),
                    )
                else:
                    bmp = np.zeros((bh, bw), dtype=np.uint8)
                    for r_idx, hrow in enumerate(hex_rows[:bh]):
                        val = int(hrow, 16)
                        bit_width = len(hrow) * 4
                        for c_idx in range(bw):
                            if (val >> (bit_width - 1 - c_idx)) & 1:
                                bmp[r_idx, c_idx] = 1
                    trimmed, r0, c0 = _trim_bitmap(bmp)
                    th, tw = trimmed.shape
                    if tw == 0 or th == 0:
                        tx, ty = 0, 0
                    else:
                        tx = xoff + c0
                        # BDF yoff is bottom of BBX relative to baseline; trimming bottom rows shifts up
                        trimmed_bot = bh - (r0 + th)
                        ty = yoff + trimmed_bot
                    compiled_by_cp[cur_cp] = CompiledGlyph(
                        codepoint=cur_cp,
                        name=cur_name,
                        advance_px=cur_dwidth,
                        box_w=tw,
                        box_h=th,
                        ofs_x=tx,
                        ofs_y=ty,
                        bitmap=trimmed,
                    )
            in_bitmap = False
            cur_cp = None
        elif in_bitmap and line:
            hex_rows.append(line)

    ordered = tuple(compiled_by_cp[cp] for cp in sorted(compiled_by_cp))
    return CompiledStrike(
        symbol_name=symbol_name,
        family="terminus",
        style="bold",
        size_px=size_px,
        line_height=ascent + descent,
        base_line=descent,
        cap_height=ascent,
        x_height=max(4, round(ascent * 0.65)),
        glyphs=ordered,
        is_icon=False,
    )


def rasterize_icon_ttf(
    font_path: Path,
    symbol_name: str,
    family: str,
    style: str,
    size_px: int,
    icon_glyphs: list[dict[str, str]],
    *,
    ss: int = 8,
    cov_cutoff: float = 0.42,
) -> CompiledStrike:
    """Rasterize Tier-1 UI icons directly from native .otf/.ttf via 8x Pillow/FreeType."""
    hi_size = size_px * ss
    hi_font = ImageFont.truetype(str(font_path), size=hi_size)
    canvas_dim = hi_size * 2
    origin = hi_size // 2

    compiled: list[CompiledGlyph] = []
    for entry in sorted(icon_glyphs, key=lambda e: int(e["cp"], 16)):
        cp = int(entry["cp"], 16)
        name = str(entry["name"])
        ch = chr(cp)

        img = Image.new("L", (canvas_dim, canvas_dim), 255)
        ImageDraw.Draw(img).text((origin, origin), ch, font=hi_font, fill=0)
        hi_arr = np.asarray(img, dtype=np.uint8) < 128
        ys, xs = np.where(hi_arr)
        if len(ys) == 0:
            continue

        # Scale tight icon ink cleanly into (size_px * ss) preserving aspect ratio
        ink = hi_arr[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]
        ih, iw = ink.shape
        scale = float(size_px * ss) / float(max(ih, iw))
        dst_w = max(1, min(size_px * ss, round(iw * scale)))
        dst_h = max(1, min(size_px * ss, round(ih * scale)))

        pil_ink = Image.fromarray((ink.astype(np.uint8) * 255), mode="L")
        resized = pil_ink.resize((dst_w, dst_h), resample=Image.Resampling.BICUBIC)
        res_bool = np.asarray(resized, dtype=np.uint8) >= 128

        box = np.zeros((size_px * ss, size_px * ss), dtype=bool)
        r_pad = (size_px * ss - dst_h) // 2
        c_pad = (size_px * ss - dst_w) // 2
        box[r_pad : r_pad + dst_h, c_pad : c_pad + dst_w] = res_bool

        cov = box.reshape(size_px, ss, size_px, ss).mean(axis=(1, 3))
        bmp = (cov >= cov_cutoff).astype(np.uint8)
        bmp = _remove_isolated_pixels(bmp)
        trimmed, r0, c0 = _trim_bitmap(bmp)
        box_h, box_w = trimmed.shape
        if box_w == 0 or box_h == 0:
            continue

        ofs_x = c0
        ofs_y = size_px - (r0 + box_h)
        compiled.append(
            CompiledGlyph(
                codepoint=cp,
                name=name,
                advance_px=size_px,
                box_w=box_w,
                box_h=box_h,
                ofs_x=ofs_x,
                ofs_y=ofs_y,
                bitmap=trimmed,
            )
        )

    return CompiledStrike(
        symbol_name=symbol_name,
        family=family,
        style=style,
        size_px=size_px,
        line_height=size_px,
        base_line=0,
        cap_height=size_px,
        x_height=size_px,
        glyphs=tuple(compiled),
        is_icon=True,
    )
