"""Tests for Sigma-14 Tile-Grammar, seam validation, and 1x/1.5x/2x expansion."""

from __future__ import annotations

import numpy as np
from tools.tile_compiler import (
    TILE_DEFS,
    TILE_LUT_3X3,
    TILE_MATRICES,
    _has_checkerboard,
    expand_tiles,
    grid_to_symbols,
    is_valid_pair_h,
    is_valid_pair_v,
    symbols_to_grid,
)


def test_sigma_14_excludes_checkerboards_and_roundtrips() -> None:
    assert len(TILE_DEFS) == 14
    assert TILE_MATRICES.shape == (14, 2, 2)
    for idx in range(14):
        assert not _has_checkerboard(TILE_MATRICES[idx])

    grid = np.array([[6, 2, 7], [4, 0, 5], [8, 3, 9]], dtype=np.int32)
    syms = grid_to_symbols(grid)
    assert syms == ["▛▀▜", "▌ ▐", "▙▄▟"]
    assert np.array_equal(symbols_to_grid(syms), grid)


def test_seam_validation_blocks_checkerboards_and_1px_hairlines() -> None:
    # Horizontal: #5 (right half) next to #0 (empty) emits interior 1px hairline under strict_2px
    assert not is_valid_pair_h(5, 0, strict_2px=True)
    assert not is_valid_pair_h(0, 4, strict_2px=True)
    assert is_valid_pair_h(5, 0, strict_2px=False)

    # Horizontal: #4 next to #10 (TL quadrant) leaves isolated 1px pixel at row 1 col 0
    assert not is_valid_pair_h(4, 10, strict_2px=True)

    # Horizontal: #10 (TL quadrant) next to #11 (TR quadrant) creates a cross-seam 1px gap/checkerboard
    assert is_valid_pair_h(1, 1, strict_2px=True)
    # Cross-seam checkerboard: #10 ([[1,0],[0,0]]) next to #13 ([[0,0],[0,1]])? col1=[0,0], col2=[0,0] -> ok;
    # #11 ([[0,1],[0,0]]) next to #12 ([[0,0],[1,0]]) -> [[1,0],[0,1]] checkerboard across seam!
    assert not is_valid_pair_h(11, 12, strict_2px=False)

    # Valid 3px overhang: #6 (▛) + #10 (▘) horizontally, and #1 (█) + #6 (▛) vertically
    assert is_valid_pair_h(6, 10, strict_2px=True)
    assert is_valid_pair_v(1, 6, strict_2px=True)


def test_lut_3x3_and_expansion_modes() -> None:
    assert TILE_LUT_3X3.shape == (14, 3, 3)
    # Half-blocks in 1.5x (3x3) must be >= 2px thick (row/col sum == 6)
    for half_id in (2, 3, 4, 5):
        assert int(np.sum(TILE_LUT_3X3[half_id])) == 6

    # Quadrant terminals in 1.5x map to 2x2 corner blocks (sum == 4)
    for quad_id in (10, 11, 12, 13):
        assert int(np.sum(TILE_LUT_3X3[quad_id])) == 4

    grid = np.array([[6, 7], [8, 9]], dtype=np.int32)
    b1 = expand_tiles(grid, mode="1x")
    b15 = expand_tiles(grid, mode="1.5x")
    b2 = expand_tiles(grid, mode="2x")
    assert b1.shape == (4, 4)
    assert b15.shape == (6, 6)
    assert b2.shape == (8, 8)
    assert not _has_checkerboard(b1.astype(np.int32))
    assert not _has_checkerboard(b15.astype(np.int32))
    assert not _has_checkerboard(b2.astype(np.int32))
