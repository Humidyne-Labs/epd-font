"""Unit tests for Stage 1 subpixel phase alignment and concave aperture masks."""

from __future__ import annotations

import numpy as np
from epd_v5.align import (
    affine_grid_fit_8x,
    compute_aperture_mask,
    required_min_ink_width,
)
from epd_v5.config import StyleSpec


def test_affine_grid_fit_8x_snaps_bounds_to_integer_pixels() -> None:
    # A 16x16 square (2x2 px) with fractional subpixel size (15x17) snaps cleanly to 2x2 px
    ink = np.ones((15, 17), dtype=bool)
    fitted = affine_grid_fit_8x(ink, ss=8, pad_px=1)
    assert fitted.shape == (4 * 8, 4 * 8)
    cov = fitted.reshape(4, 8, 4, 8).mean(axis=(1, 3))
    # Interior 2x2 pixels are 1.0, 1-px border is 0.0 -> zero edge blur!
    assert float(np.sum(cov * (1.0 - cov))) == 0.0
    assert np.all(cov[1:3, 1:3] == 1.0)


def test_aperture_mask_protects_open_bay_not_enclosed_hole() -> None:
    # U-shape at 8x: open concave bay at top center, zero enclosed holes
    ss = 8
    hi = np.zeros((6 * ss, 6 * ss), dtype=bool)
    hi[1 * ss : 5 * ss, 1 * ss : 2 * ss] = True  # left stem
    hi[1 * ss : 5 * ss, 4 * ss : 5 * ss] = True  # right stem
    hi[4 * ss : 5 * ss, 1 * ss : 5 * ss] = True  # bottom bar
    cov_lo = hi.reshape(6, ss, 6, ss).mean(axis=(1, 3)).astype(np.float32)
    no_holes = np.zeros_like(hi, dtype=np.int32)

    ap = compute_aperture_mask(hi, no_holes, cov_lo, ss=ss)
    # Interior of the U bay (rows 2..3, cols 2..3) must be protected
    assert bool(ap[2, 2])
    assert bool(ap[2, 3])
    # Ink pixels must never be marked as apertures
    assert not bool(ap[4, 2])


def test_three_stem_required_min_ink_width() -> None:
    bold = StyleSpec("Bold", "-Bold.ttf", w_stem_min=3, h_bar_min=2, tv_penalty=140)
    reg = StyleSpec("Regular", "-Regular.ttf", w_stem_min=2, h_bar_min=1, tv_penalty=20)
    assert required_min_ink_width("W", bold) == 11
    assert required_min_ink_width("w", bold) == 11
    assert required_min_ink_width("m", reg) == 8
    assert required_min_ink_width("e", bold) is None
