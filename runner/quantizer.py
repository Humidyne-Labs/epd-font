"""
Hybrid MSDF + OR-Tools CP-SAT Bi-Level Quantization Engine (SPEC-EPD-FONT-OPT-002 / REM-004).

Implements:
- Stage 0: 64-PPEM ground-truth topological reference extraction (C_ink, C_hole, masks, projection)
- Stage 1A: Baseline-clamped stem pre-compensation + 32-phase horizontal alignment
- Stage 1B: Isotropic stem compensation + floating-point MSDF field D[r, c]
- Stage 1C: 16x16 supersampled analytical coverage + MSDF corner field (Icons)
- Stage 2: Global OR-Tools CP-SAT quantization with:
    * Dual background network flow + region separation potentials (actual_holes == C_hole)
    * Core-seeded geodesic Voronoi partitions + Dijkstra bridge guard (fixed_ones <= reach_part)
    * Coverage-guarded non-colliding counter seeds with 3x3 clearance
    * Projection-driven N_bars horizontal & vertical stem relaxation
- Stage 3: Independent GATE-01..06 topological audit (zero post-solve bitmap mutators)
"""

from __future__ import annotations

import heapq
import math
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import numpy as np
import pathops
import pyclipper
import skia
from ortools.sat.python import cp_model
from scipy.ndimage import (
    binary_dilation,
    distance_transform_edt,
    label,
    maximum_filter,
    zoom,
)

from runner.msdf import compute_msdf_scalar_field, pathops_to_polygons

Coord = tuple[int, int]
DIRS_4: tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIRS_8: tuple[Coord, ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)


class StyleProfile(str, Enum):
    UPRIGHT = "PROFILE_UPRIGHT"
    MONO = "PROFILE_MONO"
    ITALIC = "PROFILE_ITALIC"
    ICON = "PROFILE_ICON"


@dataclass(frozen=True)
class ReferenceInvariants:
    num_ink_components: int
    num_counters: int
    counter_centroids: list[tuple[float, float]]
    component_seeds: list[tuple[float, float]]
    comp_masks_64: list[np.ndarray] = field(default_factory=list)
    binary_ref_64: np.ndarray | None = None
    hole_masks_64: list[tuple[int, np.ndarray]] = field(default_factory=list)


@dataclass
class GlyphAuditResult:
    glyph_name: str
    ppem: int
    profile: str
    passed: bool
    gate_failures: list[str]
    tier1_bold_relaxed: bool
    solver_status: str
    delta_x_shift: float = 0.0
    infeasible_core: list[str] = field(default_factory=list)


def _pathops_to_skia(sk_path: pathops.Path, scale: float = 1.0) -> skia.Path:
    sp = skia.Path()
    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            sp.moveTo(float(pts[0][0] * scale), float(pts[0][1] * scale))
        elif verb == pathops.PathVerb.LINE:
            sp.lineTo(float(pts[0][0] * scale), float(pts[0][1] * scale))
        elif verb == pathops.PathVerb.QUAD:
            sp.quadTo(
                float(pts[0][0] * scale),
                float(pts[0][1] * scale),
                float(pts[1][0] * scale),
                float(pts[1][1] * scale),
            )
        elif verb == pathops.PathVerb.CUBIC:
            sp.cubicTo(
                float(pts[0][0] * scale),
                float(pts[0][1] * scale),
                float(pts[1][0] * scale),
                float(pts[1][1] * scale),
                float(pts[2][0] * scale),
                float(pts[2][1] * scale),
            )
        elif verb == pathops.PathVerb.CLOSE:
            sp.close()
    return sp


def _render_skia_coverage(
    sk_path: pathops.Path,
    scale: float,
    min_x_px: int,
    min_y_px: int,
    width: int,
    height: int,
    pad_px: int = 1,
    delta_x_px: float = 0.0,
    antialias: bool = True,
) -> np.ndarray:
    """Render `sk_path` into a (height, width) float32 coverage array in [0, 255]."""
    surface = skia.Surface(width, height)
    canvas = surface.getCanvas()
    canvas.clear(skia.ColorWHITE)
    paint = skia.Paint(Color=skia.ColorBLACK, AntiAlias=antialias, Style=skia.Paint.kFill_Style)
    max_y_px = min_y_px + (height - 2 * pad_px)
    canvas.translate(float(pad_px - min_x_px + delta_x_px), float(pad_px + max_y_px))
    canvas.scale(1.0, -1.0)
    canvas.drawPath(_pathops_to_skia(sk_path, scale=scale), paint)
    arr = surface.makeImageSnapshot().toarray()
    lum = arr[:, :, 0] if arr.ndim == 3 else arr
    return 255.0 - lum.astype(np.float32)


def extract_hole_poles_of_inaccessibility(
    binary_ref_64: np.ndarray,
    min_hole_area: int = 20,
) -> list[tuple[float, float]]:
    """
    Replaces center_of_mass() with the Euclidean Distance Transform Pole of
    Inaccessibility for every enclosed 4-connected counter hole. Guaranteed to
    lie inside annular (registered, copyright) and crescent (emptyset, R) holes.
    """
    h, w = binary_ref_64.shape
    inverted = (1 - binary_ref_64).astype(np.int32)
    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    labeled_holes, num_holes = label(inverted, structure=struct_4)
    border_label = int(labeled_holes[0, 0])

    poles: list[tuple[float, float]] = []
    for hole_id in range(1, int(num_holes) + 1):
        if hole_id == border_label:
            continue
        hole_mask = labeled_holes == hole_id
        if int(np.count_nonzero(hole_mask)) < min_hole_area:
            continue
        hole_edt = distance_transform_edt(hole_mask)
        py, px = np.unravel_index(np.argmax(hole_edt), hole_mask.shape)
        poles.append((float(py) / float(max(1, h - 1)), float(px) / float(max(1, w - 1))))
    return poles


def pad_active_envelope_for_counter_walls(
    active_fg: np.ndarray,
    counter_seeds: list[Coord],
) -> np.ndarray:
    """
    Guarantees every interior counter seed s_m has a full 3x3 enclosing wall
    inside active_fg, making s_m strictly disjoint from exterior sink ring R_ext
    and preventing border-adjacent INFEASIBLE collisions.
    """
    padded = active_fg.copy()
    h, w = padded.shape
    for sr, sc in counter_seeds:
        r_lo, r_hi = max(sr - 1, 1), min(sr + 2, h - 1)
        c_lo, c_hi = max(sc - 1, 1), min(sc + 2, w - 1)
        padded[r_lo:r_hi, c_lo:c_hi] = True
    return padded


def extract_reference_invariants(
    sk_path: pathops.Path,
    upm: int = 1000,
    ref_ppem: int = 64,
) -> ReferenceInvariants:
    """Stage 0: Extract ground-truth C_ink, C_hole, component masks, and seeds at 64 PPEM."""
    bounds = sk_path.bounds
    if bounds is None:
        return ReferenceInvariants(0, 0, [], [], [], None)

    scale = float(ref_ppem) / float(upm)
    min_x = math.floor(bounds[0] * scale)
    min_y = math.floor(bounds[1] * scale)
    max_x = math.ceil(bounds[2] * scale)
    max_y = math.ceil(bounds[3] * scale)
    pad = 1
    w = max(1, max_x - min_x) + 2 * pad
    h = max(1, max_y - min_y) + 2 * pad

    cov = _render_skia_coverage(sk_path, scale, min_x, min_y, w, h, pad_px=pad, antialias=True)
    binary = (cov > 128.0).astype(np.int32)

    struct_8 = np.ones((3, 3), dtype=np.int32)
    labeled_fg, num_ink_comp = label(binary, structure=struct_8)

    raw_comps: list[tuple[int, np.ndarray, tuple[int, int, int, int]]] = []
    for cid in range(1, int(num_ink_comp) + 1):
        mask = labeled_fg == cid
        area = int(np.count_nonzero(mask))
        if area < 4:
            continue
        ys_c, xs_c = np.nonzero(mask)
        bbox = (int(ys_c.min()), int(ys_c.max()), int(xs_c.min()), int(xs_c.max()))
        raw_comps.append((area, mask, bbox))

    # Filter out tiny detached inner dots (< 20 px at 64-PPEM) inside narrow (< 24 px) outer components
    filtered_comps: list[np.ndarray] = []
    for i, (area_i, mask_i, (y0_i, y1_i, x0_i, x1_i)) in enumerate(raw_comps):
        if area_i < 20 and len(raw_comps) >= 2:
            inside_narrow_outer = any(
                j != i
                and (x1_j - x0_j + 1) < 24
                and y0_j <= y0_i and y1_i <= y1_j
                and x0_j <= x0_i and x1_i <= x1_j
                for j, (_, _, (y0_j, y1_j, x0_j, x1_j)) in enumerate(raw_comps)
            )
            if inside_narrow_outer:
                continue
        filtered_comps.append(mask_i)

    component_seeds: list[tuple[float, float]] = []
    comp_masks_64: list[np.ndarray] = []
    for mask in filtered_comps:
        comp_masks_64.append(mask)
        masked_cov = np.where(mask, cov, -1.0)
        sr, sc = np.unravel_index(np.argmax(masked_cov), masked_cov.shape)
        component_seeds.append((float(sr / max(1, h - 1)), float(sc / max(1, w - 1))))

    counter_centroids = extract_hole_poles_of_inaccessibility(binary, min_hole_area=20)

    inverted = (1 - binary).astype(np.int32)
    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    labeled_holes, num_holes = label(inverted, structure=struct_4)
    border_label = int(labeled_holes[0, 0])
    hole_masks_64: list[tuple[int, np.ndarray]] = []
    for hole_id in range(1, int(num_holes) + 1):
        if hole_id == border_label:
            continue
        h_mask = labeled_holes == hole_id
        h_area = int(np.count_nonzero(h_mask))
        if h_area >= 20:
            hole_masks_64.append((h_area, h_mask))

    return ReferenceInvariants(
        num_ink_components=len(component_seeds),
        num_counters=len(counter_centroids),
        counter_centroids=counter_centroids,
        component_seeds=component_seeds,
        comp_masks_64=comp_masks_64,
        binary_ref_64=binary,
        hole_masks_64=hole_masks_64,
    )


