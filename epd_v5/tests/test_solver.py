"""Unit tests for Stage 2 Pixel-Direct CP-SAT solver, aperture protection, and TV smoothness."""

from __future__ import annotations

import numpy as np
from epd_v5.align import AlignedDonor
from epd_v5.config import StyleSpec
from epd_v5.solver import solve_glyph


def test_tv_smoothness_suppresses_jagged_side_nubs() -> None:
    w_obj = np.full((8, 6), -800, dtype=np.int32)
    w_obj[1:7, 2:4] = 500
    w_obj[2, 4] = 40
    w_obj[4, 4] = 40
    w_obj[6, 4] = 40
    cov = np.where(w_obj > 0, 0.8, 0.0).astype(np.float32)
    donor = AlignedDonor(
        ch="I",
        size_px=12,
        w_obj=w_obj,
        cov_lo=cov,
        aperture_mask=np.zeros((8, 6), dtype=bool),
        sdf_hash="tv_test",
        raw_bmp=(w_obj > 0).astype(np.uint8),
        ofs_y=0,
        donor_baseline_row=6,
        phase_sharpness=1.0,
        donor_fg=1,
        donor_bg=0,
        donor_hole_masks=(),
    )
    style = StyleSpec("Bold", "-Bold.ttf", w_stem_min=2, h_bar_min=1, tv_penalty=140)
    res = solve_glyph(donor, style)
    assert res.admitted
    assert int(np.sum(res.bitmap[:, 4])) == 0


def test_aperture_mask_prevents_v_bay_fill() -> None:
    # Two 2-px legs with a 1-px V-bay gap in column 3 marked as protected aperture
    w_obj = np.full((6, 7), -800, dtype=np.int32)
    w_obj[1:5, 1:3] = 500
    w_obj[1:5, 4:6] = 500
    w_obj[4, 3] = 500  # connected at bottom
    w_obj[1:4, 3] = -100  # shallow negative gap
    cov = np.where(w_obj > 0, 0.9, 0.05).astype(np.float32)
    ap = np.zeros((6, 7), dtype=bool)
    ap[1:4, 3] = True
    donor = AlignedDonor(
        ch="U",
        size_px=12,
        w_obj=w_obj,
        cov_lo=cov,
        aperture_mask=ap,
        sdf_hash="ap_test",
        raw_bmp=(w_obj > 0).astype(np.uint8),
        ofs_y=0,
        donor_baseline_row=5,
        phase_sharpness=1.0,
        donor_fg=1,
        donor_bg=0,
        donor_hole_masks=(),
    )
    style = StyleSpec("Bold", "-Bold.ttf", w_stem_min=3, h_bar_min=1, tv_penalty=140)
    res = solve_glyph(donor, style)
    assert res.admitted
    assert int(np.sum(res.bitmap[1:4, 3])) == 0
