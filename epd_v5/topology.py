"""Stage C: Deterministic OpenCV topology gate, counter-area metrics, and polarity-aware cuts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import cv2
import numpy as np

from epd_v5.config import MAX_BOLD_INK_RATIO, MIN_BOLD_INK_RATIO


class CutType(Enum):
    EXCLUSION = "EXCLUSION"  # sum(x[p] for p in pixels) <= |pixels| - 1
    INCLUSION = "INCLUSION"  # sum(x[p] for p in pixels) >= 1


class GateStatus(Enum):
    ADMITTED = "ADMITTED"
    REJECTED_COUNTER = "REJECTED_COUNTER"
    REJECTED_ISLAND = "REJECTED_ISLAND"
    REJECTED_EMPTY = "REJECTED_EMPTY"


@dataclass(frozen=True)
class LazyCut:
    cut_type: CutType
    pixels: frozenset[tuple[int, int]]


@dataclass(frozen=True)
class GateResult:
    status: GateStatus
    c_fg: int
    c_bg: int
    min_counter_area_px: int | None = None
    lazy_cut: LazyCut | None = None


def count_topology(bmp: np.ndarray) -> tuple[int, int, np.ndarray, np.ndarray]:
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
    return c_fg, c_bg, fg_labels, hole_labels


def _counter_repair_cut(
    bmp: np.ndarray,
    w_obj: np.ndarray,
    donor_hole_masks: tuple[np.ndarray, ...],
    min_counter_area_px: int = 2,
) -> LazyCut | None:
    """Repair a missing or undersized (< min_counter_area_px) counter."""
    # Pass 1: Look for a donor hole that is filled or has fewer than min_counter_area_px open pixels
    best_excl: tuple[int, int] | None = None
    best_excl_score = -1e9
    for h_cov in donor_hole_masks:
        open_in_hole = int(np.sum((h_cov >= 0.20) & (bmp == 0)))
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

    if best_excl is not None:
        return LazyCut(CutType.EXCLUSION, frozenset({best_excl}))

    # Pass 2: Counter is leaking through a missing wall pixel -> seal highest-coverage rim pixel
    kernel = np.ones((3, 3), dtype=np.uint8)
    best_incl: tuple[int, int] | None = None
    best_incl_w = -10**9
    for h_cov in donor_hole_masks:
        core_u8 = (h_cov >= 0.15).astype(np.uint8)
        rim = cv2.dilate(core_u8, kernel, iterations=1).astype(bool) & (core_u8 == 0)
        leak_candidates = np.argwhere(rim & (bmp == 0))
        for r, c in leak_candidates:
            val = int(w_obj[r, c])
            if val > best_incl_w:
                best_incl_w = val
                best_incl = (int(r), int(c))

    if best_incl is not None:
        return LazyCut(CutType.INCLUSION, frozenset({best_incl}))

    return None


def _island_inclusion_cut(
    bmp: np.ndarray, fg_labels: np.ndarray, c_fg: int
) -> LazyCut | None:
    """Emit a 1-px orthogonal separator slice adjacent to the smallest island."""
    if c_fg < 2:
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
    bmp: np.ndarray,
    w_obj: np.ndarray,
    hole_labels: np.ndarray,
    c_bg: int,
    donor_hole_masks: tuple[np.ndarray, ...],
) -> LazyCut | None:
    """Emit an EXCLUSION cut on the weakest wall pixel closing a spurious (non-donor) hole."""
    h_cell, w_cell = bmp.shape
    u8 = (bmp > 0).astype(np.uint8)
    padded = np.pad(u8, 1, mode="constant", constant_values=0)
    _, bg_labels = cv2.connectedComponents((1 - padded).astype(np.uint8), connectivity=4)
    ext_mask = (bg_labels == int(bg_labels[0, 0]))[1:-1, 1:-1]

    # Pick the hole with lowest donor overlap (tie-break: smallest area)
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
                # Check if this wall pixel directly borders the exterior background
                for er, ec in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    xr, xc = nr + er, nc + ec
                    if not (0 <= xr < h_cell and 0 <= xc < w_cell) or ext_mask[xr, xc]:
                        bridge_walls.append((nr, nc))
                        break

    candidates = list(dict.fromkeys(bridge_walls or all_walls))
    if not candidates:
        return None
    # Snip the single weakest (lowest w_obj) bridge pixel closing the spurious hole
    weakest = min(candidates, key=lambda p: int(w_obj[p[0], p[1]]))
    return LazyCut(CutType.EXCLUSION, frozenset({weakest}))


def evaluate_topology(
    bmp: np.ndarray,
    w_obj: np.ndarray,
    expected_fg: int,
    min_bg_holes: int,
    donor_hole_masks: tuple[np.ndarray, ...],
    min_counter_area_px: int = 2,
    max_bg_holes: int | None = None,
) -> GateResult:
    """Evaluate Stage C topological admission and emit a polarity-aware pixel lazy cut."""
    c_fg, c_bg, fg_labels, hole_labels = count_topology(bmp)
    hole_areas = [int(np.sum(hole_labels == hid)) for hid in range(1, c_bg + 1)]
    qualified_areas = [a for a in hole_areas if a >= min_counter_area_px]
    qualified_bg = len(qualified_areas)
    min_area = min(qualified_areas) if qualified_areas else (0 if min_bg_holes > 0 else None)

    spurious_ok = max_bg_holes is None or c_bg <= max_bg_holes
    if c_fg == expected_fg and qualified_bg >= min_bg_holes and spurious_ok:
        return GateResult(
            GateStatus.ADMITTED,
            c_fg=c_fg,
            c_bg=qualified_bg,
            min_counter_area_px=min_area,
        )

    if max_bg_holes is not None and c_bg > max_bg_holes:
        cut = _spurious_hole_cut(bmp, w_obj, hole_labels, c_bg, donor_hole_masks)
        return GateResult(
            GateStatus.REJECTED_COUNTER,
            c_fg=c_fg,
            c_bg=qualified_bg,
            min_counter_area_px=min_area,
            lazy_cut=cut,
        )

    if qualified_bg < min_bg_holes:
        cut = _counter_repair_cut(
            bmp, w_obj, donor_hole_masks, min_counter_area_px=min_counter_area_px
        )
        return GateResult(
            GateStatus.REJECTED_COUNTER,
            c_fg=c_fg,
            c_bg=qualified_bg,
            min_counter_area_px=min_area,
            lazy_cut=cut,
        )

    if c_fg > expected_fg:
        cut = _island_inclusion_cut(bmp, fg_labels, c_fg)
        return GateResult(
            GateStatus.REJECTED_ISLAND,
            c_fg=c_fg,
            c_bg=qualified_bg,
            min_counter_area_px=min_area,
            lazy_cut=cut,
        )

    if 0 < c_fg < expected_fg:
        active = np.argwhere(bmp == 1)
        if len(active) > 0:
            worst_idx = int(np.argmin([w_obj[r, c] for r, c in active]))
            r, c = active[worst_idx]
            cut = LazyCut(CutType.EXCLUSION, frozenset({(int(r), int(c))}))
            return GateResult(
                GateStatus.REJECTED_ISLAND,
                c_fg=c_fg,
                c_bg=qualified_bg,
                min_counter_area_px=min_area,
                lazy_cut=cut,
            )

    peak = np.unravel_index(int(np.argmax(w_obj)), w_obj.shape)
    cut = LazyCut(CutType.INCLUSION, frozenset({(int(peak[0]), int(peak[1]))}))
    return GateResult(
        GateStatus.REJECTED_EMPTY,
        c_fg=c_fg,
        c_bg=qualified_bg,
        min_counter_area_px=min_area,
        lazy_cut=cut,
    )


def verify_bold_ink_ratio(
    regular_bitmaps: list[np.ndarray], bold_bitmaps: list[np.ndarray]
) -> tuple[float, bool]:
    """Compute Bold/Regular active ink ratio and check rated bounds [1.15, 1.45]."""
    reg_ink = sum(int(np.sum(b > 0)) for b in regular_bitmaps)
    bold_ink = sum(int(np.sum(b > 0)) for b in bold_bitmaps)
    if reg_ink == 0:
        return 0.0, False
    ratio = bold_ink / float(reg_ink)
    return ratio, (MIN_BOLD_INK_RATIO <= ratio <= MAX_BOLD_INK_RATIO)
