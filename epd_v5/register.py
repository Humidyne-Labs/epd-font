"""Stage 3: Post-solve integer baseline registration and 1-bpp silhouette kerning."""

from __future__ import annotations

__all__ = [
    "BOWL_DESCENDERS",
    "TALL_DESCENDERS",
    "MetricLines",
    "RegisteredGlyph",
    "calibrate_metric_lines",
    "compute_silhouette_kern",
    "layout_line_positions",
    "register_glyph",
]

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from epd_v5.bitmap_ops import trim_bitmap
from epd_v5.config import (
    DESCENDER_GLYPHS,
    FLOATING_CENTER_GLYPHS,
    TOP_ALIGNED_GLYPHS,
    StyleSpec,
)

if TYPE_CHECKING:
    from numpy.typing import NDArray

    from epd_v5.solver import SolveResult

BOWL_DESCENDERS: frozenset[str] = frozenset("gpqyµ")
TALL_DESCENDERS: frozenset[str] = frozenset("Qj()[]{}|")


@dataclass(frozen=True, slots=True)
class MetricLines:
    """Locked integer vertical metric lines for one (size_px, style)."""

    y_cap_top: int
    y_x_top: int
    y_baseline: int
    y_desc_bot: int

    @property
    def y_mid(self) -> int:
        """Return the integer vertical midpoint between x-height and baseline."""
        return (self.y_x_top + self.y_baseline) // 2

    @property
    def line_height(self) -> int:
        """Return the total vertical span from cap-top to descender-bottom inclusive."""
        return self.y_desc_bot - self.y_cap_top + 1


@dataclass(frozen=True, slots=True)
class RegisteredGlyph:
    """Trimmed solved bitmap registered on locked integer MetricLines."""

    ch: str
    bitmap: NDArray[np.uint8]  # trimmed (box_h, box_w) uint8
    y_top: int  # top row relative to y_cap_top = 0
    box_w: int
    box_h: int
    advance_px: int
    admitted: bool


def _trim_ink(bmp: NDArray[np.uint8]) -> NDArray[np.uint8]:
    trimmed, _, _ = trim_bitmap(bmp)
    if trimmed.size == 0:
        return np.zeros((1, 1), dtype=np.uint8)
    return trimmed


def calibrate_metric_lines(
    solved_h: SolveResult, solved_x: SolveResult, solved_p: SolveResult
) -> MetricLines:
    """Derive locked integer cap, x-height, baseline, and descender lines from solved H, x, p."""
    h_bmp = _trim_ink(solved_h.bitmap)
    x_bmp = _trim_ink(solved_x.bitmap)
    p_bmp = _trim_ink(solved_p.bitmap)

    cap_h = max(4, int(h_bmp.shape[0]))
    x_h = max(3, int(x_bmp.shape[0]))
    desc_h = max(2, int(p_bmp.shape[0]) - x_h)

    y_cap_top = 0
    y_baseline = cap_h - 1
    y_x_top = max(0, y_baseline - x_h + 1)
    y_desc_bot = y_baseline + desc_h
    return MetricLines(
        y_cap_top=y_cap_top,
        y_x_top=y_x_top,
        y_baseline=y_baseline,
        y_desc_bot=y_desc_bot,
    )


def register_glyph(
    result: SolveResult, metrics: MetricLines, style: StyleSpec
) -> RegisteredGlyph:
    """Register a solved glyph bitmap onto locked integer vertical MetricLines."""
    trimmed = _trim_ink(result.bitmap)
    box_h, box_w = int(trimmed.shape[0]), int(trimmed.shape[1])
    ch = result.ch

    if ch in TOP_ALIGNED_GLYPHS:
        y_top = metrics.y_cap_top
    elif ch in FLOATING_CENTER_GLYPHS:
        y_top = metrics.y_mid - (box_h // 2)
    elif ch in BOWL_DESCENDERS:
        # Top of bowl aligns directly with x-height; descender hangs cleanly below baseline
        y_top = metrics.y_x_top
    elif ch in TALL_DESCENDERS:
        y_top = metrics.y_cap_top
    elif ch == ",":
        y_top = metrics.y_baseline - box_h + 2
    elif ch == ";":
        y_top = metrics.y_x_top + 1
    elif ch in DESCENDER_GLYPHS:
        y_top = metrics.y_x_top
    else:
        # Baseline-sitting glyphs (A-Z, 0-9, non-descender a-z, ., _, !, ?, %, etc.)
        y_top = metrics.y_baseline - box_h + 1

    advance_px = box_w + style.target_gap_px
    return RegisteredGlyph(
        ch=ch,
        bitmap=trimmed,
        y_top=y_top,
        box_w=box_w,
        box_h=box_h,
        advance_px=advance_px,
        admitted=result.admitted,
    )


def _row_extrema(glyph: RegisteredGlyph, *, rightmost: bool) -> dict[int, int]:
    extrema: dict[int, int] = {}
    for r in range(glyph.box_h):
        cols = np.where(glyph.bitmap[r] > 0)[0]
        if len(cols) > 0:
            extrema[glyph.y_top + r] = int(cols.max() if rightmost else cols.min())
    return extrema


def compute_silhouette_kern(
    left: RegisteredGlyph,
    right: RegisteredGlyph,
    target_gap_px: int,
    *,
    max_tighten_px: int = 2,
) -> int:
    """Compute anti-CHK-safe 1-bpp optical kerning offset in [-max_tighten_px, 0].

    Checks row y of left against rows {y-1, y, y+1} of right so diagonal corners
    never touch or form 2x2 checkerboards across glyph boundaries.
    """
    if left.box_w == 0 or right.box_w == 0:
        return 0

    left_rightmost = _row_extrema(left, rightmost=True)
    right_leftmost = _row_extrema(right, rightmost=False)
    if not left_rightmost or not right_leftmost:
        return 0

    min_gap: int | None = None
    for y_l, x_l_max in left_rightmost.items():
        for dy in (-1, 0, 1):
            y_r = y_l + dy
            if y_r not in right_leftmost:
                continue
            gap = (left.advance_px + right_leftmost[y_r]) - x_l_max - 1
            if min_gap is None or gap < min_gap:
                min_gap = gap

    if min_gap is None or min_gap <= target_gap_px:
        return 0

    shift = -(min_gap - target_gap_px)
    return max(-max_tighten_px, min(0, shift))


def layout_line_positions(
    text: str,
    glyphs: dict[str, RegisteredGlyph],
    style: StyleSpec,
    *,
    space_adv: int,
) -> tuple[list[tuple[RegisteredGlyph, int]], int]:
    """Lay out a text string with post-solve registration and 1-bpp silhouette kerning."""
    placements: list[tuple[RegisteredGlyph, int]] = []
    x_cursor = 0
    prev: RegisteredGlyph | None = None

    for ch in text:
        if ch == " ":
            x_cursor += space_adv
            prev = None
            continue
        g = glyphs[ch]
        if prev is not None:
            x_cursor += compute_silhouette_kern(prev, g, style.target_gap_px)
        placements.append((g, x_cursor))
        x_cursor += g.advance_px
        prev = g

    return placements, x_cursor
