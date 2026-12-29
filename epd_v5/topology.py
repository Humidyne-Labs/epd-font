"""Stage C: Deterministic OpenCV topology gate, counter-area metrics, and polarity-aware cuts."""

from __future__ import annotations

__all__ = [
    "CutType",
    "GateResult",
    "GateStatus",
    "LazyCut",
    "TopologyTarget",
    "count_topology",
    "evaluate_topology",
    "verify_bold_ink_ratio",
]

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

import cv2
import numpy as np

from epd_v5.config import MAX_BOLD_INK_RATIO, MIN_BOLD_INK_RATIO

if TYPE_CHECKING:
    from numpy.typing import NDArray

COUNTER_OPEN_COV_THRESHOLD = 0.20
COUNTER_RIM_COV_THRESHOLD = 0.15
MIN_ISLAND_COMPONENTS = 2


class CutType(Enum):
    """Constraint polarity for a lazy topological cut fed back to CP-SAT."""

    EXCLUSION = "EXCLUSION"  # sum(x[p] for p in pixels) <= |pixels| - 1
    INCLUSION = "INCLUSION"  # sum(x[p] for p in pixels) >= 1


class GateStatus(Enum):
    """Admission outcome from the Stage C topological verification gate."""

    ADMITTED = "ADMITTED"
    REJECTED_COUNTER = "REJECTED_COUNTER"
    REJECTED_ISLAND = "REJECTED_ISLAND"
    REJECTED_EMPTY = "REJECTED_EMPTY"


@dataclass(frozen=True, slots=True)
class LazyCut:
    """Single no-good or inclusion cut over a set of candidate grid pixels."""

    cut_type: CutType
    pixels: frozenset[tuple[int, int]]


@dataclass(frozen=True, slots=True)
class GateResult:
    """Topological gate evaluation result with optional lazy cut for re-solving."""

    status: GateStatus
    c_fg: int
    c_bg: int
    min_counter_area_px: int | None = None
    lazy_cut: LazyCut | None = None


@dataclass(frozen=True, slots=True)
class TopologyTarget:
    """Target topological invariants for Stage C admission."""

    expected_fg: int
    min_bg_holes: int
    donor_hole_masks: tuple[NDArray[np.float32], ...]
    min_counter_area_px: int = 2
    max_bg_holes: int | None = None


def count_topology(
    bmp: NDArray[np.uint8] | NDArray[np.bool_],
) -> tuple[int, int, NDArray[np.int32], NDArray[np.int32]]:
    """Return (C_fg_8conn, C_bg_holes_4conn, fg_labels, hole_labels)."""
    u8 = (bmp > 0).astype(np.uint8)
    n_fg, fg_labels = cv2.connectedComponents(u8, connectivity=8)
    c_fg = max(0, int(n_fg) - 1)

    padded = np.pad(u8, 1, mode="constant", constant_values=0)
    inv = (1 - padded).astype(np.uint8)
    _, bg_labels = cv2.connectedComponents(inv, connectivity=4)
    exterior_label = int(bg_labels[0, 0])
    hole_mask = (bg_labels > 0) & (bg_labels != exterior_label)
    inner_holes = hole_mask[1:-1, 1:-1]
    n_holes, hole_labels = cv2.connectedComponents(
        inner_holes.astype(np.uint8), connectivity=4
    )
    c_bg = max(0, int(n_holes) - 1)
    return (
        c_fg,
        c_bg,
        np.asarray(fg_labels, dtype=np.int32),
        np.asarray(hole_labels, dtype=np.int32),
    )


def _find_counter_exclusion_pixel(
    bmp: NDArray[np.uint8],
    w_obj: NDArray[np.int32],
    donor_hole_masks: tuple[NDArray[np.float32], ...],
    *,
    min_counter_area_px: int,
) -> tuple[int, int] | None:
    best_excl: tuple[int, int] | None = None
    best_excl_score = -1e9
    for h_cov in donor_hole_masks:
        open_in_hole = int(np.sum((h_cov >= COUNTER_OPEN_COV_THRESHOLD) & (bmp == 0)))
        if open_in_hole >= min_counter_area_px:
            continue
        candidates = np.argwhere((h_cov > 0.0) & (bmp == 1))
        if len(candidates) == 0:
            peak = np.unravel_index(int(np.argmax(h_cov)), h_cov.shape)
            if bmp[peak] == 1:
                candidates = np.array([peak])
        for r, c in candidates:
            score = float(h_cov[r, c]) * 2000.0 - float(w_obj[r, c])
            if score > best_excl_score:
                best_excl_score = score
                best_excl = (int(r), int(c))
    return best_excl