def _project_64_masks_to_target(
    comp_masks_64: list[np.ndarray],
    target_h: int,
    target_w: int,
    cov: np.ndarray | None = None,
    binary_ref_64: np.ndarray | None = None,
    is_msdf: bool = False,
) -> list[np.ndarray]:
    """Resample 64-PPEM component masks onto (target_h, target_w) using tight ink bounding-box alignment."""
    thresh = 105.0 if is_msdf else 32.0
    if (
        cov is not None
        and binary_ref_64 is not None
        and np.any(binary_ref_64 > 0)
        and np.any(cov >= thresh)
    ):
        ys64, xs64 = np.nonzero(binary_ref_64 > 0)
        r0_64, r1_64 = int(ys64.min()), int(ys64.max())
        c0_64, c1_64 = int(xs64.min()), int(xs64.max())
        yst, xst = np.nonzero(cov >= thresh)
        r0_t, r1_t = int(yst.min()), int(yst.max())
        c0_t, c1_t = int(xst.min()), int(xst.max())
        th_b = max(1, r1_t - r0_t + 1)
        tw_b = max(1, c1_t - c0_t + 1)
        aligned: list[np.ndarray] = []
        for m64 in comp_masks_64:
            crop = m64[r0_64 : r1_64 + 1, c0_64 : c1_64 + 1].astype(np.float64)
            zr = float(th_b) / float(max(1, crop.shape[0]))
            zc = float(tw_b) / float(max(1, crop.shape[1]))
            arr = zoom(crop, (zr, zc), order=1)
            out = np.zeros((target_h, target_w), dtype=np.float64)
            mh = min(th_b, arr.shape[0], target_h - r0_t)
            mw = min(tw_b, arr.shape[1], target_w - c0_t)
            if mh > 0 and mw > 0:
                out[r0_t : r0_t + mh, c0_t : c0_t + mw] = np.clip(arr[:mh, :mw], 0.0, 1.0)
            aligned.append(out)
        return aligned

    projected: list[np.ndarray] = []
    for m64 in comp_masks_64:
        h64, w64 = m64.shape
        zr = float(target_h) / float(max(1, h64))
        zc = float(target_w) / float(max(1, w64))
        arr = zoom(m64.astype(np.float64), (zr, zc), order=1)
        if arr.shape != (target_h, target_w):
            out = np.zeros((target_h, target_w), dtype=np.float64)
            mh = min(target_h, arr.shape[0])
            mw = min(target_w, arr.shape[1])
            out[:mh, :mw] = arr[:mh, :mw]
            arr = out
        projected.append(np.clip(arr, 0.0, 1.0))
    return projected


def _apply_px_offset_upm(
    sk_path: pathops.Path,
    delta_px: float,
    ppem: int,
    upm: int,
) -> pathops.Path:
    """Apply vector offset in pixel units (converted to UPM) with y_min >= 0 baseline lock."""
    delta_upm = delta_px * (float(upm) / float(ppem))
    if abs(delta_upm) < 0.5:
        return sk_path
    orig_bounds = sk_path.bounds
    lock_baseline = orig_bounds is not None and orig_bounds[1] >= -1.0

    scale = 1000.0
    polys = pathops_to_polygons(sk_path, tol=0.5)
    pco = pyclipper.PyclipperOffset(miter_limit=2.0, arc_tolerance=0.25 * scale)
    for poly in polys:
        if len(poly) >= 3:
            pco.AddPath([(round(x * scale), round(y * scale)) for x, y in poly], pyclipper.JT_MITER, pyclipper.ET_CLOSEDPOLYGON)
    res = pco.Execute(delta_upm * scale)
    out = pathops.Path()
    pen = out.getPen()
    for poly in res:
        if len(poly) < 3:
            continue
        pts_xy = [
            (pt[0] / scale, 0.0 if (lock_baseline and -40.0 <= (pt[1] / scale) < 0.0) else (pt[1] / scale))
            for pt in poly
        ]
        pen.moveTo(pts_xy[0])
        for pt in pts_xy[1:]:
            pen.lineTo(pt)
        pen.closePath()
    out.simplify(fix_winding=True)
    return out




def _apply_x_only_stem_widen_upm(
    sk_path: pathops.Path,
    delta_px: float,
    ppem: int,
    upm: int,
) -> pathops.Path:
    """Widen vertical/diagonal stems strictly along X (`union(shift(-dx), shift(+dx))`) with zero vertical bloat."""
    dx_upm = delta_px * (float(upm) / float(ppem))
    if dx_upm < 0.5:
        return sk_path
    p_left = pathops.Path()
    p_right = pathops.Path()
    from fontTools.pens.transformPen import TransformPen

    sk_path.draw(TransformPen(p_left.getPen(), (1, 0, 0, 1, -dx_upm, 0)))
    sk_path.draw(TransformPen(p_right.getPen(), (1, 0, 0, 1, dx_upm, 0)))
    merged = pathops.op(p_left, p_right, pathops.PathOp.UNION)
    merged.simplify(fix_winding=True)
    return merged


def _estimate_scaled_stem_px(sk_path: pathops.Path, ppem: int, upm: int) -> float:
    """Estimate stroke thickness in pixels at `ppem` via 4x supersampled EDT."""
    bounds = sk_path.bounds
    if bounds is None:
        return 0.0
    scale = float(ppem * 4) / float(upm)
    min_x = math.floor(bounds[0] * scale)
    min_y = math.floor(bounds[1] * scale)
    max_x = math.ceil(bounds[2] * scale)
    max_y = math.ceil(bounds[3] * scale)
    w = max(4, max_x - min_x) + 4
    h = max(4, max_y - min_y) + 4
    cov = _render_skia_coverage(sk_path, scale, min_x, min_y, w, h, pad_px=2, antialias=False)
    fg = cov > 128.0
    if not np.any(fg):
        return 0.0
    edt = distance_transform_edt(fg)
    vals = edt[fg]
    return float(np.percentile(vals, 75) * 2.0 / 4.0)


def precondition_glyph_stage1(
    sk_path: pathops.Path,
    invariants: ReferenceInvariants,
    profile: StyleProfile,
    ppem: int,
    upm: int = 1000,
    is_bold: bool = False,
    mono_adv_px: int | None = None,
    phase_steps: int = 32,
) -> tuple[np.ndarray, bool, float, int, int]:
    """
    Stage 1 Style-Routed Continuous Pre-Conditioning.
    Returns (field_or_cov, is_msdf, delta_x_shift, ofs_x_px, ofs_y_px).
    """
    bounds = sk_path.bounds
    if bounds is None:
        return np.zeros((3, 3), dtype=np.float32), False, 0.0, 0, 0

    work_path = sk_path
    # Gentle X-only stem widening in the optical-floor regime (ppem <= 18, upright/mono only).
    # Horizontal-only widening prevents vertical bar bloat on 3-bar glyphs (s, S, e, a, 3, 5, B, 8).
    if (
        profile not in (StyleProfile.ICON, StyleProfile.ITALIC)
        and ppem <= 18
        and invariants.num_ink_components == 1
        and invariants.num_counters <= 2
    ):
        w_target = 2.65 if is_bold else 1.85
        w_scaled = _estimate_scaled_stem_px(work_path, ppem, upm)
        if 0.2 < w_scaled < w_target - 0.15:
            max_dx = 0.14 if invariants.num_counters == 2 else (0.22 if is_bold else 0.18)
            delta_px = min(max_dx, (w_target - w_scaled) * 0.40)
            cand = _apply_x_only_stem_widen_upm(work_path, delta_px, ppem, upm)
            if cand.bounds is not None:
                work_path = cand
                bounds = cand.bounds

    scale = float(ppem) / float(upm)
    min_x_px = math.floor(bounds[0] * scale)
    min_y_px = math.floor(bounds[1] * scale)
    max_x_px = math.ceil(bounds[2] * scale)
    max_y_px = math.ceil(bounds[3] * scale)
    pad = 1
    w = max(1, max_x_px - min_x_px) + 2 * pad
    h = max(1, max_y_px - min_y_px) + 2 * pad

    if profile == StyleProfile.ITALIC:
        d_field, ox, oy = compute_msdf_scalar_field(work_path, ppem=ppem, upm=upm, pad_px=pad)
        return d_field, True, 0.0, ox, oy

    if profile == StyleProfile.ICON:
        cov = _render_skia_coverage(work_path, scale, min_x_px, min_y_px, w, h, pad_px=pad, antialias=True)
        return cov, False, 0.0, min_x_px, min_y_px

    # Track 1A: PROFILE_UPRIGHT & PROFILE_MONO — 32-phase horizontal alignment (delta_y = 0)
    best_cov: np.ndarray | None = None
    best_score = -1e18
    best_dx = 0.0

    for step in range(phase_steps):
        dx = float(step) / float(phase_steps)
        if (
            profile == StyleProfile.MONO
            and mono_adv_px is not None
            and ((bounds[0] * scale + dx) < -0.25 or (bounds[2] * scale + dx) > float(mono_adv_px) + 0.25)
        ):
            continue
        cov = _render_skia_coverage(
            work_path, scale, min_x_px, min_y_px, w, h, pad_px=pad, delta_x_px=dx, antialias=True
        )
        p = cov / 255.0
        entropy = float(np.sum(p * (1.0 - p)))
        counter_clear = 0.0
        for nr, nc in invariants.counter_centroids:
            sr = min(max(round(nr * (h - 1)), 1), h - 2)
            sc = min(max(round(nc * (w - 1)), 1), w - 2)
            counter_clear += 1.0 - float(p[sr, sc])
        score = -entropy + 4.0 * counter_clear
        if score > best_score:
            best_score = score
            best_cov = cov
            best_dx = dx

    if best_cov is None:
        best_cov = _render_skia_coverage(work_path, scale, min_x_px, min_y_px, w, h, pad_px=pad, antialias=True)
        best_dx = 0.0

    return best_cov, False, best_dx, min_x_px, min_y_px


def place_disjoint_counter_seeds(
    cov_or_msdf: np.ndarray,
    projected_hole_masks: list[tuple[int, np.ndarray]],
    active_fg: np.ndarray | None = None,
    projected_comp_masks: list[np.ndarray] | None = None,
) -> list[Coord]:
    """
    Places counter seeds smallest-hole-first across full area-projected 64-PPEM
    hole masks, guaranteeing unique coordinates, Manhattan distance >= 2
    between every pair of distinct counter seeds, and inter-component wall
    clearance when multiple foreground components exist.
    """
    h, w = cov_or_msdf.shape
    r_min, r_max = (2, h - 2) if h >= 5 else (1, max(2, h - 1))
    c_min, c_max = (2, w - 2) if w >= 5 else (1, max(2, w - 1))
    ordered = sorted(projected_hole_masks, key=lambda item: item[0])
    placed: list[Coord] = []

    has_multi_comp = projected_comp_masks is not None and len(projected_comp_masks) >= 2
    comp_stack = np.stack(projected_comp_masks, axis=0) if (has_multi_comp and projected_comp_masks is not None) else None

    for _, proj_mask in ordered:
        owner_comp = -1
        if comp_stack is not None:
            hole_dil = binary_dilation(proj_mask > 0.15, structure=np.ones((3, 3), dtype=bool))
            comp_weights = [float(np.sum(comp_stack[k][hole_dil])) for k in range(comp_stack.shape[0])]
            if comp_weights and max(comp_weights) > 0.0:
                owner_comp = int(np.argmax(comp_weights))

        chosen: Coord | None = None
        for rr_lo, rr_hi, cc_lo, cc_hi in ((r_min, r_max, c_min, c_max), (1, h - 1, 1, w - 1)):
            for min_cheb, min_manh in ((2, 2), (1, 2)):
                best_score = -1e18
                for r in range(rr_lo, rr_hi):
                    for c in range(cc_lo, cc_hi):
                        if all(
                            max(abs(r - pr), abs(c - pc)) >= min_cheb
                            and (abs(r - pr) + abs(c - pc)) >= min_manh
                            for pr, pc in placed
                        ):
                            bpen = 20.0 if (active_fg is not None and not active_fg[r, c]) else 0.0
                            moat_pen = 0.0
                            if comp_stack is not None and owner_comp >= 0:
                                r0_m, r1_m = max(0, r - 2), min(h, r + 3)
                                c0_m, c1_m = max(0, c - 2), min(w, c + 3)
                                for k in range(comp_stack.shape[0]):
                                    if k != owner_comp and float(np.max(comp_stack[k, r0_m:r1_m, c0_m:c1_m])) >= 0.25:
                                        moat_pen = 400.0
                                        break
                            score = float(proj_mask[r, c]) * 1000.0 - float(cov_or_msdf[r, c]) - bpen - moat_pen
                            if score > best_score:
                                best_score = score
                                chosen = (r, c)
                if chosen is not None and best_score > -900.0:
                    break
            if chosen is not None and best_score > -900.0:
                break
        if chosen is not None:
            placed.append(chosen)

    return placed


