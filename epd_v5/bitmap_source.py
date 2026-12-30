"""Native BDF (Terminus 12b) and OTF/TTF (Tier-1 Icons) 1-bpp rasterizer (zero UFO/Skia deps)."""

from __future__ import annotations

__all__ = [
    "BitmapSourceError",
    "CompiledGlyph",
    "CompiledStrike",
    "IconRasterSpec",
    "rasterize_icon_ttf",
    "rasterize_terminus_bdf",
]

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from epd_v5.bitmap_ops import remove_isolated_pixels, trim_bitmap

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import NDArray

    from epd_v5.pack_config import IconGlyphSpec

SPACE_CODEPOINT = 32
GRAYSCALE_MIDPOINT = 128


class BitmapSourceError(ValueError):
    """Raised when a BDF or icon font source is malformed or missing required glyphs."""

    @classmethod
    def malformed_bdf_glyph(
        cls, codepoint: int, name: str, bdf_path: Path
    ) -> BitmapSourceError:
        """Build an error for a BDF glyph missing required DWIDTH or BBX fields."""
        return cls(f"Malformed BDF glyph U+{codepoint:04X} ({name}) in {bdf_path}")

    @classmethod
    def missing_bdf_metrics(cls, bdf_path: Path) -> BitmapSourceError:
        """Build an error for a BDF header lacking FONT_ASCENT or FONT_DESCENT."""
        return cls(f"Missing FONT_ASCENT or FONT_DESCENT in BDF header: {bdf_path}")

    @classmethod
    def missing_codepoints(
        cls, bdf_path: Path, missing: list[int]
    ) -> BitmapSourceError:
        """Build an error listing requested codepoints absent from a BDF strike."""
        preview = ", ".join(f"U+{cp:04X}" for cp in missing[:8])
        return cls(
            f"BDF {bdf_path} missing {len(missing)} requested codepoint(s): {preview}"
        )

    @classmethod
    def empty_icon(
        cls, entry: IconGlyphSpec, font_path: Path, size_px: int
    ) -> BitmapSourceError:
        """Build an error when an icon glyph renders with zero pixels before thresholding."""
        return cls(
            f"Icon {entry.name!r} (U+{entry.codepoint:04X}) rendered empty in {font_path} at {size_px}px"
        )

    @classmethod
    def collapsed_icon(
        cls, entry: IconGlyphSpec, font_path: Path, size_px: int
    ) -> BitmapSourceError:
        """Build an error when an icon glyph collapses to empty ink after thresholding."""
        return cls(
            f"Icon {entry.name!r} (U+{entry.codepoint:04X}) collapsed to 0 px after thresholding "
            f"in {font_path} at {size_px}px"
        )


@dataclass(frozen=True, slots=True)
class IconRasterSpec:
    """Target strike metadata and supersampling parameters for icon TTF rasterization."""

    symbol_name: str
    family: str
    style: str
    size_px: int
    ss: int = 8
    cov_cutoff: float = 0.42


@dataclass(frozen=True, slots=True)
class CompiledGlyph:
    """Single compiled 1-bpp glyph ready for LVGL v9.6+ C emission."""

    codepoint: int
    name: str
    advance_px: int
    box_w: int
    box_h: int
    ofs_x: int
    ofs_y: int
    bitmap: NDArray[np.uint8]  # (box_h, box_w) uint8 in {0, 1}


@dataclass(frozen=True, slots=True)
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


@dataclass(slots=True)
class _BDFParseState:
    ascent: int | None = None
    descent: int | None = None
    name: str = ""
    codepoint: int | None = None
    dwidth: int | None = None
    bbx: tuple[int, int, int, int] | None = None
    in_bitmap: bool = False
    hex_rows: list[str] | None = None


