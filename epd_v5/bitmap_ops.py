"""Shared 1-bpp bitmap utilities used across rasterization, registration, and sheet rendering."""

from __future__ import annotations

__all__ = [
    "blit_bitmap_rgb",
    "remove_isolated_pixels",
    "trim_bitmap",
]

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from numpy.typing import NDArray
    from PIL import Image


def remove_isolated_pixels(bmp: NDArray[np.uint8]) -> NDArray[np.uint8]:
    """Drop stray single 0-neighbor pixels (8-connected) without breaking diagonals."""
    out = bmp.copy()
    h, w = out.shape
    for r in range(h):
        for c in range(w):
            if not out[r, c]:
                continue
            has_nbr = False
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w and out[nr, nc]:
                        has_nbr = True
                        break
                if has_nbr:
                    break
            if not has_nbr:
                out[r, c] = 0
    return out


def trim_bitmap(bmp: NDArray[np.uint8]) -> tuple[NDArray[np.uint8], int, int]:
    """Trim empty borders and return (trimmed, r_min, c_min)."""
    rows = np.where(bmp.any(axis=1))[0]
    cols = np.where(bmp.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0
    r0, r1 = int(rows.min()), int(rows.max()) + 1
    c0, c1 = int(cols.min()), int(cols.max()) + 1
    return bmp[r0:r1, c0:c1], r0, c0


def blit_bitmap_rgb(
    canvas: Image.Image,
    bmp: NDArray[np.uint8],
    *,
    x0: int,
    y0: int,
    ink: tuple[int, int, int],
) -> None:
    """Blit a 1-bpp numpy bitmap onto an RGB Pillow canvas at (x0, y0) with clipping."""
    h, w = bmp.shape
    px = canvas.load()
    if px is None:
        msg = "Failed to load pixel access for RGB canvas"
        raise RuntimeError(msg)
    for r in range(h):
        for c in range(w):
            if bmp[r, c] and 0 <= x0 + c < canvas.width and 0 <= y0 + r < canvas.height:
                px[x0 + c, y0 + r] = ink
