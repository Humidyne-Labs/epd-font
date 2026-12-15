"""Generalized Parallel Hybrid SDF + Dual-Bin CP-SAT Font Extraction Engine."""

from __future__ import annotations

import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import skia
import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from ortools.sat.python import cp_model
from PIL import Image, ImageDraw
from scipy.ndimage import (
    binary_dilation,
    distance_transform_edt,
    label,
    map_coordinates,
    maximum_filter,
)
from scipy.spatial import ConvexHull, QhullError

from runner.epd_audit import (
    BASELINE_SITTING_CHARS,
    DESCENDER_CHARS,
    FLOATING_CENTERED_CHARS,
    PROFILE_B_DENSE_MICRO_CHARS,
    PROFILE_B_MICRO_CHARS,
    CounterBox,
    HoleSpec,
    MatrixFitStats,
    PlugPixel,
    StrikeGlyph,
    audit_bitmap,
    audit_recognition,
    connected_components,
    decompose_ink_boxes,
)
from runner.ufo_utils import SkiaPathPen, build_unicode_index

_WORKER_ALIGNER: HighResDonorAligner | None = None


def _compute_aperture_mask(
    hi_mask: np.ndarray,
    inner_labels: np.ndarray,
    bin_h: int,
    bin_w: int,
    ss: int,
    best_cov: np.ndarray,
) -> np.ndarray:
    """Detect major open concave bays (convex_hull & ~mask) to protect apertures from filling."""
    pts = np.argwhere(hi_mask)
    if len(pts) < 3:
        return np.zeros((bin_h, bin_w), dtype=bool)
    try:
        hull = ConvexHull(pts)
    except QhullError:
        return np.zeros((bin_h, bin_w), dtype=bool)

    hi_h, hi_w = hi_mask.shape
    hull_img = Image.new("L", (hi_w, hi_h), 0)
    poly = [(float(pts[v, 1]), float(pts[v, 0])) for v in hull.vertices]
    ImageDraw.Draw(hull_img).polygon(poly, fill=1)
    hull_mask = np.asarray(hull_img, dtype=bool)

    open_bays = hull_mask & ~hi_mask & (inner_labels < 2)
    bay_labels, bay_cnt = label(open_bays, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    keep_bays = np.zeros_like(open_bays)
    min_bay_area = max(32, 2 * ss * ss)
    for bid in range(1, int(bay_cnt) + 1):
        comp = bay_labels == bid
        if int(np.sum(comp)) >= min_bay_area:
            keep_bays |= comp

    bay_cov = keep_bays.reshape(bin_h, ss, bin_w, ss).mean(axis=(1, 3))
    return (bay_cov > 0.65) & (best_cov <= 0.08)


class HighResDonorAligner:
    """Renders decoupled high-res SDFs and optimizes horizontal (sx, tx) per strike."""

    def __init__(self, repo_root: Path, donor_ufo_paths: tuple[Path, ...] | None = None) -> None:
        self._sources: list[tuple[str, ufoLib2.Font, dict[int, str]]] = []
        if donor_ufo_paths is not None:
            for path in donor_ufo_paths:
                if path.exists():
                    ufo = ufoLib2.Font.open(path)
                    self._sources.append((str(path), ufo, build_unicode_index(ufo)))
        else:
            for rel in (
                "masters/sans/EPDSans-Upright-Default.ufoz",
                "masters/symbols/Symbols-Regular.ufoz",
                "masters/terminus/ter-u16n.ufoz",
                "masters/sans/EPDSans-Upright-Default.ufo",
                "masters/symbols/Symbols-Regular.ufo",
                "masters/terminus/ter-u16n.ufo",
            ):
                path = repo_root / rel
                if path.exists() and not any(r.replace(".ufoz", ".ufo") == rel.replace(".ufoz", ".ufo") for r, _, _ in self._sources):
                    ufo = ufoLib2.Font.open(path)
                    self._sources.append((rel, ufo, build_unicode_index(ufo)))
        if not self._sources:
            raise FileNotFoundError(f"No donor UFO masters found under {repo_root / 'masters'}")

    def _find_glyph(self, ch: str) -> tuple[str, ufoLib2.Font, str]:
        cp = ord(ch)
        candidates = [cp]
        if cp == 0x03A9:
            candidates.append(0x2126)
        elif cp == 0x00B5:
            candidates.append(0x03BC)
        for rel, ufo, idx in self._sources:
            for cand in candidates:
                if cand in idx:
                    return rel, ufo, idx[cand]
        raise KeyError(f"Codepoint U+{cp:04X} ({ch!r}) missing from all donor UFOs")

    def prepare(
        self,
        ch: str,
        cap_px: int,
        bold: bool = False,
        italic: bool = False,
        headroom_px: int = 0,
    ) -> tuple[int, int, np.ndarray, list[HoleSpec], int, np.ndarray, bool, MatrixFitStats, int, int]:
        """Return (bin_w, bin_h, best_cov, hole_specs, expected_fg, aperture_mask, is_symmetric, fit_stats, upright_w, ofs_x)."""
        ss = 8 if cap_px < 20 else 4
        hi_cap = cap_px * ss
        desc_px = max(2, round(cap_px * 0.25))
        bin_h = cap_px + desc_px + headroom_px
        hi_h = bin_h * ss
        y_top_anchor = headroom_px * ss
        cap_bottom = y_top_anchor + hi_cap - 1

        if ch in (" ", "\u00a0"):
            bin_w = max(2, round(cap_px * (0.42 if bold else 0.34)))
            return (
                bin_w,
                bin_h,
                np.zeros((bin_h, bin_w), dtype=np.float32),
                [],
                0,
                np.zeros((bin_h, bin_w), dtype=bool),
                True,
                MatrixFitStats(1.0, 0.0, 0.0, 0.0, 0.0, 1.0),
                bin_w,
                0,
            )

        shear_tan = math.tan(math.radians(12.0)) if italic else 0.0
        extra_shear_w = float(hi_cap) * shear_tan

        rel, ufo, gname = self._find_glyph(ch)
        cap_h = float(ufo.info.capHeight or 711.0)
        glyph = ufo[gname]
        rec = DecomposingRecordingPen(ufo)
        glyph.draw(rec)
        spen = SkiaPathPen()
        rec.replay(spen)
        sk_path = spen.path
        bounds = sk_path.getBounds()

        if "0" <= ch <= "9":
            bin_w = round(cap_px * (2.0 / 3.0))
            if bin_w % 2 == 1 and not bold:
                bin_w = max(4, bin_w - 1)
        else:
            raw_w = float(bounds.width()) * (float(cap_px) / cap_h)
            min_w = 2 if cap_px < 20 else max(4, round(cap_px * 0.18))
            max_w = math.ceil(1.4 * cap_px)
            bin_w = max(min_w, min(max_w, round(raw_w)))

        if bold:
            bin_w += 1 if cap_px < 20 else max(2, round(cap_px * 0.06))
        upright_w = bin_w
        ofs_x = 0
        if italic:
            bin_w += math.ceil(cap_px * shear_tan) + (1 if cap_px < 20 else 2)
            ofs_x = 0

        scale_y = float(hi_cap) / cap_h
        ty = float(cap_bottom + 1)
        is_symbol_ufo = "Symbols-Regular" in rel
        y_top_px = ty - float(bounds.bottom()) * scale_y
        y_bot_px = ty - float(bounds.top()) * scale_y

        if is_symbol_ufo or y_top_px < 0.0 or y_bot_px > float(hi_h) - 1.0:
            if ch in DESCENDER_CHARS:
                box_h = float(hi_h - y_top_anchor) * 0.94
                scale_y = min(scale_y, box_h / max(float(bounds.height()), 1.0))
                ty = float(hi_h - 2) + float(bounds.top()) * scale_y
            elif ch in FLOATING_CENTERED_CHARS:
                box_h = float(hi_cap) * 0.88
                scale_y = min(scale_y, box_h / max(float(bounds.height()), 1.0))
                ty = (float(y_top_anchor) + float(hi_cap) * 0.5) + (
                    float(bounds.top()) + float(bounds.bottom())
                ) * 0.5 * scale_y
            else:
                avail_cap_h = float(y_top_anchor + hi_cap) if headroom_px > 0 else float(hi_cap)
                box_h = avail_cap_h * 0.96
                scale_y = min(scale_y, box_h / max(float(bounds.height()), 1.0))
                ty = float(cap_bottom) + float(bounds.top()) * scale_y
            if ty - float(bounds.bottom()) * scale_y < 1.0:
                ty = float(bounds.bottom()) * scale_y + 1.0

        pad_px = max(2, round(cap_px * 0.12))

        def _rasterize_for_width(target_bin_w: int) -> tuple[int, int, np.ndarray]:
            cur_work_w = target_bin_w + 2 * pad_px
            cur_hi_w = cur_work_w * ss
            avail_w = max(4.0, float(target_bin_w * ss) * 0.94 - extra_shear_w)
            cur_scale_x = min(scale_y, avail_w / max(float(bounds.width()), 1.0))
            cur_tx = (
                (float(cur_hi_w) - float(bounds.width()) * cur_scale_x) * 0.5
                - float(bounds.left()) * cur_scale_x
            )

            surface = skia.Surface(cur_hi_w, hi_h)
            canvas = surface.getCanvas()
            canvas.clear(skia.ColorWHITE)

            matrix = skia.Matrix()
            matrix.setTranslate(cur_tx, ty)
            matrix.preScale(cur_scale_x, -scale_y)
            if italic:
                matrix.postSkew(-shear_tan, 0.0, float(cur_hi_w) * 0.5, ty)
            transformed = skia.Path()
            sk_path.transform(matrix, transformed)

            if italic:
                tb = transformed.getBounds()
                if tb.width() > 0.0:
                    dx = (float(cur_hi_w) - tb.width()) * 0.5 - tb.left()
                    if abs(dx) > 0.25:
                        transformed.offset(dx, 0.0)
                        tb = transformed.getBounds()
                    if tb.left() < 2.0 or tb.right() > float(cur_hi_w) - 2.0:
                        shrink = min(1.0, (float(cur_hi_w) - 4.0) / max(tb.width(), 1.0))
                        if shrink < 0.999:
                            m2 = skia.Matrix()
                            m2.setTranslate(float(cur_hi_w) * 0.5, ty)
                            m2.preScale(shrink, 1.0)
                            m2.preTranslate(-(tb.left() + tb.right()) * 0.5, -ty)
                            shrunk = skia.Path()
                            transformed.transform(m2, shrunk)
                            transformed = shrunk

            paint = skia.Paint(Color=skia.ColorBLACK, AntiAlias=False, Style=skia.Paint.kFill_Style)
            canvas.drawPath(transformed, paint)
            return cur_work_w, cur_hi_w, surface.toarray()[:, :, 0] < 128

        work_w, hi_w, mask = _rasterize_for_width(bin_w)
        if not np.any(mask):
            return (
                bin_w,
                bin_h,
                np.zeros((bin_h, bin_w), dtype=np.float32),
                [],
                0,
                np.zeros((bin_h, bin_w), dtype=bool),
                True,
                MatrixFitStats(1.0, 0.0, 0.0, 0.0, 0.0, 1.0),
                upright_w,
                ofs_x,
            )

        # Horizontal symmetry check (disabled for italic)
        if italic:
            is_symmetric = False
        else:
            ys_m, xs_m = np.where(mask)
            crop = mask[int(ys_m.min()):int(ys_m.max()) + 1, int(xs_m.min()):int(xs_m.max()) + 1]
            crop_flip = np.fliplr(crop)
            sym_iou = int(np.sum(crop & crop_flip)) / max(1, int(np.sum(crop | crop_flip)))
            is_symmetric = sym_iou >= 0.92

        # Snap symmetric odd-width < 20 px normal upright glyphs to even bin_w
        if cap_px < 20 and not bold and not italic and is_symmetric and bin_w % 2 == 1 and bin_w > 2:
            bin_w -= 1
            upright_w = bin_w
            work_w, hi_w, mask = _rasterize_for_width(bin_w)

        # Compute expected foreground component count from the un-dilated donor mask (8-conn, ignore shear specks)
        fg_lbl, fg_raw = label(mask, structure=np.ones((3, 3), dtype=int))
        min_fg_area = max(4, ss // 2)
        fg_valid = sum(1 for cid in range(1, int(fg_raw) + 1) if int(np.sum(fg_lbl == cid)) >= min_fg_area)
        expected_fg = max(1, fg_valid)

        # High-res Euclidean SDF & monotonic micro vs. display stroke calibration
        dist_in = distance_transform_edt(mask)
        dist_out = distance_transform_edt(~mask)
        sdf = dist_in - dist_out

        is_micro_block = ch in PROFILE_B_MICRO_CHARS
        if cap_px < 20:
            t_native_hi = 2.0 * float(np.percentile(dist_in[mask], 75))
            micro_norm = {12: 1.975, 16: 1.95}
            micro_bold = {12: 2.50, 16: 2.90}
            if is_micro_block:
                target_px = 1.25 if bold else 1.05
            else:
                target_px = (
                    micro_bold.get(cap_px, 2.50 * (float(cap_px) / 12.0))
                    if bold
                    else micro_norm.get(cap_px, 1.975 * (float(cap_px) / 12.0))
                )
            min_d = (-3.6 if bold else -1.6) * (float(ss) / 8.0)
            max_d = 2.0 * (float(ss) / 8.0)
            delta_hi = float(np.clip((t_native_hi - target_px * ss) * 0.5, min_d, max_d))
        else:
            ridge = mask & (dist_in >= maximum_filter(dist_in, size=3))
            t_native_hi = (
                2.0 * float(np.median(dist_in[ridge]))
                if np.any(ridge)
                else 2.0 * float(np.percentile(dist_in[mask], 75))
            )
            disp_norm = {20: 3.10, 24: 3.15, 32: 4.00, 40: 5.00}
            disp_bold = {20: 3.60, 24: 4.20, 32: 5.60, 40: 7.00}
            if is_micro_block:
                target_px = max(1.0, round(float(cap_px) * 0.06, 2))
            else:
                target_px = (
                    disp_bold.get(cap_px, 0.175 * float(cap_px))
                    if bold
                    else disp_norm.get(cap_px, 0.125 * float(cap_px))
                )
            lim = 2.5 * float(ss) / 3.0
            raw_delta = (t_native_hi - target_px * ss) * 0.5
            if raw_delta > 0.0 and t_native_hi <= target_px * ss * 1.05:
                raw_delta = 0.0
            delta_hi = float(np.clip(raw_delta, -lim, lim))

        if expected_fg >= 2 and delta_hi < 0.0:
            for cand_delta in (delta_hi, delta_hi * 0.5, 0.0, 0.25 * ss):
                cand_mask = sdf > cand_delta
                cand_cov = cand_mask.reshape(bin_h, ss, work_w, ss).mean(axis=(1, 3))
                _, test_fg_hi = label(cand_mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                _, test_fg_lo = label(cand_cov >= 0.45, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                if int(test_fg_hi) >= expected_fg and int(test_fg_lo) >= expected_fg:
                    delta_hi = cand_delta
                    break
        elif bold and delta_hi < 0.0:
            _, u_bg_cnt = label(np.pad(~mask, 1, constant_values=True), structure=np.ones((3, 3), dtype=int))
            u_holes = max(0, int(u_bg_cnt) - 1)
            if u_holes > 0:
                for cand_delta in (delta_hi, delta_hi * 0.5, delta_hi * 0.25, 0.0):
                    cand_mask = sdf > cand_delta
                    cand_cov = cand_mask.reshape(bin_h, ss, work_w, ss).mean(axis=(1, 3))
                    _, c_bg_lo = label(np.pad(cand_cov < 0.45, 1, constant_values=True), structure=np.ones((3, 3), dtype=int))
                    if max(0, int(c_bg_lo) - 1) >= u_holes:
                        delta_hi = cand_delta
                        break

        # Horizontal affine matrix optimization (sx, tx) with locked baseline & symmetry
        yy_base, xx_base = np.mgrid[0:hi_h, 0:hi_w].astype(np.float32)
        cx_hi = hi_w * 0.5
        tx_candidates: tuple[float, ...] = (0.0,) if is_symmetric else (-0.40, -0.20, 0.0, 0.20, 0.40)

        best_score = -1e9
        best_cov = np.zeros((bin_h, work_w), dtype=np.float32)
        best_hi_mask = mask
        best_params = (1.0, 0.0, 0.0)
        best_crisp = 0.0

        for sx in (0.96, 1.00, 1.04):
            for tx_t in tx_candidates:
                src_y = yy_base
                src_x = cx_hi + (xx_base - cx_hi - (tx_t * ss)) / sx
                sdf_warped = map_coordinates(sdf, [src_y, src_x], order=1, mode="constant", cval=-10.0)
                cal_mask = sdf_warped > delta_hi
                cov = cal_mask.reshape(bin_h, ss, work_w, ss).mean(axis=(1, 3)).astype(np.float32)
                crisp = float(np.mean((2.0 * cov - 1.0) ** 2))
                reg = 0.03 * (tx_t**2 + 10.0 * (sx - 1.0) ** 2)
                score = crisp - reg
                if score > best_score:
                    best_score = score
                    best_cov = cov
                    best_hi_mask = cal_mask
                    best_params = (sx, tx_t, 0.0)
                    best_crisp = crisp

        undilated_x = cx_hi + (xx_base - cx_hi - (best_params[1] * ss)) / best_params[0]
        undilated_hi = map_coordinates(sdf, [yy_base, undilated_x], order=1, mode="constant", cval=-10.0) > 0.0

        # Scoped vertical baseline floor lock for BASELINE_SITTING_CHARS
        if ch in BASELINE_SITTING_CHARS and np.any(best_hi_mask):
            ys_ink = np.where(best_hi_mask)[0]
            y_min, y_max = int(ys_ink.min()), int(ys_ink.max())
            span = y_max - y_min
            has_diacritic = ord(ch) >= 0x0080
            top_limit = 0 if (headroom_px > 0 and has_diacritic) else y_top_anchor
            target_span = cap_bottom - top_limit
            if span > target_span or (y_max != cap_bottom and y_min + (cap_bottom - y_max) < top_limit):
                src_y_fit = y_min + ((yy_base - top_limit) / float(max(1, target_span))) * float(span)
                fitted = map_coordinates(
                    best_hi_mask.astype(np.float32),
                    [src_y_fit, xx_base],
                    order=1,
                    mode="constant",
                    cval=0.0,
                )
                best_hi_mask = fitted >= 0.5
                fitted_u = map_coordinates(
                    undilated_hi.astype(np.float32),
                    [src_y_fit, xx_base],
                    order=1,
                    mode="constant",
                    cval=0.0,
                )
                undilated_hi = fitted_u >= 0.5
            elif y_max != cap_bottom:
                shift_y = cap_bottom - y_max
                shifted = np.zeros_like(best_hi_mask)
                shifted_u = np.zeros_like(undilated_hi)
                if shift_y > 0:
                    shifted[shift_y:, :] = best_hi_mask[:-shift_y, :]
                    shifted_u[shift_y:, :] = undilated_hi[:-shift_y, :]
                else:
                    shifted[:hi_h + shift_y, :] = best_hi_mask[-shift_y:, :]
                    shifted_u[:hi_h + shift_y, :] = undilated_hi[-shift_y:, :]
                best_hi_mask = shifted
                undilated_hi = shifted_u
            best_hi_mask[cap_bottom + 1:, :] = False
            undilated_hi[cap_bottom + 1:, :] = False
            if headroom_px == 0 or not has_diacritic:
                best_hi_mask[:y_top_anchor, :] = False
                undilated_hi[:y_top_anchor, :] = False
        elif ch == "Q" and headroom_px > 0 and np.any(best_hi_mask):
            ys_q = np.where(best_hi_mask)[0]
            yq_min, yq_max = int(ys_q.min()), int(ys_q.max())
            if yq_min < y_top_anchor:
                shift_q = min(y_top_anchor - yq_min, (hi_h - 1) - yq_max)
                if shift_q > 0:
                    sh_m = np.zeros_like(best_hi_mask)
                    sh_u = np.zeros_like(undilated_hi)
                    sh_m[shift_q:, :] = best_hi_mask[:-shift_q, :]
                    sh_u[shift_q:, :] = undilated_hi[:-shift_q, :]
                    best_hi_mask = sh_m
                    undilated_hi = sh_u
                best_hi_mask[:y_top_anchor, :] = False
                undilated_hi[:y_top_anchor, :] = False

        cov_full = best_hi_mask.reshape(bin_h, ss, work_w, ss).mean(axis=(1, 3)).astype(np.float32)
        active_cols = np.where(np.any(cov_full >= 0.05, axis=0))[0]
        if active_cols.size > 0:
            c_lo = int(active_cols[0])
            c_hi = int(active_cols[-1])
            if is_symmetric:
                trim = min(c_lo, work_w - 1 - c_hi)
                c_lo = trim
                c_hi = work_w - 1 - trim
            best_hi_mask = best_hi_mask[:, c_lo * ss : (c_hi + 1) * ss]
            undilated_hi = undilated_hi[:, c_lo * ss : (c_hi + 1) * ss]
            best_cov = cov_full[:, c_lo : c_hi + 1]
            bin_w = c_hi - c_lo + 1
            if "0" <= ch <= "9":
                upright_w = max(upright_w, bin_w)
            else:
                upright_w = bin_w
        else:
            best_cov = cov_full[:, pad_px : pad_px + bin_w]
            best_hi_mask = best_hi_mask[:, pad_px * ss : (pad_px + bin_w) * ss]
            undilated_hi = undilated_hi[:, pad_px * ss : (pad_px + bin_w) * ss]

        padded_bg = np.pad(~best_hi_mask, 1, constant_values=True)
        bg_labels, bg_cnt = label(padded_bg, structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
        inner_labels = bg_labels[1:-1, 1:-1]
        hole_candidates: list[tuple[int, int, float, float, int]] = []
        for hid in range(2, int(bg_cnt) + 1):
            ys, xs = np.where(inner_labels == hid)
            area = len(ys)
            if area >= max(8, (ss * ss) // 2):
                hole_h_px = max(2, round(float(ys.max() - ys.min() + 1) / ss))
                hole_candidates.append((area, hid, float(ys.mean()) / ss, float(xs.mean()) / ss, hole_h_px))
        hole_candidates.sort(reverse=True)

        hole_specs: list[HoleSpec] = []
        top_holes = hole_candidates[:2]
        for _, hid, hy, hx, hole_h_px in top_holes:
            hi_hole = inner_labels == hid
            hole_cov = hi_hole.reshape(bin_h, ss, bin_w, ss).mean(axis=(1, 3))
            hole_mask = hole_cov > 0.05
            target_h = min(4, max(2, hole_h_px - 1)) if (len(top_holes) == 1 and hole_h_px >= 4) else 2
            hole_specs.append(HoleSpec(hy=hy, hx=hx, mask=hole_mask, target_h=target_h))

        undilated_cov = undilated_hi.reshape(bin_h, ss, bin_w, ss).mean(axis=(1, 3)).astype(np.float32)
        u_bg_labels, _ = label(np.pad(~undilated_hi, 1, constant_values=True), structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
        u_inner = u_bg_labels[1:-1, 1:-1]
        aperture_mask = _compute_aperture_mask(undilated_hi, u_inner, bin_h, bin_w, ss, undilated_cov)

        fit = MatrixFitStats(
            sx=best_params[0],
            tx=best_params[1],
            ty=best_params[2],
            t_native_px=round(t_native_hi / ss, 2),
            delta_px=round(delta_hi / ss, 2),
            crispness=round(best_crisp, 4),
        )
        return bin_w, bin_h, best_cov, hole_specs, expected_fg, aperture_mask, is_symmetric, fit, upright_w, ofs_x


def _solve_micro_cpsat(
    bin_w: int,
    bin_h: int,
    cov: np.ndarray,
    hole_specs: list[HoleSpec],
    expected_fg: int,
    allow_hairline: bool,
    aperture_mask: np.ndarray | None = None,
    is_symmetric: bool = False,
    use_tall_counters: bool = True,
    boundary_mask: np.ndarray | None = None,
    check_hole_specs: list[HoleSpec] | None = None,
    max_cuts: int = 12,
    hard_symmetry: bool = False,
    headroom_px: int = 0,
) -> tuple[np.ndarray, list[CounterBox], list[str], int] | None:
    model = cp_model.CpModel()
    p_vars = [
        [model.new_bool_var(f"p_{y}_{x}") for x in range(bin_w)]
        for y in range(bin_h)
    ]

    if boundary_mask is not None:
        for y in range(bin_h):
            for x in range(bin_w):
                if not boundary_mask[y, x]:
                    model.add(p_vars[y][x] == 0)

    for y in range(bin_h - 1):
        for x in range(bin_w - 1):
            model.add_forbidden_assignments(
                [p_vars[y][x], p_vars[y][x + 1], p_vars[y + 1][x], p_vars[y + 1][x + 1]],
                [(1, 0, 0, 1), (0, 1, 1, 0)],
            )

    for y in range(bin_h):
        for x in range(bin_w):
            nbrs = []
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < bin_h and 0 <= nx < bin_w:
                    nbrs.append(p_vars[ny][nx])
            model.add_bool_or([p_vars[y][x].negated(), *nbrs])

    min_fg = 4 if bin_w >= 4 else 2
    model.add(sum(p_vars[y][x] for y in range(bin_h) for x in range(bin_w)) >= min_fg)

    if not allow_hairline:
        for y in range(1, bin_h - 1):
            for x in range(1, bin_w - 1):
                model.add_forbidden_assignments(
                    [p_vars[y][x], p_vars[y - 1][x], p_vars[y + 1][x], p_vars[y][x - 1], p_vars[y][x + 1]],
                    [(0, 1, 1, 1, 1)],
                )
                if x + 2 < bin_w:
                    model.add_forbidden_assignments(
                        [
                            p_vars[y][x], p_vars[y][x + 1],
                            p_vars[y - 1][x], p_vars[y - 1][x + 1],
                            p_vars[y + 1][x], p_vars[y + 1][x + 1],
                            p_vars[y][x - 1], p_vars[y][x + 2],
                        ],
                        [(0, 0, 1, 1, 1, 1, 1, 1)],
                    )
                if y + 2 < bin_h:
                    model.add_forbidden_assignments(
                        [
                            p_vars[y][x], p_vars[y + 1][x],
                            p_vars[y - 1][x], p_vars[y + 2][x],
                            p_vars[y][x - 1], p_vars[y + 1][x - 1],
                            p_vars[y][x + 1], p_vars[y + 1][x + 1],
                        ],
                        [(0, 0, 1, 1, 1, 1, 1, 1)],
                    )

    core_blocks = [
        [model.new_bool_var(f"cb_{y}_{x}") for x in range(bin_w - 1)]
        for y in range(bin_h - 1)
    ]
    for y in range(bin_h - 1):
        for x in range(bin_w - 1):
            cb = core_blocks[y][x]
            quad = [p_vars[y][x], p_vars[y][x + 1], p_vars[y + 1][x], p_vars[y + 1][x + 1]]
            for pv in quad:
                model.add_implication(cb, pv)
            model.add_bool_or([cb, *(pv.negated() for pv in quad)])

    in_core_vars: list[list[cp_model.IntVar]] = []
    non_core: list[list[cp_model.IntVar]] = []
    if not allow_hairline:
        in_core_vars = [
            [model.new_bool_var(f"ic_{y}_{x}") for x in range(bin_w)]
            for y in range(bin_h)
        ]
        non_core = [
            [model.new_bool_var(f"nc_{y}_{x}") for x in range(bin_w)]
            for y in range(bin_h)
        ]
        for y in range(bin_h):
            for x in range(bin_w):
                covering_cbs: list[cp_model.IntVar] = []
                for cy in (y - 1, y):
                    for cx in (x - 1, x):
                        if 0 <= cy < bin_h - 1 and 0 <= cx < bin_w - 1:
                            covering_cbs.append(core_blocks[cy][cx])
                in_core = in_core_vars[y][x]
                model.add_bool_or([in_core.negated(), *covering_cbs])
                for cb in covering_cbs:
                    model.add_implication(cb, in_core)

                nc = non_core[y][x]
                model.add_implication(nc, p_vars[y][x])
                model.add_implication(nc, in_core.negated())
                model.add_bool_or([nc, p_vars[y][x].negated(), in_core])

        for y in range(bin_h):
            for x in range(bin_w):
                if x + 1 < bin_w:
                    model.add_forbidden_assignments([non_core[y][x], non_core[y][x + 1]], [(1, 1)])
                if y + 1 < bin_h:
                    model.add_forbidden_assignments([non_core[y][x], non_core[y + 1][x]], [(1, 1)])

    counter_vars: list[tuple[cp_model.IntVar, cp_model.IntVar, int, int]] = []
    obj_terms: list[cp_model.LinearExprT] = []
    if hole_specs and bin_w >= 3:
        x_intervals: list[cp_model.IntervalVar] = []
        y_intervals: list[cp_model.IntervalVar] = []
        for m, spec in enumerate(hole_specs):
            use_1px_cnt = allow_hairline and not use_tall_counters and (int(np.sum(spec.mask)) <= 4 or bin_w <= 6)
            cw_m = 1 if use_1px_cnt else 2
            ch_m = 1 if use_1px_cnt else min(spec.target_h if use_tall_counters else 2, bin_h - 3)
            if bin_w - cw_m - 1 < 1 or bin_h - ch_m - 1 < 1:
                return None
            cnt_x = model.new_int_var(1, bin_w - cw_m - 1, f"cx_{m}")
            cnt_y = model.new_int_var(1, bin_h - ch_m - 1, f"cy_{m}")
            x_int = model.new_fixed_size_interval_var(cnt_x, cw_m, f"xi_{m}")
            y_int = model.new_fixed_size_interval_var(cnt_y, ch_m, f"yi_{m}")
            x_intervals.append(x_int)
            y_intervals.append(y_int)
            counter_vars.append((cnt_x, cnt_y, cw_m, ch_m))

            dil_mask = binary_dilation(spec.mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
            has_orig = bool(np.any(spec.mask))
            min_overlap = 1 if use_1px_cnt else 2

            cand_coords = [
                (y, x)
                for y in range(1, bin_h - ch_m)
                for x in range(1, bin_w - cw_m)
                if int(np.sum(dil_mask[y:y + ch_m, x:x + cw_m])) >= min_overlap
                and (not has_orig or np.any(spec.mask[y:y + ch_m, x:x + cw_m]))
                and float(np.max(cov[y:y + ch_m, x:x + cw_m])) <= 0.55
            ]
            if not cand_coords:
                cand_coords = [
                    (y, x)
                    for y in range(1, bin_h - ch_m)
                    for x in range(1, bin_w - cw_m)
                    if int(np.sum(dil_mask[y:y + ch_m, x:x + cw_m])) >= min_overlap
                    and float(np.max(cov[y:y + ch_m, x:x + cw_m])) <= 0.75
                ]
            if not cand_coords:
                return None

            at_vars: list[cp_model.IntVar] = []
            for y, x in cand_coords:
                at = model.new_bool_var(f"at_{m}_{y}_{x}")
                at_vars.append(at)
                model.add(cnt_x == x).only_enforce_if(at)
                model.add(cnt_y == y).only_enforce_if(at)
                for dy in range(ch_m):
                    for dx in range(cw_m):
                        model.add_implication(at, p_vars[y + dy][x + dx].negated())
                above = [p_vars[ry][rx] for ry in range(y) for rx in range(x, x + cw_m)]
                below = [p_vars[ry][rx] for ry in range(y + ch_m, bin_h) for rx in range(x, x + cw_m)]
                left = [p_vars[ry][rx] for ry in range(y, y + ch_m) for rx in range(x)]
                right = [p_vars[ry][rx] for ry in range(y, y + ch_m) for rx in range(x + cw_m, bin_w)]
                for ray in (above, below, left, right):
                    if ray:
                        model.add_bool_or([at.negated(), *ray])
                    else:
                        model.add(at == 0)

                dist = abs(y + (ch_m - 1) * 0.5 - spec.hy) + abs(x + (cw_m - 1) * 0.5 - spec.hx)
                bonus = round(100.0 - 22.0 * dist)
                obj_terms.append(bonus * at)

            model.add(sum(at_vars) == 1)

        if len(x_intervals) >= 2:
            model.add_no_overlap_2d(x_intervals, y_intervals)

    if allow_hairline:
        for y in range(bin_h):
            for x in range(bin_w):
                weight = round((float(cov[y, x]) - 0.42) * 100.0)
                if aperture_mask is not None and aperture_mask[y, x]:
                    weight -= 75
                if weight != 0:
                    obj_terms.append(weight * p_vars[y][x])
        for y in range(bin_h - 1):
            for x in range(bin_w - 1):
                obj_terms.append(-18 * core_blocks[y][x])
    else:
        for y in range(bin_h):
            for x in range(bin_w):
                if aperture_mask is not None and aperture_mask[y, x]:
                    obj_terms.append(-75 * in_core_vars[y][x])
                    obj_terms.append(-55 * non_core[y][x])
                else:
                    w1 = round((float(cov[y, x]) - 0.36) * 100.0) + 18
                    w2 = round((float(cov[y, x]) - 0.50) * 20.0) - 20
                    if w1 != 0:
                        obj_terms.append(w1 * in_core_vars[y][x])
                    if w2 != 0:
                        obj_terms.append(w2 * non_core[y][x])

    if is_symmetric:
        for y in range(bin_h):
            for x in range(bin_w // 2):
                mx = bin_w - 1 - x
                if x != mx:
                    if hard_symmetry:
                        model.add(p_vars[y][x] == p_vars[y][mx])
                    else:
                        sym_eq = model.new_bool_var(f"sym_{y}_{x}")
                        model.add(p_vars[y][x] == p_vars[y][mx]).only_enforce_if(sym_eq)
                        obj_terms.append(14 * sym_eq)

    model.maximize(sum(obj_terms))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 1.0
    solver.parameters.num_search_workers = 1

    best_bmp: np.ndarray | None = None
    best_counters: list[CounterBox] = []
    best_fails: list[str] = ["UNSOLVED"]
    best_fg_mismatch = 999
    best_fg_cnt = expected_fg
    active_holes = hole_specs if check_hole_specs is None else check_hole_specs

    for _ in range(max_cuts):
        status = solver.solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break

        bmp = np.array(
            [[bool(solver.value(p_vars[y][x])) for x in range(bin_w)] for y in range(bin_h)],
            dtype=bool,
        )
        counters = [
            CounterBox(x=int(solver.value(cx)), y=int(solver.value(cy)), w=cw_m, h=ch_m)
            for cx, cy, cw_m, ch_m in counter_vars
        ]
        fails = audit_bitmap(bmp, allow_hairline=allow_hairline)
        bg_pad_h = np.pad(~bmp, 1, constant_values=True)
        bg_lbl_h, bg_cnt_h = connected_components(bg_pad_h, connectivity=8)
        out_holes = [bg_lbl_h[1:-1, 1:-1] == hid for hid in range(2, bg_cnt_h + 1)]
        if len(out_holes) > len(active_holes):
            fails.append("SPURIOUS_HOLE")
        if active_holes:
            if not out_holes:
                fails.append("HOLE_DRIFT")
            else:
                for spec in active_holes:
                    dil_s = binary_dilation(spec.mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                    if not any(np.any(oh & dil_s) for oh in out_holes):
                        fails.append("HOLE_DRIFT")
                        break
        fg_labels, fg_cnt = connected_components(bmp, connectivity=4)
        if fg_cnt < expected_fg:
            fails.append("FG_LOSS")
        fg_mismatch = abs(fg_cnt - expected_fg)

        if best_bmp is None or (len(fails), fg_mismatch) < (len(best_fails), best_fg_mismatch):
            best_bmp = bmp
            best_counters = counters
            best_fails = fails
            best_fg_mismatch = fg_mismatch
            best_fg_cnt = fg_cnt
        if not fails and fg_mismatch == 0:
            return bmp, counters, [], fg_cnt

        cut_vars: list[cp_model.IntVar] = []
        cut_vals: list[int] = []
        if "CNT" in fails:
            bg_pad = np.pad(~bmp, 1, constant_values=True)
            bg_labels, bg_count = connected_components(bg_pad, connectivity=8)
            for hid in range(2, bg_count + 1):
                hole = bg_labels[1:-1, 1:-1] == hid
                if not np.any(hole[:-1, :-1] & hole[:-1, 1:] & hole[1:, :-1] & hole[1:, 1:]):
                    ys, xs = np.where(hole)
                    y0, y1 = max(0, int(ys.min()) - 1), min(bin_h - 1, int(ys.max()) + 1)
                    x0, x1 = max(0, int(xs.min()) - 1), min(bin_w - 1, int(xs.max()) + 1)
                    for py in range(y0, y1 + 1):
                        for px in range(x0, x1 + 1):
                            cut_vars.append(p_vars[py][px])
                            cut_vals.append(int(bmp[py, px]))
                    break
        elif "HOLE_DRIFT" in fails and active_holes:
            if counters:
                cbox = counters[0]
                y0, y1 = max(0, cbox.y - 1), min(bin_h - 1, cbox.y + cbox.h)
                x0, x1 = max(0, cbox.x - 1), min(bin_w - 1, cbox.x + cbox.w)
            else:
                ys_h, xs_h = np.where(active_holes[0].mask)
                y0, y1 = max(0, int(ys_h.min()) - 1), min(bin_h - 1, int(ys_h.max()) + 1)
                x0, x1 = max(0, int(xs_h.min()) - 1), min(bin_w - 1, int(xs_h.max()) + 1)
            for py in range(y0, y1 + 1):
                for px in range(x0, x1 + 1):
                    cut_vars.append(p_vars[py][px])
                    cut_vals.append(int(bmp[py, px]))
        elif "SPURIOUS_HOLE" in fails and out_holes:
            dil_specs = [
                binary_dilation(spec.mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                for spec in active_holes
            ]
            sp_hole = next(
                (oh for oh in out_holes if not any(np.any(oh & ds) for ds in dil_specs)),
                out_holes[0],
            )
            perim = binary_dilation(sp_hole, structure=np.ones((3, 3), dtype=bool)) & bmp
            py_arr, px_arr = np.where(perim)
            for py_np, px_np in zip(py_arr, px_arr, strict=True):
                cut_vars.append(p_vars[int(py_np)][int(px_np)])
                cut_vals.append(1)
        elif "FG_LOSS" in fails:
            min_comp_px = 2 if allow_hairline else 3

            def _is_valid_split(
                cand: np.ndarray,
                cur_fg_cnt: int = fg_cnt,
                min_px: int = min_comp_px,
            ) -> bool:
                sp_lbl, sp_cnt = connected_components(cand, connectivity=4)
                if sp_cnt <= cur_fg_cnt:
                    return False
                big = sum(1 for cid in range(1, sp_cnt + 1) if int(np.sum(sp_lbl == cid)) >= min_px)
                return big >= 2

            top_end = min(headroom_px + 4, bin_h)
            lit_rows = [ry for ry in range(1, max(1, bin_h - 1)) if np.any(bmp[ry, :])]
            lit_cols = [rx for rx in range(1, max(1, bin_w - 1)) if np.any(bmp[:, rx])]
            valid_rows: list[int] = []
            for ry in lit_rows:
                cand = bmp.copy()
                cand[ry, :] = False
                if _is_valid_split(cand):
                    valid_rows.append(ry)
            valid_cols: list[int] = []
            for rx in lit_cols:
                cand = bmp.copy()
                cand[:, rx] = False
                if _is_valid_split(cand):
                    valid_cols.append(rx)

            best_row = min(valid_rows, key=lambda ry: float(np.mean(cov[ry, :]))) if valid_rows else None
            best_col = min(valid_cols, key=lambda rx: float(np.mean(cov[:, rx]))) if valid_cols else None
            row_val = float(np.mean(cov[best_row, :])) if best_row is not None else 9.0
            col_val = float(np.mean(cov[:, best_col])) if best_col is not None else 9.0
            if best_col is not None and col_val < row_val and np.any(bmp[:, best_col]):
                for py in range(bin_h):
                    if bmp[py, best_col]:
                        cut_vars.append(p_vars[py][best_col])
                        cut_vals.append(1)
            elif best_row is not None:
                for px in range(bin_w):
                    if bmp[best_row, px]:
                        cut_vars.append(p_vars[best_row][px])
                        cut_vals.append(1)
            else:
                for py in range(headroom_px, top_end):
                    for px in range(bin_w):
                        if float(cov[py, px]) >= 0.10 and not bmp[py, px]:
                            cut_vars.append(p_vars[py][px])
                            cut_vals.append(0)
        elif fg_cnt > expected_fg and fg_cnt >= 2:
            ys1, xs1 = np.where(fg_labels == 1)
            ys2, xs2 = np.where(fg_labels == 2)
            best_d = 10**9
            p1, p2 = (int(ys1[0]), int(xs1[0])), (int(ys2[0]), int(xs2[0]))
            for r1, c1 in zip(ys1, xs1, strict=True):
                for r2, c2 in zip(ys2, xs2, strict=True):
                    d = abs(int(r1) - int(r2)) + abs(int(c1) - int(c2))
                    if d < best_d:
                        best_d = d
                        p1, p2 = (int(r1), int(c1)), (int(r2), int(c2))
            y0, y1 = max(0, min(p1[0], p2[0]) - 1), min(bin_h - 1, max(p1[0], p2[0]) + 1)
            x0, x1 = max(0, min(p1[1], p2[1]) - 1), min(bin_w - 1, max(p1[1], p2[1]) + 1)
            for py in range(y0, y1 + 1):
                for px in range(x0, x1 + 1):
                    cut_vars.append(p_vars[py][px])
                    cut_vals.append(int(bmp[py, px]))

        if cut_vars:
            model.add_forbidden_assignments(cut_vars, [tuple(cut_vals)])
            continue
        break

    if best_bmp is None:
        return None
    return best_bmp, best_counters, best_fails, best_fg_cnt


def hot_plug_1px(
    bmp: np.ndarray,
    cov: np.ndarray,
    boundary_mask: np.ndarray,
    counter_boxes: list[CounterBox],
    aperture_mask: np.ndarray | None = None,
    hole_specs: list[HoleSpec] | None = None,
    cap_px: int | None = None,
    is_baseline_sitting: bool = False,
    expected_fg: int = 1,
    is_symmetric: bool = False,
    allow_hairline: bool = False,
    min_cov: float = 0.40,
    notch_min_cov: float = 0.35,
) -> tuple[np.ndarray, list[PlugPixel]]:
    """Fill 1px notches/bridges first, then boundary pockets, while keeping audit & holes clean."""
    out = bmp.copy()
    h, w = out.shape
    counter_mask = np.zeros_like(out)
    for cb in counter_boxes:
        counter_mask[cb.y:cb.y + cb.h, cb.x:cb.x + cb.w] = True
    if aperture_mask is not None:
        counter_mask |= aperture_mask

    def _plug_valid(cand: np.ndarray, py: int) -> bool:
        if is_baseline_sitting and cap_px is not None and py >= cap_px:
            return False
        if audit_bitmap(cand, allow_hairline=allow_hairline):
            return False
        if connected_components(cand, connectivity=4)[1] < expected_fg:
            return False
        bg_p = np.pad(~cand, 1, constant_values=True)
        bg_l, bg_c = connected_components(bg_p, connectivity=8)
        out_h = [bg_l[1:-1, 1:-1] == hid for hid in range(2, bg_c + 1)]
        if len(out_h) > len(hole_specs or []):
            return False
        if hole_specs:
            if not out_h:
                return False
            for sp in hole_specs:
                dil_s = binary_dilation(sp.mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                if not any(np.any(oh & dil_s) for oh in out_h):
                    return False
        return True

    plugs: list[PlugPixel] = []
    for _ in range(2):
        _, cur_fg = connected_components(out, connectivity=4)
        priority_cands: list[tuple[int, float, int, int]] = []
        for y in range(h):
            for x in range(w):
                if out[y, x] or not boundary_mask[y, x] or counter_mask[y, x]:
                    continue
                if is_baseline_sitting and cap_px is not None and y >= cap_px:
                    continue
                c_val = float(cov[y, x])
                nbr_cnt = (
                    int(y > 0 and bool(out[y - 1, x]))
                    + int(y + 1 < h and bool(out[y + 1, x]))
                    + int(x > 0 and bool(out[y, x - 1]))
                    + int(x + 1 < w and bool(out[y, x + 1]))
                )
                if nbr_cnt < 2:
                    continue
                is_notch_or_bridge = nbr_cnt >= 3
                if not is_notch_or_bridge and cur_fg > expected_fg and c_val >= notch_min_cov:
                    out[y, x] = True
                    _, new_fg = connected_components(out, connectivity=4)
                    out[y, x] = False
                    if new_fg < cur_fg:
                        is_notch_or_bridge = True
                if is_notch_or_bridge and c_val >= notch_min_cov:
                    priority_cands.append((1, c_val, y, x))

        if not priority_cands:
            break
        priority_cands.sort(reverse=True)
        added = False
        for _, c_val, py, px in priority_cands:
            if out[py, px]:
                continue
            if is_symmetric:
                mx = w - 1 - px
                if mx != px:
                    if out[py, mx] or not boundary_mask[py, mx] or counter_mask[py, mx]:
                        continue
                    out[py, px] = True
                    out[py, mx] = True
                    if _plug_valid(out, py):
                        plugs.append(PlugPixel(x=px, y=py, cov=round(c_val, 3)))
                        plugs.append(PlugPixel(x=mx, y=py, cov=round(float(cov[py, mx]), 3)))
                        added = True
                        _, cur_fg = connected_components(out, connectivity=4)
                    else:
                        out[py, px] = False
                        out[py, mx] = False
                    continue
            out[py, px] = True
            if _plug_valid(out, py):
                plugs.append(PlugPixel(x=px, y=py, cov=round(c_val, 3)))
                added = True
                _, cur_fg = connected_components(out, connectivity=4)
            else:
                out[py, px] = False
        if not added:
            break

    return out, plugs


def _polish_display(
    bmp: np.ndarray,
    boundary_mask: np.ndarray | None = None,
    allow_hairline: bool = False,
) -> np.ndarray:
    """Deterministic topology polish for >= 20 px SDF thresholded bitmaps."""
    out = bmp.copy()
    h, w = out.shape

    for _ in range(3):
        a, b = out[:-1, :-1], out[:-1, 1:]
        c, d = out[1:, :-1], out[1:, 1:]
        ys1, xs1 = np.where(a & ~b & ~c & d)
        for py, px in zip(ys1, xs1, strict=True):
            out[py, px + 1] = True
        ys2, xs2 = np.where(~a & b & c & ~d)
        for py, px in zip(ys2, xs2, strict=True):
            out[py, px] = True

        pad = np.pad(out, 1, constant_values=False)
        ortho = (
            pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1].astype(int)
            + pad[1:-1, :-2].astype(int) + pad[1:-1, 2:].astype(int)
        )
        out[out & (ortho == 0)] = False

        if not allow_hairline:
            a, b = out[:-1, :-1], out[:-1, 1:]
            c, d = out[1:, :-1], out[1:, 1:]
            cores = a & b & c & d
            core_mask = np.zeros_like(out)
            core_mask[:-1, :-1] |= cores
            core_mask[:-1, 1:] |= cores
            core_mask[1:, :-1] |= cores
            core_mask[1:, 1:] |= cores
            non_core = out & ~core_mask
            nc_labels, nc_count = connected_components(non_core, connectivity=4)
            for cid in range(1, nc_count + 1):
                comp = nc_labels == cid
                if int(np.sum(comp)) >= 2:
                    ys, xs = np.where(comp)
                    for py, px in zip(ys, xs, strict=True):
                        if py + 1 < h:
                            out[py + 1, px] = True
                        elif py - 1 >= 0:
                            out[py - 1, px] = True
                        if px + 1 < w:
                            out[py, px + 1] = True
                        elif px - 1 >= 0:
                            out[py, px - 1] = True

            bg_pad = np.pad(~out, 1, constant_values=True)
            bg_labels, bg_count = connected_components(bg_pad, connectivity=8)
            for hid in range(2, bg_count + 1):
                hole = bg_labels[1:-1, 1:-1] == hid
                if not np.any(hole[:-1, :-1] & hole[:-1, 1:] & hole[1:, :-1] & hole[1:, 1:]):
                    out[hole] = True
        else:
            bg_pad = np.pad(~out, 1, constant_values=True)
            bg_labels, bg_count = connected_components(bg_pad, connectivity=8)
            for hid in range(2, bg_count + 1):
                hole = bg_labels[1:-1, 1:-1] == hid
                if int(np.sum(hole)) == 1:
                    out[hole] = True

        if not allow_hairline:
            a, b = out[:-1, :-1], out[:-1, 1:]
            c, d = out[1:, :-1], out[1:, 1:]
            cores = a & b & c & d
            core_mask = np.zeros_like(out)
            core_mask[:-1, :-1] |= cores
            core_mask[:-1, 1:] |= cores
            core_mask[1:, :-1] |= cores
            core_mask[1:, 1:] |= cores
            pad_s = np.pad(out, 1, constant_values=False)
            ortho_s = (
                pad_s[:-2, 1:-1].astype(int) + pad_s[2:, 1:-1].astype(int)
                + pad_s[1:-1, :-2].astype(int) + pad_s[1:-1, 2:].astype(int)
            )
            spurs = out & ~core_mask & (ortho_s <= 1)
            if np.any(spurs):
                out[spurs] = False

        if boundary_mask is not None:
            out &= boundary_mask

        if not audit_bitmap(out, allow_hairline=allow_hairline):
            break

    return out


def solve_glyph_strike(
    ch: str,
    aligner: HighResDonorAligner,
    cap_px: int,
    bold: bool = False,
    italic: bool = False,
    headroom_px: int = 0,
) -> tuple[StrikeGlyph, list[HoleSpec], np.ndarray, int]:
    """Unified strike router: < 20 px via Dual-Bin CP-SAT, >= 20 px via SDF + polish."""
    bin_w, bin_h, cov, hole_specs, expected_fg, aperture_mask, is_symmetric, fit, upright_w, ofs_x = aligner.prepare(
        ch,
        cap_px,
        bold=bold,
        italic=italic,
        headroom_px=headroom_px,
    )
    donor_mask = cov >= 0.45
    if ch in (" ", "\u00a0") or not np.any(cov):
        return (
            StrikeGlyph(
                ch,
                cap_px,
                bin_w,
                bin_h,
                "space",
                np.zeros((bin_h, bin_w), dtype=bool),
                [],
                [],
                [],
                fit,
                [],
                advance_px=upright_w,
                ofs_x=ofs_x,
                headroom_px=headroom_px,
            ),
            [],
            donor_mask,
            0,
        )

    if cap_px < 20:
        strict_boundary = cov >= 0.04
        if italic:
            top_slice = strict_boundary[headroom_px : headroom_px + 2, :]
            strict_boundary[headroom_px : headroom_px + 2, :] = binary_dilation(
                top_slice,
                structure=np.array([[1, 1, 1]], dtype=bool),
            )
        dilated_boundary = binary_dilation(strict_boundary, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
        if ch in BASELINE_SITTING_CHARS:
            cap_end = headroom_px + cap_px
            strict_boundary[cap_end:, :] = False
            dilated_boundary[cap_end:, :] = False

        has_tall = any(s.target_h > 2 for s in hole_specs)
        tall_opts = (True, False) if has_tall else (False,)

        best: tuple[np.ndarray, list[CounterBox], list[str], int, str, np.ndarray] | None = None
        is_profile_b_micro = ch in PROFILE_B_MICRO_CHARS
        sym_opts = (True, False) if is_symmetric else (False,)
        attempts: list[tuple[list[HoleSpec], bool, bool, np.ndarray | None, str, bool]] = []
        for k in range(len(hole_specs), -1, -1):
            if is_profile_b_micro:
                attempts.append((hole_specs[:k], True, False, strict_boundary, f"profile_b_strict_cnt{k}", False))
                attempts.append((hole_specs[:k], True, False, dilated_boundary, f"profile_b_dilated_cnt{k}", False))
                attempts.append((hole_specs[:k], True, False, None, f"profile_b_cnt{k}", False))
            else:
                for hard_sym in sym_opts:
                    for tall in tall_opts if k > 0 else (False,):
                        attempts.append((hole_specs[:k], False, tall, strict_boundary, f"strict_bnd_cnt{k}{'_tall' if tall else ''}", hard_sym))
                    attempts.append((hole_specs[:k], False, False, dilated_boundary, f"dilated_bnd_cnt{k}", hard_sym))
                attempts.append((hole_specs[:k], True, False, None, f"profile_b_cnt{k}", False))

        for holes, allow_hln, use_tall, bnd, mode_name, hard_sym in attempts:
            res = _solve_micro_cpsat(
                bin_w,
                bin_h,
                cov,
                holes,
                expected_fg=expected_fg,
                allow_hairline=allow_hln,
                aperture_mask=aperture_mask,
                is_symmetric=is_symmetric,
                use_tall_counters=use_tall,
                boundary_mask=bnd,
                check_hole_specs=hole_specs,
                hard_symmetry=hard_sym,
                headroom_px=headroom_px,
            )
            if res is None:
                continue
            bmp, counters, fails, fg_cnt = res
            fg_mismatch = abs(fg_cnt - expected_fg)
            eff_bnd = bnd if bnd is not None else np.ones_like(bmp, dtype=bool)
            if not fails and fg_mismatch == 0:
                best = (bmp, counters, fails, fg_mismatch, mode_name, eff_bnd)
                break
            if best is None or (len(fails), fg_mismatch) < (len(best[2]), best[3]):
                best = (bmp, counters, fails, fg_mismatch, mode_name, eff_bnd)

        if best is None:
            raise RuntimeError(f"CP-SAT infeasible for {ch!r} @ {cap_px}px (bold={bold}, italic={italic})")
        bmp, counters, fails, _, mode_name, eff_bnd = best
        eff_allow_hln = is_profile_b_micro or (
            cap_px <= 16 and ch in PROFILE_B_DENSE_MICRO_CHARS and mode_name.startswith("profile_b_")
        )
        if not fails:
            bmp, _ = hot_plug_1px(
                bmp,
                cov,
                eff_bnd,
                counters,
                aperture_mask=aperture_mask,
                hole_specs=hole_specs,
                cap_px=cap_px + headroom_px,
                is_baseline_sitting=(ch in BASELINE_SITTING_CHARS),
                expected_fg=expected_fg,
                is_symmetric=is_symmetric,
                allow_hairline=eff_allow_hln,
                min_cov=0.40,
                notch_min_cov=0.35,
            )
            fails = audit_bitmap(bmp, allow_hairline=eff_allow_hln)
            a, b = bmp[:-1, :-1], bmp[:-1, 1:]
            c, d = bmp[1:, :-1], bmp[1:, 1:]
            cores = a & b & c & d
            core_mask = np.zeros_like(bmp)
            core_mask[:-1, :-1] |= cores
            core_mask[:-1, 1:] |= cores
            core_mask[1:, :-1] |= cores
            core_mask[1:, 1:] |= cores
            ny_arr, nx_arr = np.where(bmp & ~core_mask)
            plugs = [
                PlugPixel(x=int(px_np), y=int(py_np), cov=round(float(cov[int(py_np), int(px_np)]), 3))
                for py_np, px_np in zip(ny_arr, nx_arr, strict=True)
            ]
        else:
            plugs = []
        eff_adv = max(upright_w, int(np.where(bmp)[1].max() - np.where(bmp)[1].min() + 1)) if (italic and np.any(bmp)) else upright_w
        return (
            StrikeGlyph(
                ch,
                cap_px,
                bin_w,
                bin_h,
                mode_name,
                bmp,
                decompose_ink_boxes(bmp),
                counters,
                plugs,
                fit,
                fails,
                advance_px=eff_adv,
                ofs_x=ofs_x,
                headroom_px=headroom_px,
            ),
            hole_specs,
            donor_mask,
            expected_fg,
        )

    # Display strike (>= 20 px)
    is_profile_b_micro = ch in PROFILE_B_MICRO_CHARS
    boundary_mask = cov >= 0.12
    cap_end = headroom_px + cap_px
    if ch in BASELINE_SITTING_CHARS:
        boundary_mask[cap_end:, :] = False
    bmp = _polish_display(cov >= 0.48, boundary_mask=boundary_mask, allow_hairline=is_profile_b_micro)
    if ch in BASELINE_SITTING_CHARS:
        bmp[cap_end:, :] = False
    if audit_bitmap(bmp, allow_hairline=is_profile_b_micro):
        bmp = _polish_display(
            bmp,
            boundary_mask=boundary_mask if ch in BASELINE_SITTING_CHARS else None,
            allow_hairline=is_profile_b_micro,
        )
        if ch in BASELINE_SITTING_CHARS:
            bmp[cap_end:, :] = False
    fails = audit_bitmap(bmp, allow_hairline=is_profile_b_micro)

    bg_pad = np.pad(~bmp, 1, constant_values=True)
    bg_labels, bg_cnt = connected_components(bg_pad, connectivity=8)
    counters = []
    for hid in range(2, bg_cnt + 1):
        hole = bg_labels[1:-1, 1:-1] == hid
        ys, xs = np.where(hole)
        if len(ys) >= 4:
            counters.append(
                CounterBox(
                    x=int(xs.min()),
                    y=int(ys.min()),
                    w=int(xs.max() - xs.min() + 1),
                    h=int(ys.max() - ys.min() + 1),
                )
            )

    if not fails:
        bmp, _ = hot_plug_1px(
            bmp,
            cov,
            boundary_mask,
            counters,
            aperture_mask=aperture_mask,
            hole_specs=hole_specs,
            cap_px=cap_px + headroom_px,
            is_baseline_sitting=(ch in BASELINE_SITTING_CHARS),
            expected_fg=expected_fg,
            is_symmetric=is_symmetric,
            allow_hairline=is_profile_b_micro,
            min_cov=0.48,
            notch_min_cov=0.38,
        )
        fails = audit_bitmap(bmp, allow_hairline=is_profile_b_micro)
        a, b = bmp[:-1, :-1], bmp[:-1, 1:]
        c, d = bmp[1:, :-1], bmp[1:, 1:]
        cores = a & b & c & d
        core_mask = np.zeros_like(bmp)
        core_mask[:-1, :-1] |= cores
        core_mask[:-1, 1:] |= cores
        core_mask[1:, :-1] |= cores
        core_mask[1:, 1:] |= cores
        ny_arr, nx_arr = np.where(bmp & ~core_mask)
        plugs = [
            PlugPixel(x=int(px_np), y=int(py_np), cov=round(float(cov[int(py_np), int(px_np)]), 3))
            for py_np, px_np in zip(ny_arr, nx_arr, strict=True)
        ]
    else:
        plugs = []

    return (
        StrikeGlyph(
            ch,
            cap_px,
            bin_w,
            bin_h,
            f"sdf_{cap_px}px_polish",
            bmp,
            decompose_ink_boxes(bmp),
            counters,
            plugs,
            fit,
            fails,
            advance_px=upright_w,
            ofs_x=ofs_x,
            headroom_px=headroom_px,
        ),
        hole_specs,
        donor_mask,
        expected_fg,
    )


def _init_worker(repo_root_str: str, donor_ufo_strs: tuple[str, ...] | None = None) -> None:
    global _WORKER_ALIGNER
    _WORKER_ALIGNER = HighResDonorAligner(
        Path(repo_root_str),
        donor_ufo_paths=tuple(Path(p) for p in donor_ufo_strs) if donor_ufo_strs is not None else None,
    )


def _worker_solve_task(args: tuple[str, int, bool, bool, int]) -> tuple[StrikeGlyph, list[HoleSpec], np.ndarray, int]:
    ch, cap_px, bold, italic, headroom_px = args
    assert _WORKER_ALIGNER is not None
    return solve_glyph_strike(ch, _WORKER_ALIGNER, cap_px, bold=bold, italic=italic, headroom_px=headroom_px)


def extract_strike_parallel(
    repo_root: Path,
    chars: list[str],
    cap_px: int,
    bold: bool = False,
    italic: bool = False,
    headroom_px: int = 0,
    max_workers: int | None = None,
    donor_ufo_paths: tuple[Path, ...] | None = None,
) -> dict[str, StrikeGlyph]:
    """Extract and 7-gate audit an entire glyph strike in parallel across CPU cores."""
    tasks = [(ch, cap_px, bold, italic, headroom_px) for ch in chars]
    workers = max_workers or min(8, max(1, (os.cpu_count() or 2) - 1))

    results: list[tuple[StrikeGlyph, list[HoleSpec], np.ndarray, int]]
    if workers <= 1 or len(tasks) <= 4:
        aligner = HighResDonorAligner(repo_root, donor_ufo_paths=donor_ufo_paths)
        results = [solve_glyph_strike(ch, aligner, cap_px, bold=bold, italic=italic, headroom_px=headroom_px) for ch in chars]
    else:
        ufo_strs = tuple(str(p) for p in donor_ufo_paths) if donor_ufo_paths is not None else None
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(str(repo_root), ufo_strs)) as pool:
            results = list(pool.map(_worker_solve_task, tasks, chunksize=4))

    glyphs: dict[str, StrikeGlyph] = {}
    holes_map: dict[str, list[HoleSpec]] = {}
    donors_map: dict[str, np.ndarray] = {}
    fg_map: dict[str, int] = {}
    for g, h_specs, d_mask, exp_fg in results:
        glyphs[g.char] = g
        holes_map[g.char] = h_specs
        donors_map[g.char] = d_mask
        fg_map[g.char] = exp_fg

    solved_masks = {ch: g.bmp for ch, g in glyphs.items()}
    solved_fg_counts = {ch: connected_components(g.bmp, connectivity=4)[1] for ch, g in glyphs.items()}
    for ch in chars:
        g = glyphs[ch]
        rec_flags, confused_with = audit_recognition(
            g,
            holes_map[ch],
            donors_map,
            expected_fg=fg_map[ch],
            donor_fg_counts=solved_fg_counts,
            solved_masks=solved_masks,
        )
        g.audit = list(dict.fromkeys([*g.audit, *rec_flags]))
        g.confused_with = confused_with

    return glyphs


def summarize_strike(glyphs: dict[str, StrikeGlyph]) -> tuple[int, int, list[str]]:
    """Return (pass_count, total_non_space, formatted_fail_list)."""
    non_space = [c for c in glyphs if c != " "]
    fails: list[str] = []
    for ch in non_space:
        g = glyphs[ch]
        if g.audit:
            fmt = [
                f"CONFUSE({g.confused_with})" if f == "CONFUSE" and g.confused_with else f
                for f in g.audit
            ]
            fails.append(f"{ch}:{','.join(fmt)}")
    return len(non_space) - len(fails), len(non_space), fails


def strike_to_yaml_dict(glyphs: dict[str, StrikeGlyph]) -> dict[str, Any]:
    """Serialize StrikeGlyph metrics & boxes into a compact YAML-ready dict."""
    from dataclasses import asdict

    out: dict[str, Any] = {}
    for ch, g in glyphs.items():
        out[f"U+{ord(ch):04X} ({ch})"] = {
            "bin_size": f"{g.width}x{g.height}",
            "solve_mode": g.solve_mode,
            "fit": asdict(g.fit),
            "ink_boxes": [asdict(b) for b in g.ink_boxes],
            "counter_boxes": [asdict(c) for c in g.counter_boxes],
            "plugs_1px": [asdict(p) for p in g.plugs_1px],
            "audit": g.audit,
            **({"confused_with": g.confused_with} if g.confused_with is not None else {}),
        }
    return out