def _find_counter_rim_seal_pixel(
    bmp: NDArray[np.uint8],
    w_obj: NDArray[np.int32],
    donor_hole_masks: tuple[NDArray[np.float32], ...],
) -> tuple[int, int] | None:
    kernel = np.ones((3, 3), dtype=np.uint8)
    best_incl: tuple[int, int] | None = None
    best_incl_w = -(10**9)
    for h_cov in donor_hole_masks:
        core_u8 = (h_cov >= COUNTER_RIM_COV_THRESHOLD).astype(np.uint8)
        rim = cv2.dilate(core_u8, kernel, iterations=1).astype(bool) & (core_u8 == 0)
        for r, c in np.argwhere(rim & (bmp == 0)):
            val = int(w_obj[r, c])
            if val > best_incl_w:
                best_incl_w = val
                best_incl = (int(r), int(c))
    return best_incl


def _counter_repair_cut(
    bmp: NDArray[np.uint8],
    w_obj: NDArray[np.int32],
    donor_hole_masks: tuple[NDArray[np.float32], ...],
    *,
    min_counter_area_px: int = 2,
) -> LazyCut | None:
    """Repair a missing or undersized (< min_counter_area_px) counter."""
    best_excl = _find_counter_exclusion_pixel(
        bmp, w_obj, donor_hole_masks, min_counter_area_px=min_counter_area_px
    )
    if best_excl is not None:
        return LazyCut(CutType.EXCLUSION, frozenset({best_excl}))

    best_incl = _find_counter_rim_seal_pixel(bmp, w_obj, donor_hole_masks)
    if best_incl is not None:
        return LazyCut(CutType.INCLUSION, frozenset({best_incl}))

    return None


def _island_inclusion_cut(
    bmp: NDArray[np.uint8], fg_labels: NDArray[np.int32], c_fg: int
) -> LazyCut | None:
    """Emit a 1-px orthogonal separator slice adjacent to the smallest island."""
    if c_fg < MIN_ISLAND_COMPONENTS:
        return None
    sizes = sorted((int(np.sum(fg_labels == i)), i) for i in range(1, c_fg + 1))
    small_id = sizes[0][1]
    pts_a = np.argwhere(fg_labels == small_id)
    pts_b = np.argwhere((fg_labels > 0) & (fg_labels != small_id))
    if len(pts_a) == 0 or len(pts_b) == 0:
        return None

    diff = pts_a[:, None, :] - pts_b[None, :, :]
    dist2 = np.sum(diff * diff, axis=2)
    ia, ib = np.unravel_index(int(np.argmin(dist2)), dist2.shape)
    r0, c0 = int(pts_a[ia, 0]), int(pts_a[ia, 1])
    r1, c1 = int(pts_b[ib, 0]), int(pts_b[ib, 1])

    h_cell, w_cell = bmp.shape
    gap: set[tuple[int, int]] = set()
    if abs(c1 - c0) >= abs(r1 - r0):
        c_slice = c0 + (1 if c1 > c0 else -1)
        r_lo = max(0, min(r0, r1) - 1)
        r_hi = min(h_cell - 1, max(r0, r1) + 1)
        for rr in range(r_lo, r_hi + 1):
            if 0 <= c_slice < w_cell and bmp[rr, c_slice] == 0:
                gap.add((rr, c_slice))
    else:
        r_slice = r0 + (1 if r1 > r0 else -1)
        c_lo = max(0, min(c0, c1) - 1)
        c_hi = min(w_cell - 1, max(c0, c1) + 1)
        for cc in range(c_lo, c_hi + 1):
            if 0 <= r_slice < h_cell and bmp[r_slice, cc] == 0:
                gap.add((r_slice, cc))

    if not gap:
        return None
    return LazyCut(CutType.INCLUSION, frozenset(gap))


