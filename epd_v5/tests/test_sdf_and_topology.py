"""Unit tests for SDF hybrid repair, skin-tag polishing, and Stage C topology cuts."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from epd_v5.align import AlignedDonor
from epd_v5.config import DEFAULT_STYLES
from epd_v5.sdf_direct import (
    _polish_skin_tags,
    rasterize_hybrid_sdf_cpsat,
    rasterize_sdf_direct,
)
from epd_v5.topology import CutType, GateStatus, TopologyTarget, evaluate_topology

if TYPE_CHECKING:
    from numpy.typing import NDArray


def _make_donor(
    ch: str,
    cov_lo: NDArray[np.float32],
    *,
    donor_fg: int = 1,
    donor_bg: int = 0,
    hole_masks: tuple[NDArray[np.float32], ...] = (),
) -> AlignedDonor:
    w_obj = np.rint((cov_lo - 0.44) * 1000.0).astype(np.int32)
    return AlignedDonor(
        ch=ch,
        size_px=14,
        w_obj=w_obj,
        cov_lo=cov_lo.astype(np.float32),
        aperture_mask=np.zeros(cov_lo.shape, dtype=bool),
        sdf_hash="test_sdf",
        raw_bmp=(cov_lo >= 0.44).astype(np.uint8),
        ofs_y=0,
        donor_baseline_row=cov_lo.shape[0] - 2,
        phase_sharpness=1.0,
        donor_fg=donor_fg,
        donor_bg=donor_bg,
        donor_hole_masks=hole_masks,
    )


def test_polish_skin_tags_removes_low_cov_pimple_on_flat_bar() -> None:
    # 3-px horizontal bar on row 2 (cols 1..3), with a lone 1-px pimple at (1, 2)
    bmp = np.zeros((5, 5), dtype=np.uint8)
    bmp[2, 1:4] = 1
    bmp[1, 2] = 1

    cov = np.zeros((5, 5), dtype=np.float32)
    cov[2, 1:4] = 0.90
    cov[1, 2] = 0.50  # below 0.62 -> should be polished off

    donor = _make_donor("5", cov)
    polished = _polish_skin_tags(bmp, donor)
    assert polished[1, 2] == 0
    assert np.all(polished[2, 1:4] == 1)

    # High-confidence protrusion (>= 0.62) must be preserved
    cov_strong = cov.copy()
    cov_strong[1, 2] = 0.75
    polished_strong = _polish_skin_tags(bmp, _make_donor("5", cov_strong))
    assert polished_strong[1, 2] == 1


def test_hybrid_sdf_cpsat_repairs_filled_counter() -> None:
    # 5x5 "O" ring on rows/cols 1..3 with center (2, 2) marginally above 0.44 cutoff
    cov = np.zeros((5, 5), dtype=np.float32)
    cov[1:4, 1:4] = 0.90
    cov[2, 2] = 0.46  # filled by raw threshold -> triggers counter repair

    hole = np.zeros((5, 5), dtype=np.float32)
    hole[2, 2] = 0.80
    donor = _make_donor("o", cov, donor_fg=1, donor_bg=1, hole_masks=(hole,))
    style = DEFAULT_STYLES[0]

    direct = rasterize_sdf_direct(donor, style)
    assert not direct.admitted
    assert direct.status == "SDF:REJECTED_COUNTER"

    hybrid = rasterize_hybrid_sdf_cpsat(donor, style)
    assert hybrid.admitted
    assert hybrid.status.startswith("HYBRID:REPAIRED(")
    assert hybrid.c_fg == 1
    assert hybrid.c_bg == 1
    assert hybrid.bitmap[2, 2] == 0


def test_evaluate_topology_spurious_hole_and_island_cuts() -> None:
    # 1. Spurious hole: ring with weak bridge at (2, 3) when max_bg_holes=0
    ring = np.zeros((5, 5), dtype=np.uint8)
    ring[1:4, 1:4] = 1
    ring[2, 2] = 0
    w_obj = np.full((5, 5), 500, dtype=np.int32)
    w_obj[2, 3] = 10  # weakest bridge pixel

    gate = evaluate_topology(
        ring,
        w_obj,
        TopologyTarget(
            expected_fg=1, min_bg_holes=0, donor_hole_masks=(), max_bg_holes=0
        ),
    )
    assert gate.status is GateStatus.REJECTED_COUNTER
    assert gate.lazy_cut is not None
    assert gate.lazy_cut.cut_type is CutType.EXCLUSION
    assert gate.lazy_cut.pixels == frozenset({(2, 3)})

    # 2. Disconnected islands: two vertical bars separated by empty col 2
    islands = np.zeros((5, 5), dtype=np.uint8)
    islands[1:4, 1] = 1
    islands[1:4, 3] = 1
    gate_isl = evaluate_topology(
        islands,
        w_obj,
        TopologyTarget(expected_fg=1, min_bg_holes=0, donor_hole_masks=()),
    )
    assert gate_isl.status is GateStatus.REJECTED_ISLAND
    assert gate_isl.lazy_cut is not None
    assert gate_isl.lazy_cut.cut_type is CutType.INCLUSION
    assert all(c == 2 for _, c in gate_isl.lazy_cut.pixels)
