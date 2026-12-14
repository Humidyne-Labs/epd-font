"""Core compiled strike and rasterized glyph data structures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class RasterizedGlyph:
    codepoint: int
    glyph_id: int
    name: str
    adv_w_fp4: int
    advance_px: int
    box_w: int
    box_h: int
    ofs_x: int
    ofs_y: int
    bitmap: np.ndarray  # uint8 (box_h, box_w) values 0/1

    @property
    def rows(self) -> list[str]:
        if self.box_w <= 0 or self.box_h <= 0:
            return []
        return ["".join("#" if px else "." for px in row) for row in self.bitmap]

    def pack_1bpp_bytes(self) -> bytes:
        if self.box_w <= 0 or self.box_h <= 0:
            return b""
        flat = self.bitmap.reshape(-1)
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


@dataclass
class CompiledStrike:
    ppem: int
    modifier: str
    style: str
    symbol_name: str
    ttf_path: Path
    font_ascent: int
    font_descent: int
    line_height: int
    base_line: int
    glyphs: list[RasterizedGlyph]
    kern_pairs: list[tuple[int, int, int, int, int]]  # (l_gid, r_gid, l_cp, r_cp, kern_px)
    fallback_symbol: str | None = None
    expected_holes: dict[int, int] | None = None