def _decode_bdf_glyph(
    codepoint: int,
    name: str,
    dwidth: int,
    *,
    bbx: tuple[int, int, int, int],
    hex_rows: list[str],
) -> CompiledGlyph:
    """Decode one parsed BDF glyph record into a tightly trimmed CompiledGlyph."""
    bw, bh, xoff, yoff = bbx
    if codepoint == SPACE_CODEPOINT or bw <= 0 or bh <= 0:
        return CompiledGlyph(
            codepoint=codepoint,
            name=name or "space",
            advance_px=dwidth,
            box_w=0,
            box_h=0,
            ofs_x=0,
            ofs_y=0,
            bitmap=np.zeros((0, 0), dtype=np.uint8),
        )

    bmp = np.zeros((bh, bw), dtype=np.uint8)
    for r_idx, hrow in enumerate(hex_rows[:bh]):
        val = int(hrow, 16)
        bit_width = len(hrow) * 4
        for c_idx in range(bw):
            if (val >> (bit_width - 1 - c_idx)) & 1:
                bmp[r_idx, c_idx] = 1

    trimmed, r0, c0 = trim_bitmap(bmp)
    th, tw = trimmed.shape
    if tw == 0 or th == 0:
        tx, ty = 0, 0
    else:
        tx = xoff + c0
        # BDF yoff is bottom of BBX relative to baseline; trimming bottom rows shifts up
        ty = yoff + (bh - (r0 + th))
    return CompiledGlyph(
        codepoint=codepoint,
        name=name,
        advance_px=dwidth,
        box_w=tw,
        box_h=th,
        ofs_x=tx,
        ofs_y=ty,
        bitmap=trimmed,
    )


def _process_bdf_bitmap_line(
    line: str,
    state: _BDFParseState,
    compiled_by_cp: dict[int, CompiledGlyph],
    *,
    want: set[int],
    bdf_path: Path,
) -> None:
    if line == "ENDCHAR":
        if state.codepoint is not None and state.codepoint in want:
            if state.dwidth is None or state.bbx is None:
                raise BitmapSourceError.malformed_bdf_glyph(
                    state.codepoint, state.name, bdf_path
                )
            compiled_by_cp[state.codepoint] = _decode_bdf_glyph(
                state.codepoint,
                state.name,
                state.dwidth,
                bbx=state.bbx,
                hex_rows=state.hex_rows or [],
            )
        state.in_bitmap = False
        state.codepoint = None
        return
    if line:
        if state.hex_rows is None:
            state.hex_rows = []
        state.hex_rows.append(line)


def _process_bdf_header_line(line: str, state: _BDFParseState) -> None:
    if line.startswith("FONT_ASCENT "):
        state.ascent = int(line.split()[1])
    elif line.startswith("FONT_DESCENT "):
        state.descent = int(line.split()[1])
    elif line.startswith("STARTCHAR "):
        state.name = line.split(maxsplit=1)[1]
        state.codepoint = None
        state.dwidth = None
        state.bbx = None
        state.hex_rows = []
    elif line.startswith("ENCODING "):
        state.codepoint = int(line.split()[1])
    elif line.startswith("DWIDTH "):
        state.dwidth = max(1, int(line.split()[1]))
    elif line.startswith("BBX "):
        parts = line.split()
        state.bbx = (int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]))
    elif line == "BITMAP":
        state.in_bitmap = True


def _process_bdf_line(
    line: str,
    state: _BDFParseState,
    compiled_by_cp: dict[int, CompiledGlyph],
    *,
    want: set[int],
    bdf_path: Path,
) -> None:
    if state.in_bitmap:
        _process_bdf_bitmap_line(
            line, state, compiled_by_cp, want=want, bdf_path=bdf_path
        )
        return
    _process_bdf_header_line(line, state)


def rasterize_terminus_bdf(
    bdf_path: Path,
    symbol_name: str,
    size_px: int,
    *,
    codepoints: list[int],
) -> CompiledStrike:
    """Parse native Terminus .bdf bit-for-bit into a 1-bpp CompiledStrike (zero resampling)."""
    want = set(codepoints)
    state = _BDFParseState()
    compiled_by_cp: dict[int, CompiledGlyph] = {}

    for raw_line in bdf_path.read_text(encoding="utf-8").splitlines():
        _process_bdf_line(
            raw_line.strip(), state, compiled_by_cp, want=want, bdf_path=bdf_path
        )

    if state.ascent is None or state.descent is None:
        raise BitmapSourceError.missing_bdf_metrics(bdf_path)
    missing_cps = sorted(want - set(compiled_by_cp))
    if missing_cps:
        raise BitmapSourceError.missing_codepoints(bdf_path, missing_cps)

    ordered = tuple(compiled_by_cp[cp] for cp in sorted(compiled_by_cp))
    return CompiledStrike(
        symbol_name=symbol_name,
        family="terminus",
        style="bold",
        size_px=size_px,
        line_height=state.ascent + state.descent,
        base_line=state.descent,
        cap_height=state.ascent,
        x_height=max(4, round(state.ascent * 0.65)),
        glyphs=ordered,
        is_icon=False,
    )


