"""Unit tests for Stage 3 post-solve baseline registration and 1-bpp silhouette kerning."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from epd_v5.config import DEFAULT_STYLES
from epd_v5.register import (
    MetricLines,
    RegisteredGlyph,
    compute_silhouette_kern,
    register_glyph,
)
from epd_v5.solver import SolveResult

if TYPE_CHECKING:
    from numpy.typing import NDArray


def _make_solve(ch: str, bmp: NDArray[np.uint8]) -> SolveResult:
    return SolveResult(
        ch=ch,
        style_name="Regular",
        admitted=True,
        status="OK",
        bitmap=bmp,
        raw_bmp=bmp,
        sdf_hash="test",
        ofs_y=0,
        donor_baseline_row=10,
        phase_sharpness=1.0,
        min_counter_area_px=None,
        cuts_used=0,
        solve_ms=1.0,
        c_fg=1,
        c_bg=0,
    )


def test_baseline_registration_locks_zero_jitter() -> None:
    metrics = MetricLines(y_cap_top=0, y_x_top=3, y_baseline=9, y_desc_bot=12)
    reg_style = DEFAULT_STYLES[0]

    # Baseline-sitting glyphs of different heights must all end at y_baseline == 9
    for ch, h in (("H", 10), ("e", 7), ("8", 10), ("R", 10)):
        bmp = np.ones((h, 6), dtype=np.uint8)
        rg = register_glyph(_make_solve(ch, bmp), metrics, reg_style)
        assert rg.y_top + rg.box_h - 1 == metrics.y_baseline

    # Bowl descender 'g' starts at y_x_top == 3 and hangs cleanly below baseline
    g_bmp = np.ones((10, 6), dtype=np.uint8)
    rg_g = register_glyph(_make_solve("g", g_bmp), metrics, reg_style)
    assert rg_g.y_top == metrics.y_x_top
    assert rg_g.y_top + rg_g.box_h - 1 == 12


def test_silhouette_kerning_tightens_to_and_avoids_diagonal_chk() -> None:
    # T (wide top bar on row 0, centered stem on rows 1..5) + o (rows 3..5)
    t_bmp = np.array(
        [
            [1, 1, 1, 1, 1, 1],
            [0, 0, 1, 1, 0, 0],
            [0, 0, 1, 1, 0, 0],
            [0, 0, 1, 1, 0, 0],
            [0, 0, 1, 1, 0, 0],
            [0, 0, 1, 1, 0, 0],
        ],
        dtype=np.uint8,
    )
    o_bmp = np.array(
        [
            [1, 1, 1, 1],
            [1, 0, 0, 1],
            [1, 1, 1, 1],
        ],
        dtype=np.uint8,
    )
    g_t = RegisteredGlyph(
        "T", t_bmp, y_top=0, box_w=6, box_h=6, advance_px=7, admitted=True
    )
    g_o = RegisteredGlyph(
        "o", o_bmp, y_top=3, box_w=4, box_h=3, advance_px=5, admitted=True
    )

    # Stem ends at col 3 (2 px right overhang under T's top bar) -> tightens by -2 px
    assert compute_silhouette_kern(g_t, g_o, target_gap_px=1) == -2

    # Tight diagonal wedges where row 2 (col 5) is 1 row below V row 1 (col 0) must NOT touch
    a_bmp = np.array(
        [
            [0, 0, 1, 1, 0, 0],
            [0, 1, 1, 1, 1, 0],
            [1, 1, 0, 0, 1, 1],
            [1, 1, 0, 0, 1, 1],
        ],
        dtype=np.uint8,
    )
    v_bmp = np.array(
        [
            [1, 1, 0, 0, 1, 1],
            [1, 1, 0, 0, 1, 1],
            [0, 1, 1, 1, 1, 0],
            [0, 0, 1, 1, 0, 0],
        ],
        dtype=np.uint8,
    )
    g_a = RegisteredGlyph(
        "A", a_bmp, y_top=0, box_w=6, box_h=4, advance_px=7, admitted=True
    )
    g_v = RegisteredGlyph(
        "V", v_bmp, y_top=0, box_w=6, box_h=4, advance_px=7, admitted=True
    )
    assert compute_silhouette_kern(g_a, g_v, target_gap_px=1) == 0
