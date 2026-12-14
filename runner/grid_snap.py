"""Pixel vertical metrics helper for EPD strike compilation."""

from __future__ import annotations

import math


def compute_pixel_vertical_metrics(ppem: int) -> tuple[int, int, int, int]:
    """
    Compute integer pixel (ascent_px, descent_px, cap_px, xh_px) for a given PPEM.
    Guarantees sufficient x-height at 12-16 px for >=1px interior counters and
    headroom for tall math/accented glyphs without clipping.
    """
    ascent_px = math.ceil(0.85 * ppem) + 2
    descent_px = math.ceil(0.25 * ppem) + 2
    cap_px = max(7, round(0.71 * ppem))
    if ppem <= 12:
        xh_px = 7
    elif ppem <= 14:
        xh_px = 8
    elif ppem <= 16:
        xh_px = 9
    else:
        xh_px = max(9, round(0.54 * ppem))
    return ascent_px, descent_px, cap_px, xh_px