def _rasterize_single_icon(
    hi_font: ImageFont.FreeTypeFont,
    entry: IconGlyphSpec,
    spec: IconRasterSpec,
    *,
    font_path: Path,
) -> CompiledGlyph:
    """Rasterize and center one icon glyph at 8x supersampling into a 1-bpp CompiledGlyph."""
    hi_size = spec.size_px * spec.ss
    canvas_dim = hi_size * 2
    origin = hi_size // 2

    img = Image.new("L", (canvas_dim, canvas_dim), 255)
    ImageDraw.Draw(img).text(
        (origin, origin), chr(entry.codepoint), font=hi_font, fill=0
    )
    hi_arr = np.asarray(img, dtype=np.uint8) < GRAYSCALE_MIDPOINT
    ys, xs = np.where(hi_arr)
    if len(ys) == 0:
        raise BitmapSourceError.empty_icon(entry, font_path, spec.size_px)

    ink = hi_arr[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]
    ih, iw = ink.shape
    scale = float(hi_size) / float(max(ih, iw))
    dst_w = max(1, min(hi_size, round(iw * scale)))
    dst_h = max(1, min(hi_size, round(ih * scale)))

    pil_ink = Image.fromarray((ink.astype(np.uint8) * 255), mode="L")
    res_bool = (
        np.asarray(
            pil_ink.resize((dst_w, dst_h), resample=Image.Resampling.BICUBIC),
            dtype=np.uint8,
        )
        >= GRAYSCALE_MIDPOINT
    )

    box = np.zeros((hi_size, hi_size), dtype=bool)
    r_pad = (hi_size - dst_h) // 2
    c_pad = (hi_size - dst_w) // 2
    box[r_pad : r_pad + dst_h, c_pad : c_pad + dst_w] = res_bool

    cov = box.reshape(spec.size_px, spec.ss, spec.size_px, spec.ss).mean(axis=(1, 3))
    bmp = remove_isolated_pixels((cov >= spec.cov_cutoff).astype(np.uint8))
    trimmed, r0, c0 = trim_bitmap(bmp)
    box_h, box_w = trimmed.shape
    if box_w == 0 or box_h == 0:
        raise BitmapSourceError.collapsed_icon(entry, font_path, spec.size_px)

    return CompiledGlyph(
        codepoint=entry.codepoint,
        name=entry.name,
        advance_px=spec.size_px,
        box_w=box_w,
        box_h=box_h,
        ofs_x=c0,
        ofs_y=spec.size_px - (r0 + box_h),
        bitmap=trimmed,
    )


def rasterize_icon_ttf(
    font_path: Path,
    spec: IconRasterSpec,
    icon_glyphs: Sequence[IconGlyphSpec],
) -> CompiledStrike:
    """Rasterize Tier-1 UI icons directly from native .otf/.ttf via 8x Pillow/FreeType."""
    hi_size = spec.size_px * spec.ss
    font_cache: dict[Path, ImageFont.FreeTypeFont] = {
        font_path: ImageFont.truetype(str(font_path), size=hi_size)
    }

    def _font_for(entry: IconGlyphSpec) -> tuple[ImageFont.FreeTypeFont, Path]:
        if entry.font_path is None:
            return font_cache[font_path], font_path
        override = Path(entry.font_path)
        if not override.is_absolute():
            # Resolve relative to repo root inferred from default font_path if needed
            cand = font_path.parent / override.name
            override = override if override.is_file() else cand
        if override not in font_cache:
            font_cache[override] = ImageFont.truetype(str(override), size=hi_size)
        return font_cache[override], override

    compiled: list[CompiledGlyph] = []
    for entry in sorted(icon_glyphs, key=lambda e: e.codepoint):
        entry_font, entry_path = _font_for(entry)
        compiled.append(
            _rasterize_single_icon(entry_font, entry, spec, font_path=entry_path)
        )
    return CompiledStrike(
        symbol_name=spec.symbol_name,
        family=spec.family,
        style=spec.style,
        size_px=spec.size_px,
        line_height=spec.size_px,
        base_line=0,
        cap_height=spec.size_px,
        x_height=spec.size_px,
        glyphs=tuple(compiled),
        is_icon=True,
    )