def _spurious_hole_cut(
    bmp: NDArray[np.uint8],
    w_obj: NDArray[np.int32],
    hole_labels: NDArray[np.int32],
    *,
    c_bg: int,
    donor_hole_masks: tuple[NDArray[np.float32], ...],
) -> LazyCut | None:
    """Emit an EXCLUSION cut on the weakest wall pixel closing a spurious (non-donor) hole."""
    h_cell, w_cell = bmp.shape
    u8 = (bmp > 0).astype(np.uint8)
    padded = np.pad(u8, 1, mode="constant", constant_values=0)
    _, bg_labels = cv2.connectedComponents(
        (1 - padded).astype(np.uint8), connectivity=4
    )
    ext_mask = (bg_labels == int(bg_labels[0, 0]))[1:-1, 1:-1]

    donor_union = np.zeros_like(bmp, dtype=bool)
    for m in donor_hole_masks:
        donor_union |= m > 0.0

    best_hid = 1
    best_key = (10**9, 10**9)
    for hid in range(1, c_bg + 1):
        hmask = hole_labels == hid
        overlap = int(np.sum(hmask & donor_union))
        area = int(np.sum(hmask))
        key = (overlap, area)
        if key < best_key:
            best_key = key
            best_hid = hid

    spurious = hole_labels == best_hid
    bridge_walls: list[tuple[int, int]] = []
    all_walls: list[tuple[int, int]] = []
    for r, c in np.argwhere(spurious):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = int(r) + dr, int(c) + dc
            if 0 <= nr < h_cell and 0 <= nc < w_cell and bmp[nr, nc]:
                all_walls.append((nr, nc))
                for er, ec in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    xr, xc = nr + er, nc + ec
                    if not (0 <= xr < h_cell and 0 <= xc < w_cell) or ext_mask[xr, xc]:
                        bridge_walls.append((nr, nc))
                        break

    candidates = list(dict.fromkeys(bridge_walls or all_walls))
    if not candidates:
        return None
    weakest = min(candidates, key=lambda p: int(w_obj[p[0], p[1]]))
    return LazyCut(CutType.EXCLUSION, frozenset({weakest}))


def evaluate_topology(
    bmp: NDArray[np.uint8],
    w_obj: NDArray[np.int32],
    target: TopologyTarget,
) -> GateResult:
    """Evaluate Stage C topological admission and emit a polarity-aware pixel lazy cut."""
    c_fg, c_bg, fg_labels, hole_labels = count_topology(bmp)
    qualified_areas: list[int] = []
    for hid in range(1, c_bg + 1):
        area = int(np.sum(hole_labels == hid))
        if area >= target.min_counter_area_px:
            qualified_areas.append(area)
    qualified_bg = len(qualified_areas)
    min_area = (
        min(qualified_areas)
        if qualified_areas
        else (0 if target.min_bg_holes > 0 else None)
    )

    def _result(status: GateStatus, cut: LazyCut | None = None) -> GateResult:
        return GateResult(
            status=status,
            c_fg=c_fg,
            c_bg=qualified_bg,
            min_counter_area_px=min_area,
            lazy_cut=cut,
        )

    spurious_ok = target.max_bg_holes is None or c_bg <= target.max_bg_holes
    if (
        c_fg == target.expected_fg
        and qualified_bg >= target.min_bg_holes
        and spurious_ok
    ):
        return _result(GateStatus.ADMITTED)

    if target.max_bg_holes is not None and c_bg > target.max_bg_holes:
        return _result(
            GateStatus.REJECTED_COUNTER,
            _spurious_hole_cut(
                bmp,
                w_obj,
                hole_labels,
                c_bg=c_bg,
                donor_hole_masks=target.donor_hole_masks,
            ),
        )
    if qualified_bg < target.min_bg_holes:
        return _result(
            GateStatus.REJECTED_COUNTER,
            _counter_repair_cut(
                bmp,
                w_obj,
                target.donor_hole_masks,
                min_counter_area_px=target.min_counter_area_px,
            ),
        )
    if c_fg > target.expected_fg:
        return _result(
            GateStatus.REJECTED_ISLAND, _island_inclusion_cut(bmp, fg_labels, c_fg)
        )

    if 0 < c_fg < target.expected_fg:
        active = np.argwhere(bmp == 1)
        if len(active) > 0:
            r, c = active[int(np.argmin([w_obj[r, c] for r, c in active]))]
            return _result(
                GateStatus.REJECTED_ISLAND,
                LazyCut(CutType.EXCLUSION, frozenset({(int(r), int(c))})),
            )

    peak = np.unravel_index(int(np.argmax(w_obj)), w_obj.shape)
    return _result(
        GateStatus.REJECTED_EMPTY,
        LazyCut(CutType.INCLUSION, frozenset({(int(peak[0]), int(peak[1]))})),
    )


def verify_bold_ink_ratio(
    regular_bitmaps: list[NDArray[np.uint8]], bold_bitmaps: list[NDArray[np.uint8]]
) -> tuple[float, bool]:
    """Compute Bold/Regular active ink ratio and check rated bounds [1.15, 1.45]."""
    reg_ink = sum(int(np.sum(b > 0)) for b in regular_bitmaps)
    bold_ink = sum(int(np.sum(b > 0)) for b in bold_bitmaps)
    if reg_ink == 0:
        return 0.0, False
    ratio = bold_ink / float(reg_ink)
    return ratio, (MIN_BOLD_INK_RATIO <= ratio <= MAX_BOLD_INK_RATIO)
