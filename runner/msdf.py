"""
Analytical Multi-Channel Signed Distance Field (MSDF) Engine (SPEC-EPD-FONT-OPT-002).

Implements Chlumsky (2015) edge-colored 3-channel signed distance fields from
normalized cubic/line pathops.Path contours without external binary dependencies.
Preserves acute vertices via median(R, G, B) while supplying exact Euclidean
distance weights D[r, c] to the OR-Tools CP-SAT quantizer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pathops
import skia


@dataclass(frozen=True)
class ColoredSegment:
    p0: tuple[float, float]
    p1: tuple[float, float]
    r_on: bool
    g_on: bool
    b_on: bool


def _subdivide_cubic(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    tol: float = 0.05,
    depth: int = 0,
) -> list[tuple[float, float]]:
    """Adaptively subdivide cubic Bezier into polyline points within `tol` pixels."""
    if depth >= 6:
        return [p3]
    # Flatness check: max distance of control points from chord p0->p3
    dx = p3[0] - p0[0]
    dy = p3[1] - p0[1]
    chord_sq = dx * dx + dy * dy
    if chord_sq < 1e-9:
        d1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        d2 = math.hypot(p2[0] - p0[0], p2[1] - p0[1])
        err = max(d1, d2)
    else:
        inv_len = 1.0 / math.sqrt(chord_sq)
        err1 = abs((p1[0] - p0[0]) * dy - (p1[1] - p0[1]) * dx) * inv_len
        err2 = abs((p2[0] - p0[0]) * dy - (p2[1] - p0[1]) * dx) * inv_len
        err = max(err1, err2)
    if err <= tol:
        return [p3]

    # De Casteljau split at t = 0.5
    m01 = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    m12 = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
    m23 = (0.5 * (p2[0] + p3[0]), 0.5 * (p2[1] + p3[1]))
    q01 = (0.5 * (m01[0] + m12[0]), 0.5 * (m01[1] + m12[1]))
    q12 = (0.5 * (m12[0] + m23[0]), 0.5 * (m12[1] + m23[1]))
    mid = (0.5 * (q01[0] + q12[0]), 0.5 * (q01[1] + q12[1]))
    return _subdivide_cubic(p0, m01, q01, mid, tol, depth + 1) + _subdivide_cubic(
        mid, q12, m23, p3, tol, depth + 1
    )


def pathops_to_polygons(sk_path: pathops.Path, tol: float = 0.5) -> list[list[tuple[float, float]]]:
    """Flatten a pathops.Path into closed polygons with max chord error `tol`."""
    polygons: list[list[tuple[float, float]]] = []
    cur_poly: list[tuple[float, float]] = []
    cur_pt = (0.0, 0.0)
    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            if cur_poly:
                polygons.append(cur_poly)
            cur_pt = (float(pts[0][0]), float(pts[0][1]))
            cur_poly = [cur_pt]
        elif verb == pathops.PathVerb.LINE:
            cur_pt = (float(pts[0][0]), float(pts[0][1]))
            cur_poly.append(cur_pt)
        elif verb == pathops.PathVerb.QUAD:
            c1 = (float(pts[0][0]), float(pts[0][1]))
            p1 = (float(pts[1][0]), float(pts[1][1]))
            cp1 = (cur_pt[0] + (2.0 / 3.0) * (c1[0] - cur_pt[0]), cur_pt[1] + (2.0 / 3.0) * (c1[1] - cur_pt[1]))
            cp2 = (p1[0] + (2.0 / 3.0) * (c1[0] - p1[0]), p1[1] + (2.0 / 3.0) * (c1[1] - p1[1]))
            cur_poly.extend(_subdivide_cubic(cur_pt, cp1, cp2, p1, tol=tol))
            cur_pt = p1
        elif verb == pathops.PathVerb.CUBIC:
            c1 = (float(pts[0][0]), float(pts[0][1]))
            c2 = (float(pts[1][0]), float(pts[1][1]))
            p1 = (float(pts[2][0]), float(pts[2][1]))
            cur_poly.extend(_subdivide_cubic(cur_pt, c1, c2, p1, tol=tol))
            cur_pt = p1
        elif verb == pathops.PathVerb.CLOSE and cur_poly:
            polygons.append(cur_poly)
            cur_poly = []
    if cur_poly:
        polygons.append(cur_poly)
    return polygons


def _extract_colored_segments(
    sk_path: pathops.Path,
    scale: float,
    ox: float,
    oy: float,
    angle_threshold_rad: float = math.radians(3.0),
) -> list[ColoredSegment]:
    """
    Extract pixel-space segments from `sk_path` and assign Chlumsky RGB edge colors
    across sharp corners so adjacent chains share at most 1 channel.
    """
    # Palette of (R, G, B) secondary colors: Cyan, Magenta, Yellow
    palette = [
        (False, True, True),
        (True, False, True),
        (True, True, False),
    ]
    sin_thresh = math.sin(angle_threshold_rad)

    contours: list[list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]]] = []
    cur_edges: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]] = []
    cur_pt = (0.0, 0.0)
    start_pt = (0.0, 0.0)

    def xform(pt: tuple[float, float]) -> tuple[float, float]:
        return (pt[0] * scale + ox, pt[1] * scale + oy)

    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            if cur_edges:
                contours.append(cur_edges)
                cur_edges = []
            cur_pt = xform(pts[0])
            start_pt = cur_pt
        elif verb == pathops.PathVerb.LINE:
            p1 = xform(pts[0])
            if math.hypot(p1[0] - cur_pt[0], p1[1] - cur_pt[1]) > 1e-6:
                d = (p1[0] - cur_pt[0], p1[1] - cur_pt[1])
                cur_edges.append((cur_pt, p1, d, d))
                cur_pt = p1
        elif verb == pathops.PathVerb.QUAD:
            c1 = xform(pts[0])
            p1 = xform(pts[1])
            # Convert quad to cubic
            cp1 = (cur_pt[0] + (2.0 / 3.0) * (c1[0] - cur_pt[0]), cur_pt[1] + (2.0 / 3.0) * (c1[1] - cur_pt[1]))
            cp2 = (p1[0] + (2.0 / 3.0) * (c1[0] - p1[0]), p1[1] + (2.0 / 3.0) * (c1[1] - p1[1]))
            sub = _subdivide_cubic(cur_pt, cp1, cp2, p1)
            t_in = (cp1[0] - cur_pt[0], cp1[1] - cur_pt[1])
            t_out = (p1[0] - cp2[0], p1[1] - cp2[1])
            prev = cur_pt
            for idx_s, nxt in enumerate(sub):
                if math.hypot(nxt[0] - prev[0], nxt[1] - prev[1]) > 1e-6:
                    d0 = t_in if idx_s == 0 else (nxt[0] - prev[0], nxt[1] - prev[1])
                    d1 = t_out if idx_s == len(sub) - 1 else (nxt[0] - prev[0], nxt[1] - prev[1])
                    cur_edges.append((prev, nxt, d0, d1))
                    prev = nxt
            cur_pt = p1
        elif verb == pathops.PathVerb.CUBIC:
            c1 = xform(pts[0])
            c2 = xform(pts[1])
            p1 = xform(pts[2])
            sub = _subdivide_cubic(cur_pt, c1, c2, p1)
            t_in = (c1[0] - cur_pt[0], c1[1] - cur_pt[1])
            t_out = (p1[0] - c2[0], p1[1] - c2[1])
            prev = cur_pt
            for idx_s, nxt in enumerate(sub):
                if math.hypot(nxt[0] - prev[0], nxt[1] - prev[1]) > 1e-6:
                    d0 = t_in if idx_s == 0 else (nxt[0] - prev[0], nxt[1] - prev[1])
                    d1 = t_out if idx_s == len(sub) - 1 else (nxt[0] - prev[0], nxt[1] - prev[1])
                    cur_edges.append((prev, nxt, d0, d1))
                    prev = nxt
            cur_pt = p1
        elif verb == pathops.PathVerb.CLOSE:
            if math.hypot(start_pt[0] - cur_pt[0], start_pt[1] - cur_pt[1]) > 1e-6:
                d = (start_pt[0] - cur_pt[0], start_pt[1] - cur_pt[1])
                cur_edges.append((cur_pt, start_pt, d, d))
            if cur_edges:
                contours.append(cur_edges)
                cur_edges = []
    if cur_edges:
        contours.append(cur_edges)

    segments: list[ColoredSegment] = []
    for edge_list in contours:
        n = len(edge_list)
        if n == 0:
            continue
        # Identify sharp corners where outgoing tangent of edge[i-1] != incoming tangent of edge[i]
        corners: list[int] = []
        for i in range(n):
            t_prev = edge_list[(i - 1) % n][3]
            t_curr = edge_list[i][2]
            lp = math.hypot(t_prev[0], t_prev[1])
            lc = math.hypot(t_curr[0], t_curr[1])
            if lp < 1e-9 or lc < 1e-9:
                corners.append(i)
                continue
            cross = abs(t_prev[0] * t_curr[1] - t_prev[1] * t_curr[0]) / (lp * lc)
            dot = (t_prev[0] * t_curr[0] + t_prev[1] * t_curr[1]) / (lp * lc)
            if cross > sin_thresh or dot < 0.0:
                corners.append(i)

        if not corners:
            # Smooth closed loop: all channels active
            for p0, p1, _, _ in edge_list:
                segments.append(ColoredSegment(p0, p1, True, True, True))
        else:
            # Assign cycling palette colors between corners
            num_c = len(corners)
            for c_idx, start_i in enumerate(corners):
                end_i = corners[(c_idx + 1) % num_c]
                col = palette[c_idx % 3]
                if c_idx == num_c - 1 and c_idx % 3 == 0 and num_c > 1:
                    col = palette[1]
                idx = start_i
                while True:
                    p0, p1, _, _ = edge_list[idx]
                    segments.append(ColoredSegment(p0, p1, col[0], col[1], col[2]))
                    idx = (idx + 1) % n
                    if idx == end_i:
                        break
    return segments


def compute_msdf_scalar_field(
    sk_path: pathops.Path,
    ppem: int,
    upm: int = 1000,
    pad_px: int = 1,
) -> tuple[np.ndarray, int, int]:
    """
    Compute a 1-px padded floating-point MSDF scalar field D[r, c] = median(R, G, B)
    in pixel units (positive inside ink, negative outside).
    Returns (D_field, ofs_x_px, ofs_y_px) where ofs_x_px/ofs_y_px are the grid's
    bottom-left bearing relative to UFO origin (0, 0) excluding the 1-px pad.
    """
    bounds = sk_path.bounds
    if bounds is None:
        return np.full((1 + 2 * pad_px, 1 + 2 * pad_px), -10.0, dtype=np.float32), 0, 0

    scale = float(ppem) / float(upm)
    min_x_px = math.floor(bounds[0] * scale)
    min_y_px = math.floor(bounds[1] * scale)
    max_x_px = math.ceil(bounds[2] * scale)
    max_y_px = math.ceil(bounds[3] * scale)

    inner_w = max(1, max_x_px - min_x_px)
    inner_h = max(1, max_y_px - min_y_px)
    width = inner_w + 2 * pad_px
    height = inner_h + 2 * pad_px

    # Pixel center coordinates in UFO-scaled pixel space (Y-up)
    xs = min_x_px + (np.arange(width, dtype=np.float32) + 0.5 - pad_px)
    ys = max_y_px - (np.arange(height, dtype=np.float32) + 0.5 - pad_px)
    gx, gy = np.meshgrid(xs, ys)  # shape (height, width)

    # Exact interior sign via skia 4x4 supersampled center or 1x exact fill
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

    surface = skia.Surface(width, height)
    canvas = surface.getCanvas()
    canvas.clear(skia.ColorWHITE)
    paint = skia.Paint(Color=skia.ColorBLACK, AntiAlias=False, Style=skia.Paint.kFill_Style)
    canvas.translate(float(pad_px - min_x_px), float(pad_px + max_y_px))
    canvas.scale(1.0, -1.0)
    canvas.drawPath(sp, paint)
    arr = surface.makeImageSnapshot().toarray()
    lum = arr[:, :, 0] if arr.ndim == 3 else arr
    inside = lum < 128
    sign = np.where(inside, 1.0, -1.0).astype(np.float32)

    segments = _extract_colored_segments(sk_path, scale=scale, ox=0.0, oy=0.0)
    if not segments:
        return np.full((height, width), -10.0, dtype=np.float32), min_x_px, min_y_px

    p0 = np.array([s.p0 for s in segments], dtype=np.float32)  # (S, 2)
    p1 = np.array([s.p1 for s in segments], dtype=np.float32)  # (S, 2)
    ch_mask = np.array([[s.r_on, s.g_on, s.b_on] for s in segments], dtype=bool)  # (S, 3)

    # Vectorized point-to-segment distance across all pixels (H*W, S)
    px_flat = gx.reshape(-1, 1)  # (N, 1)
    py_flat = gy.reshape(-1, 1)  # (N, 1)
    vx = p1[:, 0] - p0[:, 0]  # (S,)
    vy = p1[:, 1] - p0[:, 1]  # (S,)
    len_sq = np.maximum(vx * vx + vy * vy, 1e-12)  # (S,)

    t = ((px_flat - p0[:, 0]) * vx + (py_flat - p0[:, 1]) * vy) / len_sq
    t = np.clip(t, 0.0, 1.0)
    proj_x = p0[:, 0] + t * vx
    proj_y = p0[:, 1] + t * vy
    dist_all = np.hypot(px_flat - proj_x, py_flat - proj_y)  # (N, S)

    channels = np.empty((height * width, 3), dtype=np.float32)
    for c_idx in range(3):
        mask = ch_mask[:, c_idx]
        if np.any(mask):
            d_min = np.min(dist_all[:, mask], axis=1)
        else:
            d_min = np.min(dist_all, axis=1)
        channels[:, c_idx] = d_min

    rgb = channels.reshape(height, width, 3) * sign[:, :, None]
    d_median = np.median(rgb, axis=2).astype(np.float32)
    return d_median, min_x_px, min_y_px