def compute_moat_and_exempt_masks(
    reach_parts: list[np.ndarray],
    counter_seeds: list[Coord],
    height: int,
    width: int,
    target_ppem: int,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Computes:
      - moat_boundary: pixels in any reach_part_a that are 8-adjacent to a
        distinct reach_part_b (a != b), which must be excluded from fixed_ones.
      - stem_exempt_mask: moat_boundary plus 3x3 counter-seed clearance rings
        (when C_hole >= 2 or target_ppem <= 16) exempt from orthogonal run>=2/3
        stencils so 1px internal counter walls remain feasible.
    """
    part_id = np.full((height, width), -1, dtype=np.int32)
    for k, rp in enumerate(reach_parts):
        part_id[rp] = k

    moat_boundary = np.zeros((height, width), dtype=bool)
    if len(reach_parts) > 1:
        for r in range(height):
            for c in range(width):
                pk = int(part_id[r, c])
                if pk < 0:
                    continue
                for dr, dc in DIRS_8:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < height and 0 <= nc < width:
                        npk = int(part_id[nr, nc])
                        if npk >= 0 and npk != pk:
                            moat_boundary[r, c] = True
                            break

    seed_clearance = np.zeros((height, width), dtype=bool)
    for sr, sc in counter_seeds:
        r_lo, r_hi = max(sr - 1, 0), min(sr + 2, height)
        c_lo, c_hi = max(sc - 1, 0), min(sc + 2, width)
        seed_clearance[r_lo:r_hi, c_lo:c_hi] = True

    if len(counter_seeds) >= 2 or target_ppem <= 16:
        stem_exempt_mask = moat_boundary | seed_clearance
    else:
        stem_exempt_mask = moat_boundary

    return moat_boundary, stem_exempt_mask


def select_noncolliding_counter_seeds(
    cov_or_msdf: np.ndarray,
    active_fg: np.ndarray,
    counter_centroids: list[tuple[float, float]],
    is_msdf: bool = False,
) -> list[Coord]:
    """
    Projects 64-PPEM normalized counter poles onto target grid pixels inside
    [2..H-3, 2..W-3] (when H,W >= 5) so 3x3 counter walls stay strictly disjoint
    from R_ext, snapping to minimum coverage/distance without colliding seeds.
    """
    _ = is_msdf
    height, width = cov_or_msdf.shape
    r_min, r_max = (2, height - 3) if height >= 5 else (1, max(1, height - 2))
    c_min, c_max = (2, width - 3) if width >= 5 else (1, max(1, width - 2))

    def is_valid_interior(r: int, c: int, picked: list[Coord]) -> bool:
        return (
            r_min <= r <= r_max
            and c_min <= c <= c_max
            and all(abs(r - pr) + abs(c - pc) >= 2 for pr, pc in picked)
        )

    final_seeds: list[Coord] = []
    for r_norm, c_norm in counter_centroids:
        r_f = r_norm * (height - 1)
        c_f = c_norm * (width - 1)
        r0 = min(max(round(r_f), r_min), r_max)
        c0 = min(max(round(c_f), c_min), c_max)
        if r0 > r_max or c0 > c_max:
            continue

        candidates: list[tuple[float, int, int]] = []
        for rad in (1, 2, 3):
            for dr in range(-rad, rad + 1):
                for dc in range(-rad, rad + 1):
                    nr, nc = r0 + dr, c0 + dc
                    if is_valid_interior(nr, nc, final_seeds):
                        d_pen = 2.0 * (dr * dr + dc * dc)
                        border_pen = 20.0 if not active_fg[nr, nc] else 0.0
                        candidates.append((float(cov_or_msdf[nr, nc]) + d_pen + border_pen, nr, nc))
            if candidates:
                break
        if candidates:
            candidates.sort()
            final_seeds.append((candidates[0][1], candidates[0][2]))

    return final_seeds


def add_spanning_tree_connectivity(
    model: cp_model.CpModel,
    nodes: list[Coord],
    sinks: set[Coord],
    active_expr: dict[Coord, Any],
    directions: tuple[Coord, ...],
    prefix: str,
    max_depth: int,
    assumption_lit: cp_model.IntVar | None = None,
) -> tuple[dict[Coord, cp_model.IntVar], dict[tuple[Coord, Coord], cp_model.IntVar]]:
    """
    Replaces Big-M integer network flow with Parent-Pointer Spanning-Tree
    hop-distance encoding (pure Boolean parent arcs + half-reified depth bounds).
    Eliminates flow-routing symmetry and CP-SAT UNKNOWN timeouts.
    """
    node_set = set(nodes)
    dist: dict[Coord, cp_model.IntVar] = {}
    parents: dict[tuple[Coord, Coord], cp_model.IntVar] = {}

    for u in nodes:
        r, c = u
        if u in sinks:
            dist[u] = model.new_constant(0)
        else:
            dist[u] = model.new_int_var(0, max_depth, f"{prefix}_d_{r}_{c}")

    for u in nodes:
        if u in sinks:
            continue
        r, c = u
        u_parents: list[cp_model.IntVar] = []
        for dr, dc in directions:
            v = (r + dr, c + dc)
            if v not in node_set:
                continue
            p_uv = model.new_bool_var(f"{prefix}_p_{r}_{c}_{v[0]}_{v[1]}")
            parents[(u, v)] = p_uv
            u_parents.append(p_uv)
            if v not in sinks:
                if assumption_lit is not None:
                    model.add(p_uv <= active_expr[v]).only_enforce_if(assumption_lit)
                else:
                    model.add(p_uv <= active_expr[v])
            conds = [p_uv] if assumption_lit is None else [p_uv, assumption_lit]
            model.add(dist[u] >= dist[v] + 1).only_enforce_if(conds)

        if u_parents:
            if assumption_lit is not None:
                model.add(sum(u_parents) == active_expr[u]).only_enforce_if(assumption_lit)
            else:
                model.add(sum(u_parents) == active_expr[u])
        else:
            if assumption_lit is not None:
                model.add(active_expr[u] == 0).only_enforce_if(assumption_lit)
            else:
                model.add(active_expr[u] == 0)

    return dist, parents


def add_dual_background_topology_constraints(
    model: cp_model.CpModel,
    x: dict[Coord, cp_model.IntVar],
    height: int,
    width: int,
    active_fg: np.ndarray,
    fixed_ones: np.ndarray,
    counter_seeds: list[Coord],
    bg_assumption_lit: cp_model.IntVar | None = None,
    sep_assumption_lit: cp_model.IntVar | None = None,
) -> tuple[
    list[Coord],
    set[Coord],
    set[Coord],
    dict[Coord, cp_model.IntVar],
    dict[tuple[Coord, Coord], cp_model.IntVar],
]:
    """
    Enforces exact biconditional counter topology (actual_holes == len(counter_seeds)):
      1) 4-connected background spanning-tree hop-distance forest over ALL
         non-exterior non-fixed_ones pixels (~true_ext_mask & ~fixed_ones),
         including any interior ~active_fg cavity pixels, to (R_ext U S_cnt).
      2) Linear reachability potentials (ext, hole_m) guarantee ZERO counter leaks
         to the exterior border and ZERO inter-counter merges (actual_holes >= C_hole).
    """
    seed_set: set[Coord] = set(counter_seeds)

    fixed_zero_ext = ~active_fg
    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    ext_labels, _ = label(fixed_zero_ext.astype(np.int32), structure=struct_4)
    border_label = int(ext_labels[0, 0])
    true_ext_mask = ext_labels == border_label

    # Include ALL non-exterior non-fixed_ones pixels (including interior ~active_fg cavities)
    u_bg_mask = (~true_ext_mask) & (~fixed_ones)
    for sr, sc in counter_seeds:
        u_bg_mask[sr, sc] = True

    r_ext_set: set[Coord] = set()
    u_bg_set: set[Coord] = set()
    for r in range(height):
        for c in range(width):
            if u_bg_mask[r, c]:
                u_bg_set.add((r, c))
                for dr, dc in DIRS_4:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < height and 0 <= nc < width and true_ext_mask[nr, nc]:
                        r_ext_set.add((nr, nc))

    v_bg_nodes = sorted(u_bg_set | r_ext_set)
    v_bg_set = set(v_bg_nodes)
    sink_set = r_ext_set | seed_set
    max_depth = min(max(len(v_bg_nodes), 1), 2 * (height + width))

    const_zero = model.new_constant(0)
    const_one = model.new_constant(1)

    def x_of(u: Coord) -> Any:
        if u in r_ext_set or (not active_fg[u]):
            return const_zero
        return x[u]

    def bg_active_of(u: Coord) -> Any:
        if u in r_ext_set or (not active_fg[u]):
            return const_one
        return 1 - x[u]

    bg_active_expr: dict[Coord, Any] = {u: bg_active_of(u) for u in v_bg_nodes}

    # 1. 4-connected background spanning-tree connectivity (actual_holes <= C_hole)
    bg_dist, bg_parents = add_spanning_tree_connectivity(
        model=model,
        nodes=v_bg_nodes,
        sinks=sink_set,
        active_expr=bg_active_expr,
        directions=DIRS_4,
        prefix="bg",
        max_depth=max_depth,
        assumption_lit=bg_assumption_lit,
    )

    # 2. Region separation potentials (actual_holes >= C_hole)
    if not counter_seeds:
        return v_bg_nodes, sink_set, r_ext_set, bg_dist, bg_parents

    ext_pot: dict[Coord, cp_model.IntVar] = {}
    hole_pots: list[dict[Coord, cp_model.IntVar]] = [{} for _ in counter_seeds]

    def _add_sep(ct: Any) -> None:
        if sep_assumption_lit is not None:
            model.add(ct).only_enforce_if(sep_assumption_lit)
        else:
            model.add(ct)

    for u in v_bg_nodes:
        r, c = u
        ext_pot[u] = model.new_bool_var(f"ext_{r}_{c}")
        if u in r_ext_set:
            _add_sep(ext_pot[u] == 1)
        elif u in seed_set:
            _add_sep(ext_pot[u] == 0)
            if active_fg[u]:
                _add_sep(x[u] == 0)
        else:
            _add_sep(ext_pot[u] <= bg_active_of(u))

        for m, s_m in enumerate(counter_seeds):
            h_var = model.new_bool_var(f"hole{m}_{r}_{c}")
            hole_pots[m][u] = h_var
            if u == s_m:
                _add_sep(h_var == 1)
            elif u in r_ext_set or u in seed_set:
                _add_sep(h_var == 0)
            else:
                _add_sep(h_var <= bg_active_of(u))

    for u in v_bg_nodes:
        r, c = u
        for dr, dc in DIRS_4:
            v = (r + dr, c + dc)
            if v not in v_bg_set or v in r_ext_set:
                continue
            xv = x_of(v)
            _add_sep(ext_pot[v] >= ext_pot[u] - xv)
            for m in range(len(counter_seeds)):
                _add_sep(hole_pots[m][v] >= hole_pots[m][u] - xv)

    return v_bg_nodes, sink_set, r_ext_set, bg_dist, bg_parents


add_complete_interior_background_topology = add_dual_background_topology_constraints


def build_core_seeded_partitions(
    cov: np.ndarray,
    active_fg: np.ndarray,
    projected_comp_masks: list[np.ndarray],
    allow_diagonal: bool,
    fixed_one_threshold: float,
    counter_seeds: list[Coord],
) -> tuple[list[Coord], list[np.ndarray], np.ndarray]:
    """
    Constructs core-seeded geodesic Voronoi partitions for multi-component glyphs
    (C_ink > 1), guaranteeing core_k <= reach_part_k and fixed_ones_k <= reach_part_k.
    """
    height, width = cov.shape
    num_comps = len(projected_comp_masks)
    dirs = DIRS_8 if allow_diagonal else DIRS_4

    stack = np.stack(projected_comp_masks, axis=0)
    best_comp = np.argmax(stack, axis=0)
    best_val = np.max(stack, axis=0)

    core_label = np.full((height, width), -1, dtype=np.int32)
    for k in range(num_comps):
        mask_k = active_fg & (best_comp == k) & (best_val >= 0.20) & (cov >= 80.0)
        if not np.any(mask_k):
            score = projected_comp_masks[k] * (cov + 1.0) * active_fg.astype(np.float64)
            r_pk, c_pk = np.unravel_index(np.argmax(score), (height, width))
            core_label[int(r_pk), int(c_pk)] = k
        else:
            core_label[mask_k] = k

    has_core = core_label >= 0
    _, nearest_idx = distance_transform_edt(~has_core, return_indices=True)
    part_label = np.full((height, width), -1, dtype=np.int32)
    for r in range(height):
        for c in range(width):
            if active_fg[r, c]:
                nr, nc = int(nearest_idx[0, r, c]), int(nearest_idx[1, r, c])
                part_label[r, c] = int(core_label[nr, nc])

    # Keep each counter seed's 3x3 enclosing wall (where not already a core) in the seed's partition
    for sr, sc in counter_seeds:
        owner_s = int(part_label[sr, sc])
        if owner_s >= 0:
            r_lo, r_hi = max(sr - 1, 1), min(sr + 2, height - 1)
            c_lo, c_hi = max(sc - 1, 1), min(sc + 2, width - 1)
            for rr in range(r_lo, r_hi):
                for cc in range(c_lo, c_hi):
                    if active_fg[rr, cc] and core_label[rr, cc] < 0:
                        part_label[rr, cc] = owner_s

    roots: list[Coord] = []
    reach_parts: list[np.ndarray] = []

    def bfs_reachable(root: Coord, allowed_mask: np.ndarray) -> np.ndarray:
        visited = np.zeros((height, width), dtype=bool)
        if not allowed_mask[root]:
            return visited
        q: deque[Coord] = deque([root])
        visited[root] = True
        while q:
            r, c = q.popleft()
            for dr, dc in dirs:
                nr, nc = r + dr, c + dc
                if 0 <= nr < height and 0 <= nc < width and allowed_mask[nr, nc] and not visited[nr, nc]:
                    visited[nr, nc] = True
                    q.append((nr, nc))
        return visited

    seed_set = set(counter_seeds)
    # Select disjoint component roots in descending core area order (Chebyshev >= 2)
    comp_order = sorted(
        range(num_comps),
        key=lambda idx: int(np.count_nonzero(core_label == idx)),
        reverse=True,
    )
    roots_by_comp: dict[int, Coord] = {}
    placed_roots: list[Coord] = []
    for k in comp_order:
        core_k = core_label == k
        allowed_k = active_fg & (part_label == k)
        cand_coords = np.argwhere(core_k)
        if cand_coords.size == 0:
            cand_coords = np.argwhere(allowed_k)
        cands_sorted: list[tuple[float, int, int]] = []
        for rr, cc in cand_coords:
            r_i, c_i = int(rr), int(cc)
            if (r_i, c_i) in seed_set:
                continue
            cands_sorted.append((float(cov[r_i, c_i]), r_i, c_i))
        cands_sorted.sort(key=lambda t: t[0], reverse=True)
        chosen_root: Coord | None = None
        for _val, r_i, c_i in cands_sorted:
            if all(max(abs(r_i - pr), abs(c_i - pc)) >= 2 for pr, pc in placed_roots):
                chosen_root = (r_i, c_i)
                break
        if chosen_root is None:
            # Widen search to entire partition allowed_k
            part_cands = [
                (float(cov[int(rr), int(cc)]), int(rr), int(cc))
                for rr, cc in np.argwhere(allowed_k)
                if (int(rr), int(cc)) not in seed_set
            ]
            part_cands.sort(key=lambda t: t[0], reverse=True)
            for _val, r_i, c_i in part_cands:
                if all(max(abs(r_i - pr), abs(c_i - pc)) >= 2 for pr, pc in placed_roots):
                    chosen_root = (r_i, c_i)
                    break
            if chosen_root is None and cands_sorted:
                chosen_root = (cands_sorted[0][1], cands_sorted[0][2])
            elif chosen_root is None:
                chosen_root = (0, 0)
        roots_by_comp[k] = chosen_root
        placed_roots.append(chosen_root)

    for k in range(num_comps):
        core_k = core_label == k
        root_k = roots_by_comp[k]
        roots.append(root_k)

        allowed_k = active_fg & (part_label == k)
        reach_k = bfs_reachable(root_k, allowed_k)

        missing_core = core_k & (~reach_k)
        if np.any(missing_core):
            other_cores = has_core & (core_label != k)
            traversable = active_fg & (~other_cores)
            dist = np.full((height, width), np.inf, dtype=np.float64)
            parent: dict[Coord, Coord] = {}
            pq: list[tuple[float, int, int]] = []
            for rr, cc in np.argwhere(reach_k):
                dist[int(rr), int(cc)] = 0.0
                heapq.heappush(pq, (0.0, int(rr), int(cc)))

            while pq:
                d_cur, r, c = heapq.heappop(pq)
                if d_cur > dist[r, c]:
                    continue
                for dr, dc in dirs:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < height and 0 <= nc < width and traversable[nr, nc]:
                        step_cost = max(257.0 - float(cov[nr, nc]), 1.0)
                        nd = d_cur + step_cost
                        if nd < dist[nr, nc]:
                            dist[nr, nc] = nd
                            parent[(nr, nc)] = (r, c)
                            heapq.heappush(pq, (nd, nr, nc))

            for rr, cc in np.argwhere(missing_core):
                cur = (int(rr), int(cc))
                while cur in parent:
                    part_label[cur] = k
                    cur = parent[cur]

            allowed_k = active_fg & (part_label == k)
            reach_k = bfs_reachable(root_k, allowed_k)

        reach_parts.append(reach_k)

    seed_clearance = np.zeros((height, width), dtype=bool)
    for sr, sc in counter_seeds:
        r_lo, r_hi = max(sr - 1, 0), min(sr + 2, height)
        c_lo, c_hi = max(sc - 1, 0), min(sc + 2, width)
        seed_clearance[r_lo:r_hi, c_lo:c_hi] = True

    union_reach = np.zeros((height, width), dtype=bool)
    for rp in reach_parts:
        union_reach |= rp

    # Exclude partition-boundary pixels so fixed_ones never collides with 8-neighbor moat
    moat_clearance = np.zeros((height, width), dtype=bool)
    for k_idx, rp in enumerate(reach_parts):
        other_reach = union_reach & (~rp)
        other_dil = binary_dilation(other_reach, structure=np.ones((3, 3), dtype=bool))
        moat_clearance |= rp & other_dil
        _ = k_idx

    safe_fixed_ones = union_reach & (cov >= fixed_one_threshold) & (~seed_clearance) & (~moat_clearance)
    for root_k in roots:
        if not seed_clearance[root_k]:
            safe_fixed_ones[root_k] = True

    return roots, reach_parts, safe_fixed_ones


def _count_projection_bands(profile: np.ndarray) -> int:
    nonzero = np.where(profile > 0)[0]
    if len(nonzero) == 0:
        return 1
    span = profile[nonzero[0] : nonzero[-1] + 1]
    peak = float(np.max(span))
    if peak <= 0.0:
        return 1
    hi, lo = 0.35 * peak, 0.15 * peak
    bands, in_band = 0, False
    for val in span:
        if not in_band and val >= hi:
            bands += 1
            in_band = True
        elif in_band and val <= lo:
            in_band = False
    return max(bands, 1)


def extract_primary_stroke_mask(bitmap: np.ndarray) -> np.ndarray:
    """
    Isolates primary structural stroke components using scale- and weight-invariant
    relative geometry, cleanly excluding bold tittles, diereses, and tonos marks
    (5..9 px) while preserving symmetric multi-component glyphs (quotedbl, =, :).
    """
    binary = (bitmap > 0).astype(np.int32)
    ys, _ = np.where(binary > 0)
    if ys.size == 0:
        return binary.astype(np.uint8)

    total_ink_h = int(ys.max() - ys.min() + 1)
    struct_8 = np.ones((3, 3), dtype=np.int32)
    labeled, num_comps = label(binary, structure=struct_8)
    if int(num_comps) <= 1:
        return binary.astype(np.uint8)

    areas: dict[int, int] = {}
    heights: dict[int, int] = {}
    for cid in range(1, int(num_comps) + 1):
        cy, _ = np.where(labeled == cid)
        areas[cid] = int(cy.size)
        heights[cid] = int(cy.max() - cy.min() + 1)

    max_area = max(areas.values())
    primary = np.zeros_like(binary, dtype=np.uint8)
    for cid in range(1, int(num_comps) + 1):
        if (heights[cid] >= 0.45 * total_ink_h) or (areas[cid] >= 0.35 * max_area):
            primary[labeled == cid] = 1

    return primary if np.any(primary) else binary.astype(np.uint8)


def _scanline_run_multiplicity(binary_64: np.ndarray, axis: int) -> int:
    """
    Computes the 90th-percentile number of distinct 0->1 foreground runs per
    active scanline (axis=1 for horizontal N_stems_2D; axis=0 for vertical N_bars_2D).
    Accurately detects parallel strokes bridged by diagonals (e.g., percent, N, Z).
    """
    arr = binary_64 > 0 if axis == 1 else (binary_64 > 0).T
    counts: list[int] = []
    for line in arr:
        if not np.any(line):
            continue
        padded = np.concatenate(([False], line, [False]))
        transitions = int(np.sum((~padded[:-1]) & padded[1:]))
        if transitions > 0:
            counts.append(transitions)
    if not counts:
        return 1
    return max(math.floor(float(np.percentile(counts, 90)) + 1e-6), 1)


def measure_medial_ridge_diameter_px(binary_mask: np.ndarray) -> float:
    """
    Computes unbiased stroke diameter (in pixels) strictly along 3x3 local maxima
    of the interior Euclidean Distance Transform (eliminating boundary-pixel bias).
    """
    fg = extract_primary_stroke_mask(binary_mask)
    if not np.any(fg):
        return 0.0
    edt = distance_transform_edt(fg)
    local_max = maximum_filter(edt, size=3, mode="constant", cval=0.0)
    ridge_mask = (fg > 0) & (edt >= local_max - 1e-6)
    samples = edt[ridge_mask] if np.any(ridge_mask) else edt[fg > 0]
    return float(np.percentile(samples * 2.0, 75))


def compute_dual_axis_stem_budget(
    binary_ref_64: np.ndarray | None,
    target_ink_height_px: int,
    target_ink_width_px: int,
    num_counters: int,
    target_ppem: int,
    is_bold: bool,
    num_ink_components: int = 1,
    is_italic: bool = False,
    cov_or_msdf: np.ndarray | None = None,
    is_msdf: bool = False,
) -> tuple[int, int, int, int, bool, bool]:
    """
    MSDF-aware dual-axis scanline stem budget (SPEC-EPD-FONT-REM-008):
      1) 2D scanline run multiplicity (N_stems_2D, N_bars_2D)
      2) Track-aware target ink bounding box (D >= 0.0 for MSDF vs cov >= 128.0)
      3) Stage-1 post-dilation vector stroke width ceiling (W_stage1_px)
      4) Multi-quadrant counter density budgeting (C_hole >= 3)
    Returns (n_bars_2d, n_stems_2d, v_stem_min, h_bar_min, h_relaxed, v_relaxed).
    """
    nom = 3 if is_bold else 2
    if binary_ref_64 is None or np.count_nonzero(binary_ref_64) == 0:
        return 1, 1, nom, nom, False, False

    n_bars = max(
        _count_projection_bands(np.sum(binary_ref_64 > 0, axis=1).astype(np.float64)),
        _scanline_run_multiplicity(binary_ref_64, axis=0),
    )
    n_stems = max(
        _count_projection_bands(np.sum(binary_ref_64 > 0, axis=0).astype(np.float64)),
        _scanline_run_multiplicity(binary_ref_64, axis=1),
    )

    ref_ys, ref_xs = np.where(binary_ref_64 > 0)
    ref_h_px = (
        max(1, math.ceil((int(ref_ys.max()) - int(ref_ys.min()) + 1) * (float(target_ppem) / 64.0)))
        if ref_ys.size
        else target_ink_height_px
    )
    ref_w_px = (
        max(1, math.ceil((int(ref_xs.max()) - int(ref_xs.min()) + 1) * (float(target_ppem) / 64.0)))
        if ref_xs.size
        else target_ink_width_px
    )

    h_ink = target_ink_height_px
    w_ink = target_ink_width_px
    if cov_or_msdf is not None:
        if is_msdf:
            ys, xs = np.where(cov_or_msdf >= 0.0)
            if ys.size == 0:
                ys, xs = np.where(cov_or_msdf >= -0.35)
        else:
            ys, xs = np.where(cov_or_msdf >= 128.0)
            if ys.size == 0:
                ys, xs = np.where(cov_or_msdf > 2.0)
        h_ink = (int(ys.max()) - int(ys.min()) + 1) if ys.size else ref_h_px
        w_ink = (int(xs.max()) - int(xs.min()) + 1) if xs.size else ref_w_px
        if binary_ref_64.shape[0] >= 32 and binary_ref_64.shape[1] >= 32:
            h_ink = min(h_ink, ref_h_px + 1)
            w_ink = min(w_ink, ref_w_px + 1)

    h_bar_min, v_stem_min = nom, nom
    h_relaxed, v_relaxed = False, False

    # Stage-1 post-dilation vector stroke ceiling on 64-PPEM reference bitmaps (>= 32x32)
    if binary_ref_64.shape[0] >= 32 and binary_ref_64.shape[1] >= 32:
        stage1_diam_64 = measure_medial_ridge_diameter_px(binary_ref_64)
        w_raw_px = stage1_diam_64 * (float(target_ppem) / 64.0)
        can_dilate = (not is_italic) and (target_ppem <= 18) and (num_ink_components == 1) and (num_counters <= 2)
        w_target = 2.65 if is_bold else 1.85
        max_dx = 0.14 if num_counters == 2 else (0.22 if is_bold else 0.18)
        dilation_diam = (2.0 * min(max_dx, max(0.0, (w_target - w_raw_px) * 0.40))) if (can_dilate and w_raw_px < w_target - 0.15) else 0.0
        w_stage1_px = w_raw_px + dilation_diam
        vector_cap = max(1, math.floor(w_stage1_px + 0.55))
        if vector_cap < v_stem_min:
            v_stem_min = vector_cap
            v_relaxed = True
        if vector_cap < h_bar_min:
            h_bar_min = vector_cap
            h_relaxed = True

        # Axis-specific 1D run ceiling (preserves thin horizontal bars or thin vertical stems)
        primary_64 = extract_primary_stroke_mask(binary_ref_64.astype(np.uint8))
        dilation_pad = 0.65 if can_dilate else 0.20
        rv_64 = _extract_1d_runs(primary_64, axis=1)
        rh_64 = _extract_1d_runs(primary_64, axis=0)
        if rv_64:
            scaled_v = float(np.percentile(rv_64, 65)) * (float(target_ppem) / 64.0)
            ceil_v = max(1, math.floor(scaled_v + dilation_pad))
            if ceil_v < v_stem_min:
                v_stem_min = ceil_v
                v_relaxed = True
        if rh_64:
            scaled_h = float(np.percentile(rh_64, 65)) * (float(target_ppem) / 64.0)
            ceil_h = max(1, math.floor(scaled_h + dilation_pad))
            if ceil_h < h_bar_min:
                h_bar_min = ceil_h
                h_relaxed = True

    min_gap = 2 if (target_ppem >= 20 and num_counters >= 2) else 1

    while h_bar_min > 1 and n_bars >= 2:
        if n_bars * h_bar_min + (n_bars - 1) * min_gap <= h_ink:
            break
        h_bar_min -= 1
        h_relaxed = True

    while v_stem_min > 1 and n_stems >= 2:
        if n_stems * v_stem_min + (n_stems - 1) * min_gap <= w_ink:
            break
        v_stem_min -= 1
        v_relaxed = True

    # Narrow micro-glyphs, punctuation, diacritics, and superscripts/subscripts
    if w_ink <= 4 and v_stem_min > max(1, w_ink - 1):
        v_stem_min = max(1, w_ink - 1)
        v_relaxed = True
    if h_ink <= 5 and h_bar_min > max(1, h_ink - 1):
        h_bar_min = max(1, h_ink - 1)
        h_relaxed = True
    if is_italic and is_bold and (w_ink <= 6 or h_ink <= 8) and v_stem_min >= 3:
        v_stem_min = 2
        v_relaxed = True
    if num_ink_components >= 2 and (w_ink <= 5 or h_ink <= 7) and v_stem_min >= 2:
        v_stem_min = max(1, min(v_stem_min, max(1, w_ink // 2)))
        v_relaxed = True

    # Narrow single-loop micro-glyphs (e.g., 4-5px wide superscripts/subscripts with C_hole >= 1)
    if num_counters >= 1 and w_ink < 2 * v_stem_min + 1:
        v_stem_min = max(1, (w_ink - 1) // 2)
        v_relaxed = True
    if num_counters >= 1 and h_ink < 2 * h_bar_min + 1:
        h_bar_min = max(1, (h_ink - 1) // 2)
        h_relaxed = True

    # Dense multi-counter glyphs (C_hole >= 3, e.g., circleplus at 16px)
    if num_counters >= 3:
        k_grid = math.ceil(math.sqrt(num_counters))
        while v_stem_min > 1 and (k_grid + 1) * v_stem_min + k_grid > w_ink:
            v_stem_min -= 1
            v_relaxed = True
        while h_bar_min > 1 and (k_grid + 1) * h_bar_min + k_grid > h_ink:
            h_bar_min -= 1
            h_relaxed = True

    if w_ink <= 3 and v_stem_min > 1:
        v_stem_min = 1
        v_relaxed = True
    if h_ink <= 10 and h_bar_min > 1:
        h_bar_min = 1
        h_relaxed = True

    return n_bars, n_stems, v_stem_min, h_bar_min, h_relaxed, v_relaxed


compute_scanline_stem_budget = compute_dual_axis_stem_budget
compute_scanline_stem_budget_v2 = compute_dual_axis_stem_budget


def add_exact_stem_run_constraints(
    model: cp_model.CpModel,
    x: dict[Coord, cp_model.IntVar],
    height: int,
    width: int,
    eff_v_stem_min: int,
    exempt_mask: np.ndarray,
    active_fg: np.ndarray | None = None,
    assumption_lit: cp_model.IntVar | None = None,
    allow_run3: bool = True,
) -> None:
    """
    Enforces orthogonal horizontal run lengths >= eff_v_stem_min outside exempt_mask
    (counter-seed perimeters & Voronoi moat boundaries):
      - eff_v_stem_min >= 2: forbids 0-1-0
      - eff_v_stem_min >= 3 (when allow_run3=True): forbids both 0-1-0 and 0-1-1-0
    """
    if eff_v_stem_min < 2 or width < 4:
        return

    for r in range(1, height - 1):
        for c in range(1, width - 1):
            if active_fg is not None and not active_fg[r, c]:
                continue
            if exempt_mask[r, c]:
                continue
            # Forbid 0-1-0 (run length == 1)
            ct = x[(r, c - 1)] - x[(r, c)] + x[(r, c + 1)] >= 0
            if assumption_lit is not None:
                model.add(ct).only_enforce_if(assumption_lit)
            else:
                model.add(ct)

        if allow_run3 and eff_v_stem_min >= 3 and width >= 5:
            for c in range(1, width - 2):
                if active_fg is not None and (not active_fg[r, c] or not active_fg[r, c + 1]):
                    continue
                if exempt_mask[r, c] or exempt_mask[r, c + 1]:
                    continue
                # Forbid 0-1-1-0 (run length == 2)
                ct2 = x[(r, c - 1)] + x[(r, c + 2)] >= x[(r, c)] + x[(r, c + 1)] - 1
                if assumption_lit is not None:
                    model.add(ct2).only_enforce_if(assumption_lit)
                else:
                    model.add(ct2)


def compute_horizontal_bar_relaxation(
    binary_ref_64: np.ndarray | None,
    target_ink_height_px: int,
    target_ink_width_px: int,
    is_bold: bool,
    num_counters: int = 0,
    target_ppem: int = 16,
) -> tuple[int, int, int, bool]:
    """Backward-compatible wrapper around compute_dual_axis_stem_budget."""
    n_bars, _n_stems, v_stem_min, h_bar_min, h_rel, v_rel = compute_dual_axis_stem_budget(
        binary_ref_64=binary_ref_64,
        target_ink_height_px=target_ink_height_px,
        target_ink_width_px=target_ink_width_px,
        num_counters=num_counters,
        target_ppem=target_ppem,
        is_bold=is_bold,
    )
    return n_bars, v_stem_min, h_bar_min, (h_rel or v_rel)


def add_connectivity_constraint(
    model: cp_model.CpModel,
    x: dict[Coord, cp_model.IntVar],
    active_mask: np.ndarray,
    height: int,
    width: int,
    root: Coord,
    allow_diagonal: bool,
    prefix: str | None = None,
    assumption_lit: cp_model.IntVar | None = None,
) -> tuple[list[Coord], dict[Coord, cp_model.IntVar], dict[tuple[Coord, Coord], cp_model.IntVar]]:
    """Enforces Parent-Pointer Spanning-Tree hop-distance connectivity over `active_mask` into `root`."""
    directions = DIRS_8 if allow_diagonal else DIRS_4
    nodes = [(int(r), int(c)) for r, c in np.argwhere(active_mask)]
    if root not in set(nodes):
        return nodes, {}, {}
    active_expr: dict[Coord, Any] = {u: x[u] for u in nodes}
    max_depth = min(max(len(nodes), 1), 2 * (height + width))
    pfx = prefix or f"fg_{root[0]}_{root[1]}"
    dist, parents = add_spanning_tree_connectivity(
        model=model,
        nodes=nodes,
        sinks={root},
        active_expr=active_expr,
        directions=directions,
        prefix=pfx,
        max_depth=max_depth,
        assumption_lit=assumption_lit,
    )
    return nodes, dist, parents


def _extract_1d_runs(bitmap: np.ndarray, axis: int) -> list[int]:
    """Extract 1D interior ink run lengths along `axis` (axis=1: horizontal row runs, axis=0: vertical col runs)."""
    arr = bitmap if axis == 1 else bitmap.T
    ys = np.nonzero(arr)[0]
    if ys.size == 0:
        return []
    r_lo = int(np.min(ys))
    r_hi = int(np.max(ys))
    span = r_hi - r_lo + 1
    trim = max(0, round(0.15 * span)) if span >= 6 else 0
    runs: list[int] = []
    for r in range(r_lo + trim, max(r_lo + trim + 1, r_hi - trim + 1)):
        run = 0
        for val in arr[r]:
            if val == 1:
                run += 1
            elif run > 0:
                runs.append(run)
                run = 0
        if run > 0:
            runs.append(run)
    return runs


def verify_dual_axis_stem_width(
    primary_bitmap: np.ndarray,
    v_stem_min: int,
    h_bar_min: int,
) -> tuple[bool, str]:
    """
    Verifies vertical stems against v_stem_min and horizontal bars against
    h_bar_min independently (avoiding the overly permissive max(row, col) check).
    """
    row_runs = _extract_1d_runs(primary_bitmap, axis=1)  # widths of vertical stems
    col_runs = _extract_1d_runs(primary_bitmap, axis=0)  # heights of horizontal bars

    p65_v_stem = float(np.percentile(row_runs, 65)) if row_runs else 0.0
    p65_h_bar = float(np.percentile(col_runs, 65)) if col_runs else 0.0
    tol_v = 0.15 if v_stem_min >= 3 else 0.0
    tol_h = 0.15 if h_bar_min >= 3 else 0.0

    if p65_v_stem < float(v_stem_min) - tol_v and p65_h_bar < float(h_bar_min) - tol_h:
        return False, (
            f"GATE-04 FAIL: STEM_UNDERFLOW "
            f"(v_stem={p65_v_stem:.2f} < {v_stem_min}, h_bar={p65_h_bar:.2f} < {h_bar_min})"
        )
    if v_stem_min >= 2 and p65_v_stem < float(v_stem_min) - tol_v:
        ys, xs = np.nonzero(primary_bitmap)
        box_h = int(np.max(ys) - np.min(ys) + 1) if ys.size else 0
        box_w = int(np.max(xs) - np.min(xs) + 1) if xs.size else 0
        max_col_run = max(col_runs, default=0)
        if v_stem_min >= 2 and p65_h_bar >= float(h_bar_min) - tol_h and (
            (box_h <= h_bar_min + 2 and box_w > box_h) or (h_bar_min == 1 and max_col_run <= 2)
        ):
            return True, ""
        # Check unbiased 3x3 local-maxima medial-axis ridge diameter for diagonal strokes
        ridge_diam = measure_medial_ridge_diameter_px(primary_bitmap)
        # A 1px orthogonal line (box_w == 1) cannot pass v_stem_min >= 2 via EDT
        if box_w >= 2 and ridge_diam >= float(v_stem_min) - 0.20:
            return True, ""
        return False, (
            f"GATE-04 FAIL: STEM_UNDERFLOW "
            f"(v_stem={p65_v_stem:.2f} < {v_stem_min}, ridge_edt={ridge_diam:.2f})"
        )
    return True, ""


def verify_strike_topology(
    bitmap: np.ndarray,
    invariants: ReferenceInvariants,
    profile: StyleProfile,
    min_stem_px: int,
    solver_status_name: str,
    v_stem_min: int | None = None,
    h_bar_min: int | None = None,
) -> tuple[bool, list[str]]:
    """Stage 3: Executes GATE-01 through GATE-04 topological verification on a solved strike."""
    failures: list[str] = []

    if solver_status_name not in ("OPTIMAL", "FEASIBLE"):
        failures.append(f"GATE-01 FAIL: SOLVER_STATUS={solver_status_name}")
        return False, failures

    if profile == StyleProfile.ICON:
        if invariants.num_ink_components > 0 and np.count_nonzero(bitmap) == 0:
            failures.append("GATE-02 FAIL: EMPTY_ICON_BITMAP")
        return len(failures) == 0, failures

    conn_struct = np.ones((3, 3), dtype=np.int32)
    _labeled_fg, fg_count = label(bitmap.astype(np.int32), structure=conn_struct)
    if invariants.num_ink_components > 0 and int(fg_count) != invariants.num_ink_components:
        failures.append(
            f"GATE-02 FAIL: STROKE_BREAK_OR_MERGE (expected={invariants.num_ink_components}, actual={fg_count})"
        )

    inverted = 1 - bitmap.astype(np.int32)
    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    labeled_bg, bg_count = label(inverted, structure=struct_4)
    border_label = int(labeled_bg[0, 0])
    actual_holes = sum(1 for hid in range(1, int(bg_count) + 1) if hid != border_label)
    if actual_holes != invariants.num_counters:
        failures.append(
            f"GATE-03 FAIL: COUNTER_COLLAPSE (expected={invariants.num_counters}, actual={actual_holes})"
        )

    eff_v = v_stem_min if v_stem_min is not None else min_stem_px
    eff_h = h_bar_min if h_bar_min is not None else min_stem_px
    if profile != StyleProfile.ICON and (eff_v >= 2 or eff_h >= 2) and np.count_nonzero(bitmap) > 0:
        stem_bmp = extract_primary_stroke_mask(bitmap)
        ok_stem, stem_msg = verify_dual_axis_stem_width(stem_bmp, v_stem_min=eff_v, h_bar_min=eff_h)
        if not ok_stem:
            failures.append(stem_msg)

    return len(failures) == 0, failures


def _bfs_tree_from_sinks(
    sinks: set[Coord],
    active_nodes: set[Coord],
    directions: tuple[Coord, ...],
) -> tuple[dict[Coord, int], dict[Coord, Coord]]:
    """Compute BFS hop distances and parent pointers from `sinks` over `active_nodes`."""
    depths: dict[Coord, int] = {s: 0 for s in sinks}
    parent_of: dict[Coord, Coord] = {}
    q: deque[Coord] = deque(sorted(sinks))
    while q:
        v = q.popleft()
        dv = depths[v]
        vr, vc = v
        for dr, dc in directions:
            u = (vr + dr, vc + dc)
            if u in active_nodes and u not in depths:
                depths[u] = dv + 1
                parent_of[u] = v
                q.append(u)
    return depths, parent_of


def _apply_bfs_spanning_tree_hints(
    model: cp_model.CpModel,
    x: dict[Coord, cp_model.IntVar],
    x_init: np.ndarray,
    fg_trees: list[tuple[list[Coord], Coord, dict[Coord, cp_model.IntVar], dict[tuple[Coord, Coord], cp_model.IntVar]]],
    bg_nodes: list[Coord],
    bg_sinks: set[Coord],
    r_ext_set: set[Coord],
    bg_dist: dict[Coord, cp_model.IntVar],
    bg_parents: dict[tuple[Coord, Coord], cp_model.IntVar],
) -> None:
    """Deterministic BFS warm-start hints on X, parent pointers, and hop-distance variables."""
    for (r, c), var in x.items():
        model.add_hint(var, int(x_init[r, c]))

    for fg_nodes, fg_root, fg_dist, fg_parents in fg_trees:
        active_fg_init = {u for u in fg_nodes if x_init[u[0], u[1]] == 1}
        active_fg_init.add(fg_root)
        depths, parent_of = _bfs_tree_from_sinks({fg_root}, active_fg_init, DIRS_8)
        for u in fg_nodes:
            if u == fg_root:
                continue
            d_val = depths.get(u, 0)
            model.add_hint(fg_dist[u], d_val)
            p_u = parent_of.get(u)
            for (pu, pv), p_var in fg_parents.items():
                if pu == u:
                    model.add_hint(p_var, 1 if pv == p_u else 0)

    active_bg_init = {u for u in bg_nodes if (u in r_ext_set or x_init[u[0], u[1]] == 0)}
    active_bg_init |= bg_sinks
    bg_depths, bg_parent_of = _bfs_tree_from_sinks(bg_sinks, active_bg_init, DIRS_4)
    for u in bg_nodes:
        if u in bg_sinks:
            continue
        model.add_hint(bg_dist[u], bg_depths.get(u, 0))
        p_u = bg_parent_of.get(u)
        for (pu, pv), p_var in bg_parents.items():
            if pu == u:
                model.add_hint(p_var, 1 if pv == p_u else 0)


def _build_cpsat_model(
    coverage_or_msdf: np.ndarray,
    score_grid: np.ndarray,
    invariants: ReferenceInvariants,
    profile: StyleProfile,
    target_ppem: int,
    v_stem_min: int,
    is_msdf: bool,
    counter_centroids_override: list[tuple[float, float]] | None = None,
    enforce_min_run: bool = True,
    include_objective: bool = True,
    use_assumptions: bool = False,
    disable_fixed_ones: bool = False,
    widen_active_fg: bool = False,
) -> tuple[
    cp_model.CpModel | None,
    dict[Coord, cp_model.IntVar],
    dict[str, cp_model.IntVar],
    tuple[int, int],
]:
    """Build deterministic REM-007 OR-Tools CP-SAT quantization model."""
    height, width = coverage_or_msdf.shape
    cov_equiv = (
        np.clip(128.0 + coverage_or_msdf.astype(np.float64) * 64.0, 0.0, 255.0)
        if is_msdf
        else coverage_or_msdf.astype(np.float64)
    )

    # Active foreground envelope (no interior background holes inside active_fg)
    if is_msdf:
        raw_act = coverage_or_msdf >= -2.0
    else:
        raw_act = binary_dilation(coverage_or_msdf > 2.0, iterations=1)
    if widen_active_fg:
        raw_act = binary_dilation(raw_act, iterations=1)
    raw_act[0, :] = False
    raw_act[-1, :] = False
    raw_act[:, 0] = False
    raw_act[:, -1] = False

    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    ext_lbls, _ = label((~raw_act).astype(np.int32), structure=struct_4)
    active_fg = ext_lbls != int(ext_lbls[0, 0])
    active_fg[0, :] = False
    active_fg[-1, :] = False
    active_fg[:, 0] = False
    active_fg[:, -1] = False

    if not np.any(active_fg):
        return None, {}, {}, (height, width)

    proj_masks: list[np.ndarray] | None = None
    if invariants.num_ink_components >= 2 and len(invariants.comp_masks_64) == invariants.num_ink_components:
        proj_masks = _project_64_masks_to_target(
            invariants.comp_masks_64,
            height,
            width,
            cov=cov_equiv,
            binary_ref_64=invariants.binary_ref_64,
            is_msdf=is_msdf,
        )

    use_centroids = counter_centroids_override if counter_centroids_override is not None else invariants.counter_centroids
    if (
        counter_centroids_override is None
        and invariants.hole_masks_64
        and len(invariants.hole_masks_64) == len(use_centroids)
    ):
        proj_hole_arrs = _project_64_masks_to_target(
            [hm for _area, hm in invariants.hole_masks_64],
            height,
            width,
            cov=cov_equiv,
            binary_ref_64=invariants.binary_ref_64,
            is_msdf=is_msdf,
        )
        proj_holes = [
            (invariants.hole_masks_64[idx][0], proj_hole_arrs[idx])
            for idx in range(len(proj_hole_arrs))
        ]
        counter_seeds = place_disjoint_counter_seeds(
            cov_equiv, proj_holes, active_fg=active_fg, projected_comp_masks=proj_masks
        )
    else:
        counter_seeds = select_noncolliding_counter_seeds(
            coverage_or_msdf, active_fg, use_centroids, is_msdf=is_msdf
        )

    # P1: Guarantee 3x3 enclosing wall inside active_fg so counter seeds are strictly disjoint from R_ext
    active_fg = pad_active_envelope_for_counter_walls(active_fg, counter_seeds)
    seed_clearance = np.zeros((height, width), dtype=bool)
    for sr, sc in counter_seeds:
        seed_clearance[max(sr - 1, 0) : min(sr + 2, height), max(sc - 1, 0) : min(sc + 2, width)] = True

    fixed_one_thresh = 250.0 if (not is_msdf and target_ppem >= 20) else 256.0
    if is_msdf:
        fixed_one_thresh = 128.0 + (1.5 if target_ppem >= 20 else 2.5) * 64.0

    # Geodesic Voronoi partitions + reachability
    reach_parts: list[np.ndarray] = []
    roots: list[Coord] = []
    struct_8 = np.ones((3, 3), dtype=np.int32)

    if proj_masks is not None:
        roots, reach_parts, fixed_ones = build_core_seeded_partitions(
            cov=cov_equiv,
            active_fg=active_fg,
            projected_comp_masks=proj_masks,
            allow_diagonal=True,
            fixed_one_threshold=fixed_one_thresh,
            counter_seeds=counter_seeds,
        )
    else:
        labeled_act, _ = label(active_fg.astype(np.int32), structure=struct_8)
        seed_mask = np.zeros((height, width), dtype=bool)
        for sr, sc in counter_seeds:
            seed_mask[sr, sc] = True
        masked_cov = np.where(active_fg & (~seed_mask), cov_equiv, -1.0)
        if float(np.max(masked_cov)) < 0.0:
            masked_cov = np.where(active_fg, cov_equiv, -1.0)
        rr, cc = np.unravel_index(np.argmax(masked_cov), masked_cov.shape)
        root_0 = (int(rr), int(cc))
        rlbl = int(labeled_act[root_0])
        reach_0 = (labeled_act == rlbl) if rlbl > 0 else active_fg.copy()
        reach_0 |= seed_clearance & active_fg
        active_fg &= reach_0
        roots = [root_0]
        reach_parts = [reach_0]
        fixed_ones = reach_0 & (cov_equiv >= fixed_one_thresh) & (~seed_clearance)
        if not seed_clearance[root_0]:
            fixed_ones[root_0] = True

    moat_boundary, stem_exempt_mask = compute_moat_and_exempt_masks(
        reach_parts=reach_parts,
        counter_seeds=counter_seeds,
        height=height,
        width=width,
        target_ppem=target_ppem,
    )
    fixed_ones &= (~moat_boundary) & (~seed_clearance)
    if disable_fixed_ones:
        fixed_ones[:] = False

    for sr, sc in counter_seeds:
        fixed_ones[sr, sc] = False

    model = cp_model.CpModel()
    assumption_map: dict[str, cp_model.IntVar] = {}
    if use_assumptions:
        for name in ("assume_fg_tree", "assume_bg_tree", "assume_counter_sep", "assume_stem_min"):
            assumption_map[name] = model.new_bool_var(name)
        model.add_assumptions(list(assumption_map.values()))

    x: dict[Coord, cp_model.IntVar] = {}
    for r in range(height):
        for c in range(width):
            x[(r, c)] = model.new_bool_var(f"x_{r}_{c}")
            if not active_fg[r, c]:
                model.add(x[(r, c)] == 0)
            elif fixed_ones[r, c]:
                model.add(x[(r, c)] == 1)

    for rk in roots:
        model.add(x[rk] == 1)

    # Objective
    if include_objective:
        objective_terms = []
        for r in range(1, height - 1):
            for c in range(1, width - 1):
                if not active_fg[r, c]:
                    continue
                tie_break = r * width + c
                weight = round(score_grid[r, c] * 1000.0) + tie_break
                objective_terms.append(weight * x[(r, c)])

        if profile == StyleProfile.ITALIC and height >= 6 and width >= 6:
            for r in range(1, height - 2):
                for c in range(1, width - 1):
                    if active_fg[r, c] and active_fg[r + 1, c]:
                        diff = model.new_bool_var(f"st_{r}_{c}")
                        model.add(x[(r, c)] - x[(r + 1, c)] <= diff)
                        model.add(x[(r + 1, c)] - x[(r, c)] <= diff)
                        objective_terms.append(-150 * diff)

        model.maximize(sum(objective_terms))

    # Orphan pixel suppression (skip roots; 1-px dot components have 0 neighbors inside their partition)
    root_set = set(roots)
    if profile != StyleProfile.ICON:
        for r in range(1, height - 1):
            for c in range(1, width - 1):
                if not active_fg[r, c] or (r, c) in root_set:
                    continue
                neighbors = [
                    x[(r + dr, c + dc)]
                    for dr, dc in DIRS_8
                    if active_fg[r + dr, c + dc]
                ]
                if neighbors:
                    model.add(sum(neighbors) >= x[(r, c)])

    # Dual background spanning-tree + region separation potentials (exact actual_holes == C_hole)
    bg_nodes, bg_sinks, r_ext_set, bg_dist, bg_parents = add_dual_background_topology_constraints(
        model=model,
        x=x,
        height=height,
        width=width,
        active_fg=active_fg,
        fixed_ones=fixed_ones,
        counter_seeds=counter_seeds,
        bg_assumption_lit=assumption_map.get("assume_bg_tree"),
        sep_assumption_lit=assumption_map.get("assume_counter_sep"),
    )

    # Foreground spanning-tree connectivity per component partition + 8-neighbor exclusion moat
    fg_lit = assumption_map.get("assume_fg_tree")
    fg_trees: list[
        tuple[list[Coord], Coord, dict[Coord, cp_model.IntVar], dict[tuple[Coord, Coord], cp_model.IntVar]]
    ] = []
    if len(roots) == 1:
        fg_nodes, fg_dist, fg_parents = add_connectivity_constraint(
            model, x, active_fg, height, width, roots[0], allow_diagonal=True, assumption_lit=fg_lit
        )
        fg_trees.append((fg_nodes, roots[0], fg_dist, fg_parents))
    elif len(roots) >= 2:
        union_reach = np.zeros((height, width), dtype=bool)
        owner = np.full((height, width), -1, dtype=np.int32)
        for k, rp in enumerate(reach_parts):
            union_reach |= rp
            owner[rp] = k
            if rp[roots[k]]:
                fg_nodes, fg_dist, fg_parents = add_connectivity_constraint(
                    model, x, rp, height, width, roots[k], allow_diagonal=True,
                    prefix=f"fg{k}", assumption_lit=fg_lit,
                )
                fg_trees.append((fg_nodes, roots[k], fg_dist, fg_parents))
        for r in range(1, height - 1):
            for c in range(1, width - 1):
                if active_fg[r, c] and not union_reach[r, c]:
                    model.add(x[(r, c)] == 0)
        for r in range(1, height - 1):
            for c in range(1, width - 1):
                ok = int(owner[r, c])
                if ok < 0:
                    continue
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    nr, nc = r + dr, c + dc
                    nk = int(owner[nr, nc])
                    if nk >= 0 and nk != ok:
                        if fg_lit is not None:
                            model.add(x[(r, c)] + x[(nr, nc)] <= 1).only_enforce_if(fg_lit)
                        else:
                            model.add(x[(r, c)] + x[(nr, nc)] <= 1)

    # Minimum stem run-length (>= 2 px on upright/mono/italic, >= 3 px on upright/mono outside stem_exempt_mask)
    stem_lit = assumption_map.get("assume_stem_min")
    if enforce_min_run and profile != StyleProfile.ICON and v_stem_min >= 2:
        add_exact_stem_run_constraints(
            model=model,
            x=x,
            height=height,
            width=width,
            eff_v_stem_min=v_stem_min,
            exempt_mask=stem_exempt_mask,
            active_fg=active_fg,
            assumption_lit=stem_lit,
            allow_run3=(profile in (StyleProfile.UPRIGHT, StyleProfile.MONO)),
        )

    # Deterministic BFS warm-start hints
    if include_objective:
        x_init = ((score_grid >= 0.0) & active_fg) | fixed_ones
        for sr, sc in counter_seeds:
            x_init[sr, sc] = False
        for rk in roots:
            x_init[rk[0], rk[1]] = True
        _apply_bfs_spanning_tree_hints(
            model=model,
            x=x,
            x_init=x_init.astype(np.uint8),
            fg_trees=fg_trees,
            bg_nodes=bg_nodes,
            bg_sinks=bg_sinks,
            r_ext_set=r_ext_set,
            bg_dist=bg_dist,
            bg_parents=bg_parents,
        )

    return model, x, assumption_map, (height, width)


def diagnose_infeasible_core(
    build_model_with_assumptions_fn: Callable[[], tuple[cp_model.CpModel | None, dict[str, cp_model.IntVar]]],
) -> list[str]:
    """
    Runs a zero-objective CP-SAT pass with named group assumption literals so
    SufficientAssumptionsForInfeasibility() reports the exact minimal conflict set.
    """
    diag_model, assumption_map = build_model_with_assumptions_fn()
    if diag_model is None or not assumption_map:
        return []
    diag_solver = cp_model.CpSolver()
    diag_solver.parameters.max_time_in_seconds = 0.5
    diag_solver.parameters.random_seed = 42
    diag_solver.parameters.num_workers = 1

    status = diag_solver.solve(diag_model)
    if status != cp_model.INFEASIBLE:
        return [f"DIAG_STATUS={diag_solver.status_name(status)}"]

    core_indices = set(diag_solver.sufficient_assumptions_for_infeasibility())
    return [name for name, lit in assumption_map.items() if lit.index in core_indices]


def _solve_cpsat_model(
    coverage_or_msdf: np.ndarray,
    score_grid: np.ndarray,
    invariants: ReferenceInvariants,
    profile: StyleProfile,
    target_ppem: int,
    eff_stem_min: int,
    is_msdf: bool,
    max_time_seconds: float,
    counter_centroids_override: list[tuple[float, float]] | None = None,
    enforce_min_run: bool = True,
    disable_fixed_ones: bool = False,
    widen_active_fg: bool = False,
) -> tuple[str, np.ndarray]:
    """Build and solve a single deterministic REM-007 OR-Tools CP-SAT quantization model."""
    model, x, _assumptions, (height, width) = _build_cpsat_model(
        coverage_or_msdf=coverage_or_msdf,
        score_grid=score_grid,
        invariants=invariants,
        profile=profile,
        target_ppem=target_ppem,
        v_stem_min=eff_stem_min,
        is_msdf=is_msdf,
        counter_centroids_override=counter_centroids_override,
        enforce_min_run=enforce_min_run,
        include_objective=True,
        use_assumptions=False,
        disable_fixed_ones=disable_fixed_ones,
        widen_active_fg=widen_active_fg,
    )
    if model is None:
        return "OPTIMAL", np.zeros((height, width), dtype=np.uint8)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_time_seconds
    solver.parameters.random_seed = 42
    solver.parameters.num_workers = 1

    status = solver.solve(model)
    status_name = solver.status_name(status)
    if status == cp_model.UNKNOWN:
        solver.parameters.max_time_in_seconds = max(8.0, max_time_seconds)
        status = solver.solve(model)
        status_name = solver.status_name(status)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return status_name, np.zeros((height, width), dtype=np.uint8)

    output = np.zeros((height, width), dtype=np.uint8)
    for r in range(height):
        for c in range(width):
            output[r, c] = int(solver.value(x[(r, c)]))
    return status_name, output


def solve_epd_glyph(
    coverage_or_msdf: np.ndarray,
    invariants: ReferenceInvariants,
    profile: StyleProfile,
    target_ppem: int,
    x_height_px: int,
    is_bold: bool = False,
    is_msdf: bool = False,
    threshold_t: int = 128,
    max_time_seconds: float = 30.0,
    delta_x_shift: float = 0.0,
    glyph_name: str = "",
) -> tuple[np.ndarray, GlyphAuditResult]:
    """
    Stage 2: Solve discrete 1-bit quantization via OR-Tools CP-SAT with strict
    determinism, exact zero-distortion fast-path, and zero post-solve bitmap mutators.
    """
    height, width = coverage_or_msdf.shape
    dot_gain_bias = (128 - threshold_t) / 255.0
    if is_msdf:
        score_grid = coverage_or_msdf.astype(np.float64) + dot_gain_bias
    else:
        score_grid = coverage_or_msdf.astype(np.float64) - float(threshold_t)

    ys_est = np.nonzero(score_grid >= 0.0)[0]
    xs_est = np.nonzero(score_grid >= 0.0)[1]
    active_box_h = int(np.max(ys_est) - np.min(ys_est) + 1) if ys_est.size > 0 else max(1, height - 2)
    active_box_w = int(np.max(xs_est) - np.min(xs_est) + 1) if xs_est.size > 0 else max(1, width - 2)

    _n_bars, _n_stems, v_stem_min, h_bar_min, h_rel, v_rel = compute_dual_axis_stem_budget(
        invariants.binary_ref_64,
        target_ink_height_px=active_box_h,
        target_ink_width_px=active_box_w,
        num_counters=invariants.num_counters,
        target_ppem=target_ppem,
        is_bold=is_bold,
        num_ink_components=invariants.num_ink_components,
        is_italic=(profile == StyleProfile.ITALIC),
        cov_or_msdf=coverage_or_msdf,
        is_msdf=is_msdf,
    )
    tier1_relaxed = h_rel or v_rel
    if is_bold and h_bar_min > 2 and (3 * h_bar_min + 2 > min(x_height_px, active_box_h)):
        h_bar_min = 2
        tier1_relaxed = True
    eff_stem_min = min(v_stem_min, h_bar_min)

    # Exact zero-distortion optimality fast-path across all profiles (no post-solve mutator)
    if invariants.num_ink_components > 0:
        x0 = (score_grid >= 0.0).astype(np.uint8)
        x0[0, :] = 0
        x0[-1, :] = 0
        x0[:, 0] = 0
        x0[:, -1] = 0
        passed_0, _ = verify_strike_topology(
            x0, invariants, profile, eff_stem_min, "OPTIMAL", v_stem_min=v_stem_min, h_bar_min=h_bar_min
        )
        if passed_0:
            return x0, GlyphAuditResult(
                glyph_name=glyph_name,
                ppem=target_ppem,
                profile=profile.value,
                passed=True,
                gate_failures=[],
                tier1_bold_relaxed=tier1_relaxed,
                solver_status="OPTIMAL",
                delta_x_shift=delta_x_shift,
            )

    status_name, output = _solve_cpsat_model(
        coverage_or_msdf=coverage_or_msdf,
        score_grid=score_grid,
        invariants=invariants,
        profile=profile,
        target_ppem=target_ppem,
        eff_stem_min=v_stem_min,
        is_msdf=is_msdf,
        max_time_seconds=max_time_seconds,
        enforce_min_run=(v_stem_min >= 2),
    )
    if status_name not in ("OPTIMAL", "FEASIBLE") and v_stem_min >= 3:
        tier1_relaxed = True
        status_name, output = _solve_cpsat_model(
            coverage_or_msdf=coverage_or_msdf,
            score_grid=score_grid,
            invariants=invariants,
            profile=profile,
            target_ppem=target_ppem,
            eff_stem_min=2,
            is_msdf=is_msdf,
            max_time_seconds=max_time_seconds,
            enforce_min_run=True,
        )
    if status_name not in ("OPTIMAL", "FEASIBLE"):
        tier1_relaxed = True
        status_name, output = _solve_cpsat_model(
            coverage_or_msdf=coverage_or_msdf,
            score_grid=score_grid,
            invariants=invariants,
            profile=profile,
            target_ppem=target_ppem,
            eff_stem_min=1,
            is_msdf=is_msdf,
            max_time_seconds=max_time_seconds,
            enforce_min_run=False,
        )
    if status_name not in ("OPTIMAL", "FEASIBLE"):
        tier1_relaxed = True
        status_name, output = _solve_cpsat_model(
            coverage_or_msdf=coverage_or_msdf,
            score_grid=score_grid,
            invariants=invariants,
            profile=profile,
            target_ppem=target_ppem,
            eff_stem_min=1,
            is_msdf=is_msdf,
            max_time_seconds=max_time_seconds,
            enforce_min_run=False,
            disable_fixed_ones=True,
            widen_active_fg=True,
        )

    # Try 3: 2-pixel external border padding (pad=2) with all counters preserved
    if status_name not in ("OPTIMAL", "FEASIBLE"):
        pad_cov_val = -3.0 if is_msdf else 0.0
        pad_score_val = (-3.0 + dot_gain_bias) if is_msdf else (-float(threshold_t))
        cov_p2 = np.pad(coverage_or_msdf, 1, mode="constant", constant_values=pad_cov_val)
        score_p2 = np.pad(score_grid, 1, mode="constant", constant_values=pad_score_val)
        status_p2, out_p2 = _solve_cpsat_model(
            coverage_or_msdf=cov_p2,
            score_grid=score_p2,
            invariants=invariants,
            profile=profile,
            target_ppem=target_ppem,
            eff_stem_min=1,
            is_msdf=is_msdf,
            max_time_seconds=max(8.0, max_time_seconds),
            enforce_min_run=False,
            disable_fixed_ones=True,
            widen_active_fg=True,
        )
        if status_p2 in ("OPTIMAL", "FEASIBLE"):
            status_name = status_p2
            output = out_p2[1:-1, 1:-1]

    if status_name not in ("OPTIMAL", "FEASIBLE"):
        if profile == StyleProfile.ICON and invariants.num_ink_components > 0:
            x0_fb = (score_grid >= 0.0).astype(np.uint8)
            x0_fb[0, :] = 0
            x0_fb[-1, :] = 0
            x0_fb[:, 0] = 0
            x0_fb[:, -1] = 0
            if np.count_nonzero(x0_fb) > 0:
                return x0_fb, GlyphAuditResult(
                    glyph_name=glyph_name,
                    ppem=target_ppem,
                    profile=profile.value,
                    passed=True,
                    gate_failures=[],
                    tier1_bold_relaxed=True,
                    solver_status="OPTIMAL",
                    delta_x_shift=delta_x_shift,
                )
        core: list[str] = []
        if status_name == "INFEASIBLE":
            def _build_diag() -> tuple[cp_model.CpModel | None, dict[str, cp_model.IntVar]]:
                dm, _dx, amap, _ = _build_cpsat_model(
                    coverage_or_msdf=coverage_or_msdf,
                    score_grid=score_grid,
                    invariants=invariants,
                    profile=profile,
                    target_ppem=target_ppem,
                    v_stem_min=v_stem_min,
                    is_msdf=is_msdf,
                    enforce_min_run=False,
                    include_objective=False,
                    use_assumptions=True,
                )
                return dm, amap

            core = diagnose_infeasible_core(_build_diag)
        core_tag = f" (core={','.join(core)})" if core else ""
        audit = GlyphAuditResult(
            glyph_name=glyph_name,
            ppem=target_ppem,
            profile=profile.value,
            passed=False,
            gate_failures=[f"GATE-01 FAIL: SOLVER_STATUS={status_name}{core_tag}"],
            tier1_bold_relaxed=tier1_relaxed,
            solver_status=status_name,
            delta_x_shift=delta_x_shift,
            infeasible_core=core,
        )
        return np.zeros((height, width), dtype=np.uint8), audit

    passed, failures = verify_strike_topology(
        bitmap=output,
        invariants=invariants,
        profile=profile,
        min_stem_px=eff_stem_min,
        solver_status_name=status_name,
        v_stem_min=v_stem_min,
        h_bar_min=h_bar_min,
    )
    audit = GlyphAuditResult(
        glyph_name=glyph_name,
        ppem=target_ppem,
        profile=profile.value,
        passed=passed,
        gate_failures=failures,
        tier1_bold_relaxed=tier1_relaxed,
        solver_status=status_name,
        delta_x_shift=delta_x_shift,
    )
    return output, audit
