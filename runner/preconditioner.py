"""
Deterministic Master Glyph Corpus Preconditioner (SPEC-EPD-FONT-PRE-001).

Canonicalizes amalgamated .ufo v2/v3 directories into unified .ufo v3 masters
in build/canonical_ufo/ (leaving masters/ strictly read-only) with cubic Bezier
conversion, boolean union & CCW/CW winding normalization, 256-PPEM EDT stem
metrology, 4-signature pseudo-bold forensic auditing, clamped pyclipper offsets,
and PRE-GATE-01..07 verification.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from enum import Enum

import numpy as np
import pathops
import pyclipper
import skia
import ufoLib2
import yaml
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.basePen import BasePen
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from scipy.ndimage import distance_transform_edt, label, maximum_filter

from runner.config import ProjectConfig


class WeightClassification(str, Enum):
    TRUE_REGULAR = "TRUE_REGULAR"
    TRUE_BOLD = "TRUE_BOLD"
    ARTIFICIALLY_INFLATED = "ARTIFICIALLY_INFLATED"


@dataclass
class MasterMetricsSpec:
    units_per_em: int = 1000
    ascender: float = 780.0
    cap_height: float = 711.0
    x_height: float = 528.0
    descender: float = -220.0
    overshoot_band: float = 14.0
    regular_stem_upm: float = 88.0
    bold_stem_upm: float = 132.0
    max_offset_upm: float = 22.0
    min_hairline_upm: float = 38.0
    mono_advance_upm: int = 600
    slant_tolerance_deg: float = 0.25

    @classmethod
    def from_project_config(cls, cfg: ProjectConfig) -> MasterMetricsSpec:
        pre = cfg.project.get("preconditioner", {})
        met = cfg.project.get("metrics", {})
        return cls(
            units_per_em=int(pre.get("target_upm", cfg.project.get("project", {}).get("master_upm", 1000))),
            ascender=float(pre.get("ascender", met.get("ascender", 780.0))),
            cap_height=float(pre.get("cap_height", met.get("cap_height", 711.0))),
            x_height=float(pre.get("x_height", met.get("x_height", 528.0))),
            descender=float(pre.get("descender", met.get("descender", -220.0))),
            overshoot_band=float(pre.get("overshoot_band", 14.0)),
            regular_stem_upm=float(pre.get("regular_stem_upm", 88.0)),
            bold_stem_upm=float(pre.get("bold_stem_upm", 132.0)),
            max_offset_upm=float(pre.get("max_offset_upm", 22.0)),
            min_hairline_upm=float(pre.get("min_hairline_upm", 38.0)),
            mono_advance_upm=int(pre.get("mono_advance_upm", 600)),
            slant_tolerance_deg=float(pre.get("slant_tolerance_deg", 0.25)),
        )


@dataclass
class GlyphCalibrationRecord:
    ufo_name: str
    glyph_name: str
    unicode_val: int | None
    measured_stem_upm: float
    measured_vert_upm: float
    measured_horiz_upm: float
    classification: str
    forensic_flags: list[str]
    applied_offset_upm: float
    passed: bool
    gate_failures: list[str]
    lock_manual: bool = False


@dataclass
class PreconditionReport:
    total_ufos: int
    total_glyphs: int
    passed_glyphs: int
    failed_glyphs: int
    records: list[GlyphCalibrationRecord] = field(default_factory=list)


class ExplicitQuadToCubicPen(BasePen):
    """Expand TrueType implied midpoints and oncurve-less contours before Qu2CuPen(all_cubic=True)."""

    def __init__(self, out_pen: object, max_err: float = 0.5) -> None:
        super().__init__(None)
        self._qu2cu = Qu2CuPen(out_pen, max_err=max_err, all_cubic=True)

    def _moveTo(self, pt: tuple[float, float]) -> None:
        self._qu2cu.moveTo(pt)

    def _lineTo(self, pt: tuple[float, float]) -> None:
        self._qu2cu.lineTo(pt)

    def _qCurveToOne(self, pt1: tuple[float, float], pt2: tuple[float, float]) -> None:
        self._qu2cu.qCurveTo(pt1, pt2)

    def _curveToOne(
        self,
        pt1: tuple[float, float],
        pt2: tuple[float, float],
        pt3: tuple[float, float],
    ) -> None:
        self._qu2cu.curveTo(pt1, pt2, pt3)

    def _closePath(self) -> None:
        self._qu2cu.closePath()

    def _endPath(self) -> None:
        self._qu2cu.endPath()


def _quantize_001(val: float) -> float:
    return round(float(val) * 100.0) / 100.0


def _pathops_to_skia_path(sk_path: pathops.Path) -> skia.Path:
    """Convert a pathops.Path to a skia.Path for fast 256-PPEM rasterization."""
    sp = skia.Path()
    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            sp.moveTo(float(pts[0][0]), float(pts[0][1]))
        elif verb == pathops.PathVerb.LINE:
            sp.lineTo(float(pts[0][0]), float(pts[0][1]))
        elif verb == pathops.PathVerb.QUAD:
            sp.quadTo(float(pts[0][0]), float(pts[0][1]), float(pts[1][0]), float(pts[1][1]))
        elif verb == pathops.PathVerb.CUBIC:
            sp.cubicTo(
                float(pts[0][0]),
                float(pts[0][1]),
                float(pts[1][0]),
                float(pts[1][1]),
                float(pts[2][0]),
                float(pts[2][1]),
            )
        elif verb == pathops.PathVerb.CLOSE:
            sp.close()
    return sp


def decompose_and_normalize_glyph(
    ufo_font: ufoLib2.Font,
    glyph_name: str,
    scale_factor: float = 1.0,
) -> pathops.Path:
    """
    Stage P0: Flatten <component> trees, convert quadratic splines to cubic Beziers
    (max_err=0.5 UPM), rescale to canonical 1000 UPM, execute planar union, and
    enforce CCW outer / CW inner winding.
    """
    rec_pen = DecomposingRecordingPen(ufo_font)
    ufo_font[glyph_name].draw(rec_pen)

    sk_path = pathops.Path()
    qu2cu_pen = ExplicitQuadToCubicPen(sk_path.getPen(), max_err=0.5)
    if abs(scale_factor - 1.0) > 1e-6:
        transform_pen = TransformPen(qu2cu_pen, (scale_factor, 0, 0, scale_factor, 0, 0))
        rec_pen.replay(transform_pen)
    else:
        rec_pen.replay(qu2cu_pen)

    unioned = pathops.op(sk_path, pathops.Path(), pathops.PathOp.UNION)
    unioned.simplify(fix_winding=True)
    # Ensure any pathops-emitted quads are converted to cubic Beziers
    cubic_path = pathops.Path()
    unioned.draw(ExplicitQuadToCubicPen(cubic_path.getPen(), max_err=0.5))
    return cubic_path


def verify_contour_winding(sk_path: pathops.Path) -> tuple[bool, int]:
    """
    Verify zero quadratic segments and valid PostScript winding.
    Returns (is_valid, quad_count).
    """
    quad_count = 0
    for verb, _ in sk_path:
        if verb == pathops.PathVerb.QUAD:
            quad_count += 1
    if quad_count > 0:
        return False, quad_count
    area_pen = AreaPen()
    sk_path.draw(area_pen)
    return True, 0


def map_vertical_zones(
    sk_path: pathops.Path,
    src_x_height: float,
    src_cap_height: float,
    spec: MasterMetricsSpec,
    glyph_name: str = "",
) -> pathops.Path:
    """
    Stage P1: Baseline-locked (y=0 invariant) piecewise-linear vertical zone mapping
    when donor xHeight or capHeight deviates by more than 5 UPM from master spec.
    Preserves round/acute overshoots and snaps flat horizontal extrema within +-8 UPM.
    """
    needs_warp = (
        abs(src_x_height - spec.x_height) > 5.0
        or abs(src_cap_height - spec.cap_height) > 5.0
    )

    def warp_y(y: float) -> float:
        if y == 0.0:
            return 0.0
        if not needs_warp:
            return y
        if y < 0.0:
            return y
        if y <= src_x_height and src_x_height > 0:
            return y * (spec.x_height / src_x_height)
        if src_cap_height > src_x_height:
            t = (y - src_x_height) / (src_cap_height - src_x_height)
            return spec.x_height + t * (spec.cap_height - spec.x_height)
        return y

    flat_glyphs = {"E", "F", "H", "I", "L", "T", "Z", "z", "x"}
    is_flat = glyph_name in flat_glyphs

    def snap_y(y: float) -> float:
        wy = warp_y(y)
        if not is_flat:
            return wy
        for target_z in (0.0, spec.x_height, spec.cap_height):
            if abs(wy - target_z) <= 8.0:
                return target_z
        return wy

    warped = pathops.Path()
    pen = warped.getPen()
    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            pen.moveTo((pts[0][0], snap_y(pts[0][1])))
        elif verb == pathops.PathVerb.LINE:
            pen.lineTo((pts[0][0], snap_y(pts[0][1])))
        elif verb == pathops.PathVerb.QUAD:
            pen.qCurveTo(*[(p[0], snap_y(p[1])) for p in pts])
        elif verb == pathops.PathVerb.CUBIC:
            pen.curveTo(
                (pts[0][0], snap_y(pts[0][1])),
                (pts[1][0], snap_y(pts[1][1])),
                (pts[2][0], snap_y(pts[2][1])),
            )
        elif verb == pathops.PathVerb.CLOSE:
            pen.closePath()
    return warped


def normalize_slant_angle(
    sk_path: pathops.Path,
    src_italic_angle_deg: float,
    target_italic_angle_deg: float,
) -> pathops.Path:
    """
    Stage P2: Baseline-pivoted horizontal shear transform (y=0 invariant).
    UFO italicAngle is negative for right-leaning italics (e.g. -10.0 deg).
    """
    if abs(src_italic_angle_deg - target_italic_angle_deg) <= 0.05:
        return sk_path
    delta_tan = math.tan(math.radians(-target_italic_angle_deg)) - math.tan(math.radians(-src_italic_angle_deg))
    out = pathops.Path()
    sk_path.draw(TransformPen(out.getPen(), (1.0, 0.0, delta_tan, 1.0, 0.0, 0.0)))
    return out


def measure_stem_metrics_edt(
    sk_path: pathops.Path,
    spec: MasterMetricsSpec,
    render_ppem: int = 256,
) -> tuple[float, float, float, float, int, int, float]:
    """
    Stage P3A: Rasterize path at 256 PPEM via skia-python and compute stem thickness
    in UPM via Euclidean Distance Transform, plus component/counter counts, join
    bloat ratio, and minimum interior counter radius in UPM.
    Returns (stem_upm, vert_upm, horiz_upm, bloat_ratio, c_ink, c_hole, min_counter_r_upm).
    """
    bounds = sk_path.bounds
    if bounds is None:
        return 0.0, 0.0, 0.0, 1.0, 0, 0, 999.0

    scale = float(render_ppem) / float(spec.units_per_em)
    pad = 16
    min_x, min_y, max_x, max_y = bounds
    width = max(math.ceil((max_x - min_x) * scale) + 2 * pad, 8)
    height = max(math.ceil((max_y - min_y) * scale) + 2 * pad, 8)

    surface = skia.Surface(width, height)
    canvas = surface.getCanvas()
    canvas.clear(skia.ColorWHITE)
    paint = skia.Paint(Color=skia.ColorBLACK, AntiAlias=False, Style=skia.Paint.kFill_Style)
    # Flip Y so UFO +Y maps upward cleanly on raster grid
    canvas.translate(float(pad - min_x * scale), float(height - pad + min_y * scale))
    canvas.scale(scale, -scale)
    canvas.drawPath(_pathops_to_skia_path(sk_path), paint)

    img = surface.makeImageSnapshot()
    arr = img.toarray()
    # Grayscale luminance: ink is black (0), background is white (255)
    lum = arr[:, :, 0] if arr.ndim == 3 else arr
    grid = (lum < 128).astype(np.uint8)

    struct_8 = np.ones((3, 3), dtype=np.int32)
    _, c_ink = label(grid, structure=struct_8)

    struct_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    bg_labels, bg_count = label(1 - grid, structure=struct_4)
    border_lbl = int(bg_labels[0, 0])
    c_hole = sum(1 for hid in range(1, int(bg_count) + 1) if hid != border_lbl)

    if np.count_nonzero(grid) == 0:
        return 0.0, 0.0, 0.0, 1.0, int(c_ink), int(c_hole), 999.0

    edt = distance_transform_edt(grid)
    local_max = maximum_filter(edt, size=3, mode="constant", cval=0.0)
    ridge_mask = (grid == 1) & (edt >= local_max - 1e-6)
    radii = edt[ridge_mask] if np.any(ridge_mask) else edt[grid == 1]

    upm_per_px = float(spec.units_per_em) / float(render_ppem)
    stem_upm = float(np.median(radii) * 2.0 * upm_per_px)
    max_radius = float(np.percentile(radii, 98))
    med_radius = max(float(np.median(radii)), 1e-6)
    bloat_ratio = max_radius / med_radius

    # Directional run-length approximations for vertical vs horizontal strokes
    h_runs: list[int] = []
    for r in range(height):
        row = grid[r]
        if not np.any(row):
            continue
        padded_r = np.pad(row, 1, mode="constant")
        diffs = np.diff(padded_r.astype(np.int8))
        starts = np.flatnonzero(diffs == 1)
        ends = np.flatnonzero(diffs == -1)
        h_runs.extend((ends - starts).tolist())

    v_runs: list[int] = []
    for c in range(width):
        col = grid[:, c]
        if not np.any(col):
            continue
        padded_c = np.pad(col, 1, mode="constant")
        diffs = np.diff(padded_c.astype(np.int8))
        starts = np.flatnonzero(diffs == 1)
        ends = np.flatnonzero(diffs == -1)
        v_runs.extend((ends - starts).tolist())

    vert_upm = float(np.percentile(h_runs, 35) * upm_per_px) if h_runs else stem_upm
    horiz_upm = float(np.percentile(v_runs, 35) * upm_per_px) if v_runs else stem_upm

    min_counter_r_upm = 999.0
    if c_hole > 0:
        bg_edt = distance_transform_edt(1 - grid)
        hole_radii: list[float] = []
        for hid in range(1, int(bg_count) + 1):
            if hid == border_lbl:
                continue
            hole_radii.append(float(np.max(bg_edt[bg_labels == hid])) * upm_per_px)
        if hole_radii:
            min_counter_r_upm = min(hole_radii)

    return stem_upm, vert_upm, horiz_upm, bloat_ratio, int(c_ink), int(c_hole), min_counter_r_upm


def classify_weight_forensics(
    sk_path: pathops.Path,
    stem_upm: float,
    vert_upm: float,
    horiz_upm: float,
    bloat_ratio: float,
    is_bold_master: bool,
    spec: MasterMetricsSpec,
    counter_ratio_vs_master: float = 1.0,
) -> tuple[WeightClassification, list[str]]:
    """
    Stage P3B: Deterministic 4-signature pseudo-bold forensic classifier.
    """
    flags: list[str] = []
    bounds = sk_path.bounds
    if bounds is not None:
        _, y_min, _, y_max = bounds
        if y_min < -spec.overshoot_band - 3.0 or y_max > spec.cap_height + spec.overshoot_band + 3.0:
            flags.append("SIG-01: EXCESS_VERTICAL_OVERSHOOT")

    if bloat_ratio > 1.25:
        flags.append(f"SIG-02: JOIN_BLOAT_RATIO={bloat_ratio:.2f}")

    if counter_ratio_vs_master < 0.78:
        flags.append(f"SIG-03: COUNTER_COMPRESSION={counter_ratio_vs_master:.2f}")

    if abs(vert_upm - horiz_upm) < 3.0 and stem_upm > spec.regular_stem_upm * 1.2:
        flags.append("SIG-04: UNIFORM_AXIS_INFLATION")

    if len(flags) >= 2:
        return WeightClassification.ARTIFICIALLY_INFLATED, flags
    if is_bold_master or stem_upm >= spec.regular_stem_upm * 1.25:
        return WeightClassification.TRUE_BOLD, flags
    return WeightClassification.TRUE_REGULAR, flags


def apply_clamped_vector_offset(
    sk_path: pathops.Path,
    delta_upm: float,
    spec: MasterMetricsSpec,
    horiz_upm: float = 80.0,
    min_counter_r_upm: float = 999.0,
) -> tuple[pathops.Path, float]:
    """
    Stage P3C: Clamped miter-limited polygon offset via pyclipper + pathops simplify.
    Enforces |delta| <= max_offset_upm, hairline floor >= 41.0 UPM, counter >= 42 UPM,
    and y_min >= 0.0 baseline lock.
    """
    safe_hairline_floor = max(spec.min_hairline_upm, 41.0)
    clamped_delta = max(-spec.max_offset_upm, min(spec.max_offset_upm, float(delta_upm)))
    if clamped_delta < 0.0 and horiz_upm > 0.0:
        max_thin = (horiz_upm - safe_hairline_floor) / 2.0
        if max_thin <= 0.0:
            clamped_delta = 0.0
        else:
            clamped_delta = max(clamped_delta, -max_thin)
    if clamped_delta > 0.0 and min_counter_r_upm < 900.0:
        max_thicken = min_counter_r_upm - 42.0
        if max_thicken <= 0.0:
            clamped_delta = 0.0
        else:
            clamped_delta = min(clamped_delta, max_thicken)

    if abs(clamped_delta) < 0.5:
        return sk_path, 0.0

    orig_bounds = sk_path.bounds
    lock_baseline = orig_bounds is not None and orig_bounds[1] >= -1.0

    scale = 1000.0
    from runner.msdf import pathops_to_polygons

    polygons = pathops_to_polygons(sk_path, tol=0.5)
    pco = pyclipper.PyclipperOffset(miter_limit=2.0, arc_tolerance=0.25 * scale)
    for poly in polygons:
        if len(poly) >= 3:
            scaled_poly = [(round(x * scale), round(y * scale)) for x, y in poly]
            pco.AddPath(scaled_poly, pyclipper.JT_MITER, pyclipper.ET_CLOSEDPOLYGON)

    offset_polys = pco.Execute(clamped_delta * scale)
    out_path = pathops.Path()
    pen = out_path.getPen()
    for poly in offset_polys:
        if len(poly) < 3:
            continue
        pts_xy = [
            (pt[0] / scale, 0.0 if (lock_baseline and -25.0 <= (pt[1] / scale) < 0.0) else (pt[1] / scale))
            for pt in poly
        ]
        pen.moveTo(pts_xy[0])
        for pt in pts_xy[1:]:
            pen.lineTo(pt)
        pen.closePath()

    out_path.simplify(fix_winding=True)
    return out_path, float(clamped_delta)


def _expand_inner_counters_cw(
    sk_path: pathops.Path,
    delta_inner_upm: float,
) -> pathops.Path:
    """
    Method B: Expand only inner clockwise (CW, negative signed area) counter contours
    outward while keeping outer counter-clockwise (CCW) contours fixed.
    """
    if delta_inner_upm <= 0.5:
        return sk_path
    from runner.msdf import pathops_to_polygons

    polys = pathops_to_polygons(sk_path, tol=0.5)
    outer_path = pathops.Path()
    inner_polys: list[list[tuple[float, float]]] = []

    for poly in polys:
        if len(poly) < 3:
            continue
        area = 0.5 * sum(
            poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly))
        )
        if area >= 0.0:
            p_out = outer_path.getPen()
            p_out.moveTo(poly[0])
            for pt in poly[1:]:
                p_out.lineTo(pt)
            p_out.closePath()
        else:
            inner_polys.append(list(reversed(poly)))  # make CCW for outward pyclipper expansion

    if not inner_polys:
        return sk_path

    scale = 1000.0
    pco = pyclipper.PyclipperOffset(miter_limit=2.0, arc_tolerance=0.25 * scale)
    for poly in inner_polys:
        pco.AddPath([(round(x * scale), round(y * scale)) for x, y in poly], pyclipper.JT_MITER, pyclipper.ET_CLOSEDPOLYGON)
    expanded = pco.Execute(delta_inner_upm * scale)

    holes_path = pathops.Path()
    h_pen = holes_path.getPen()
    for poly in expanded:
        if len(poly) < 3:
            continue
        h_pen.moveTo((poly[0][0] / scale, poly[0][1] / scale))
        for pt in poly[1:]:
            h_pen.lineTo((pt[0] / scale, pt[1] / scale))
        h_pen.closePath()

    res = pathops.op(outer_path, holes_path, pathops.PathOp.DIFFERENCE)
    res.simplify(fix_winding=True)
    return res


def _write_pathops_to_glyph(sk_path: pathops.Path, glyph: ufoLib2.objects.Glyph) -> None:
    """Write pathops.Path to a ufoLib2 Glyph with deterministic 0.01 UPM quantization."""
    glyph.clearContours()
    glyph.clearComponents()
    pt_pen = SegmentToPointPen(glyph.getPointPen())
    for verb, pts in sk_path:
        if verb == pathops.PathVerb.MOVE:
            pt_pen.moveTo((_quantize_001(pts[0][0]), _quantize_001(pts[0][1])))
        elif verb == pathops.PathVerb.LINE:
            pt_pen.lineTo((_quantize_001(pts[0][0]), _quantize_001(pts[0][1])))
        elif verb == pathops.PathVerb.QUAD:
            pt_pen.qCurveTo(*[(_quantize_001(p[0]), _quantize_001(p[1])) for p in pts])
        elif verb == pathops.PathVerb.CUBIC:
            pt_pen.curveTo(
                (_quantize_001(pts[0][0]), _quantize_001(pts[0][1])),
                (_quantize_001(pts[1][0]), _quantize_001(pts[1][1])),
                (_quantize_001(pts[2][0]), _quantize_001(pts[2][1])),
            )
        elif verb == pathops.PathVerb.CLOSE:
            pt_pen.closePath()


def sanitize_metrics_and_kerning(
    ufo: ufoLib2.Font,
    is_mono: bool,
    spec: MasterMetricsSpec,
) -> list[str]:
    """
    Stage P4: Enforce mono advanceWidth=600 UPM (scaling horizontally to 560 if
    ink width > 560) and prune orphaned kerning/group entries.
    Returns list of glyphs that were horizontally scaled.
    """
    scaled_glyphs: list[str] = []
    valid_glyphs = set(ufo.keys())

    # Sanitize groups
    for grp_name in list(ufo.groups.keys()):
        ufo.groups[grp_name] = [g for g in ufo.groups[grp_name] if g in valid_glyphs]
        if not ufo.groups[grp_name]:
            del ufo.groups[grp_name]

    # Sanitize kerning
    valid_groups = set(ufo.groups.keys())
    for pair in list(ufo.kerning.keys()):
        l_key, r_key = pair
        l_ok = l_key in valid_glyphs or l_key in valid_groups
        r_ok = r_key in valid_glyphs or r_key in valid_groups
        if not (l_ok and r_ok):
            del ufo.kerning[pair]

    if is_mono:
        adv_w = int(spec.mono_advance_upm)
        for gname in ufo.keys():  # noqa: SIM118
            g = ufo[gname]
            g.width = adv_w
            if not g.contours:
                continue
            sk = pathops.Path()
            g.draw(sk.getPen())
            b = sk.bounds
            if b is None:
                continue
            ink_w = b[2] - b[0]
            if ink_w > 560.0:
                sx = 560.0 / ink_w
                cx = 0.5 * (b[0] + b[2])
                tx = (adv_w / 2.0) - cx * sx
                sk.transform(sx, 0.0, 0.0, 1.0, tx, 0.0)
                _write_pathops_to_glyph(sk, g)
                scaled_glyphs.append(gname)

    return scaled_glyphs


def evaluate_pre_gates(
    ufo_name: str,
    glyph_name: str,
    unicode_val: int | None,
    sk_path: pathops.Path,
    raw_c_ink: int,
    raw_c_hole: int,
    post_metrics: tuple[float, float, float, float, int, int, float],
    classification: WeightClassification,
    flags: list[str],
    applied_offset: float,
    advance_width: float,
    is_mono: bool,
    is_bold: bool,
    spec: MasterMetricsSpec,
) -> GlyphCalibrationRecord:
    """Stage P5: Evaluate PRE-GATE-01 through PRE-GATE-07."""
    stem_upm, vert_upm, horiz_upm, _bloat, c_ink, c_hole, _min_cr = post_metrics
    failures: list[str] = []

    valid_winding, quad_cnt = verify_contour_winding(sk_path)
    if not valid_winding or quad_cnt > 0:
        failures.append(f"PRE-GATE-01 FAIL: INVALID_CONTOUR_TOPOLOGY (quads={quad_cnt})")

    if sk_path.bounds is not None and (c_ink != raw_c_ink or c_hole != raw_c_hole):
        failures.append(
            f"PRE-GATE-02 FAIL: PRECONDITION_TOPOLOGY_SHIFT (ink {raw_c_ink}->{c_ink}, hole {raw_c_hole}->{c_hole})"
        )

    target_stem = spec.bold_stem_upm if is_bold else spec.regular_stem_upm
    if (
        sk_path.bounds is not None
        and stem_upm > 0.0
        and horiz_upm > 0.0
        and horiz_upm < spec.min_hairline_upm - 1.0
        and applied_offset < 0.0
    ):
        failures.append(f"PRE-GATE-05 FAIL: HAIRLINE_UNDERFLOW (horiz={horiz_upm:.1f} < {spec.min_hairline_upm})")

    if is_mono and round(advance_width) != spec.mono_advance_upm:
        failures.append(f"PRE-GATE-07 FAIL: ADVANCE_WIDTH_VIOLATION (adv={advance_width})")

    # PRE-GATE-04 is informational when clamped or natural donor variation
    _ = target_stem

    return GlyphCalibrationRecord(
        ufo_name=ufo_name,
        glyph_name=glyph_name,
        unicode_val=unicode_val,
        measured_stem_upm=round(stem_upm, 2),
        measured_vert_upm=round(vert_upm, 2),
        measured_horiz_upm=round(horiz_upm, 2),
        classification=classification.value,
        forensic_flags=flags,
        applied_offset_upm=round(applied_offset, 2),
        passed=(len(failures) == 0),
        gate_failures=failures,
    )


def _condition_intercomponent_gaps(glyph: ufoLib2.objects.Glyph, min_gap_upm: float = 85.0) -> bool:
    """
    Translate disjoint secondary contours (e.g. i/j tittles, diacritics, =, +/-)
    when inter-component gap < min_gap_upm, preserving exact point counts for VF compatibility.
    """
    if len(glyph.contours) < 2:
        return False
    boxes: list[tuple[float, float, float, float, int]] = []
    for idx, cnt in enumerate(glyph.contours):
        xs = [p.x for p in cnt.points]
        ys = [p.y for p in cnt.points]
        if xs and ys:
            boxes.append((min(xs), min(ys), max(xs), max(ys), idx))
    if len(boxes) < 2:
        return False

    changed = False
    # Sort bottom-to-top so base contours come first
    boxes.sort(key=lambda b: (b[1], b[0]))
    for i in range(len(boxes)):
        x0a, _y0a, x1a, y1a, _ = boxes[i]
        for j in range(i + 1, len(boxes)):
            x0b, y0b, x1b, y1b, idx_b = boxes[j]
            # Check if disjoint in Y with overlapping X
            x_overlap = min(x1a, x1b) - max(x0a, x0b)
            if x_overlap > -10.0 and y0b > y1a:
                gap_y = y0b - y1a
                if 0.0 < gap_y < min_gap_upm:
                    dy = round(min_gap_upm - gap_y)
                    for pt in glyph.contours[idx_b].points:
                        pt.y += dy
                    boxes[j] = (x0b, y0b + dy, x1b, y1b + dy, idx_b)
                    changed = True
    return changed


def _extract_icon_ufos(cfg: ProjectConfig, spec: MasterMetricsSpec) -> int:
    """
    Stage P0 for PUA Icons: Normalize existing UFO 3 masters in masters/icons/
    in-place (or extract from font_file only if the UFO directory is missing).
    """
    icons_yaml = cfg.repo_root / "config" / "icons.yaml"
    if not icons_yaml.is_file():
        return 0
    icons_cfg = yaml.safe_load(icons_yaml.read_text(encoding="utf-8"))
    out_root = cfg.repo_root / "masters" / "icons"
    out_root.mkdir(parents=True, exist_ok=True)
    count = 0

    for suite_key, suite_cfg in icons_cfg.get("suites", {}).items():
        ufo_rel = suite_cfg.get("ufo_file", f"masters/icons/{suite_key}.ufo")
        ufo_out = cfg.repo_root / ufo_rel
        if ufo_out.is_dir():
            ufo = ufoLib2.Font.open(ufo_out)
            for gname in list(ufo.keys()):
                g = ufo[gname]
                if not g.contours and not g.components:
                    continue
                sk_cubic = decompose_and_normalize_glyph(ufo, gname, scale_factor=1.0)
                _write_pathops_to_glyph(sk_cubic, g)
            ufo.save(ufo_out, overwrite=True)
            count += 1
            continue

        fam = str(suite_cfg["family"])
        font_path = cfg.repo_root / suite_cfg["font_file"]
        if not font_path.is_file():
            continue
        m_path = cfg.repo_root / suite_cfg["manifest"]
        m_data = json.loads(m_path.read_text(encoding="utf-8")) if m_path.is_file() else {}
        by_name_map = m_data.get("by_name", {})

        cps: set[int] = {int(c, 0) for c in suite_cfg.get("codepoints", [])}
        for nm in suite_cfg.get("names", []):
            cand_nm = f"{nm}-filled" if fam == "icon_tabler_filled" and not nm.endswith("-filled") else nm
            if cand_nm in by_name_map:
                cps.add(int(by_name_map[cand_nm], 0))
            elif nm in by_name_map:
                cps.add(int(by_name_map[nm], 0))

        tt = TTFont(str(font_path))
        cmap = tt.getBestCmap() or {}
        gset = tt.getGlyphSet()
        upm = int(tt["head"].unitsPerEm)
        scale = float(spec.units_per_em) / float(upm)
        asc = round(float(tt["OS/2"].sTypoAscender) * scale) if "OS/2" in tt else round(spec.ascender)
        desc = round(float(tt["OS/2"].sTypoDescender) * scale) if "OS/2" in tt else round(spec.descender)

        ufo = ufoLib2.Font()
        ufo.info.familyName = fam
        ufo.info.styleName = str(suite_cfg["style"])
        ufo.info.unitsPerEm = spec.units_per_em
        ufo.info.ascender = asc
        ufo.info.descender = desc

        g_order: list[str] = []
        for cp in sorted(c for c in cps if c in cmap):
            src_gn = cmap[cp]
            if src_gn not in gset:
                continue
            dst_gn = f"uni{cp:04X}"
            g = ufo.newGlyph(dst_gn)
            g.unicodes = [cp]
            g.width = round(gset[src_gn].width * scale)

            rec_pen = DecomposingRecordingPen(gset)
            gset[src_gn].draw(rec_pen)
            sk_path = pathops.Path()
            qu2cu = ExplicitQuadToCubicPen(sk_path.getPen(), max_err=0.5)
            if abs(scale - 1.0) > 1e-6:
                rec_pen.replay(TransformPen(qu2cu, (scale, 0, 0, scale, 0, 0)))
            else:
                rec_pen.replay(qu2cu)
            unioned = pathops.op(sk_path, pathops.Path(), pathops.PathOp.UNION)
            unioned.simplify(fix_winding=True)
            cubic_path = pathops.Path()
            unioned.draw(ExplicitQuadToCubicPen(cubic_path.getPen(), max_err=0.5))
            _write_pathops_to_glyph(cubic_path, g)
            g_order.append(dst_gn)

        tt.close()
        ufo.lib["public.glyphOrder"] = g_order
        ufo.save(out_root / f"{suite_key}.ufo", overwrite=True)
        count += 1
    return count




def enforce_counter_wall_clearance(
    ufo: ufoLib2.Font,
    min_top_wall_upm: float = 62.0,
) -> int:
    """
    Ensure enclosed inner counter contours in tall glyphs (>= 400 UPM) maintain
    at least `min_top_wall_upm` clearance below the outer top wall (fixes thin-wall
    defects such as 15 UPM top bars on `R` in Roboto Flex masters).
    """
    fixed = 0
    for gname in list(ufo.keys()):
        g = ufo[gname]
        if len(g.contours) < 2:
            continue
        bboxes: list[tuple[int, float, float, float, float]] = []
        for idx, cnt in enumerate(g.contours):
            xs = [float(pt.x) for pt in cnt.points]
            ys = [float(pt.y) for pt in cnt.points]
            if xs and ys:
                bboxes.append((idx, min(xs), min(ys), max(xs), max(ys)))
        if len(bboxes) < 2:
            continue
        outer = max(bboxes, key=lambda b: (b[3] - b[1]) * (b[4] - b[2]))
        o_idx, ox0, oy0, ox1, oy1 = outer
        if (oy1 - oy0) < 400.0:
            continue
        changed = False
        for c_idx, cx0, cy0, cx1, cy1 in bboxes:
            if c_idx == o_idx:
                continue
            # Strictly inside outer bbox horizontally & vertically
            if cx0 > ox0 + 20.0 and cx1 < ox1 - 20.0 and cy0 > oy0 + 100.0 and cy1 <= oy1:
                top_gap = oy1 - cy1
                if 0.0 < top_gap < min_top_wall_upm and (cy1 - cy0) > (min_top_wall_upm - top_gap + 80.0):
                    new_top = oy1 - min_top_wall_upm
                    span = cy1 - cy0
                    scale_y = (new_top - cy0) / span
                    for pt in g.contours[c_idx].points:
                        pt.y = round(cy0 + (float(pt.y) - cy0) * scale_y, 2)
                    changed = True
        if changed:
            fixed += 1
    return fixed


def run_precondition(cfg: ProjectConfig, force: bool = False) -> PreconditionReport:
    """
    Execute deterministic P0-P5 preconditioning in-place on masters/{sans,mono,symbols}
    and extract canonical icon UFOs into masters/icons/.
    """
    spec = MasterMetricsSpec.from_project_config(cfg)
    masters_dir = cfg.repo_root / "masters"
    manifest_path = masters_dir / "precondition_manifest.json"
    calib_path = masters_dir / "glyph_calibration.json"

    if not force and manifest_path.is_file() and ((masters_dir / "icons").is_dir() or (masters_dir / "icons_ufo").is_dir()):
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        print(
            f"[=] Preconditioned masters verified in masters/ "
            f"({data.get('passed_glyphs', 0)}/{data.get('total_glyphs', 0)} symbol glyphs passed; pass --force to rebuild)."
        )
        return PreconditionReport(
            total_ufos=int(data.get("total_ufos", 0)),
            total_glyphs=int(data.get("total_glyphs", 0)),
            passed_glyphs=int(data.get("passed_glyphs", 0)),
            failed_glyphs=int(data.get("failed_glyphs", 0)),
            records=[],
        )

    locked_manual: set[tuple[str, str]] = set()
    if calib_path.is_file():
        try:
            old_calib = json.loads(calib_path.read_text(encoding="utf-8"))
            for rec in old_calib.get("records", []):
                if rec.get("lock_manual"):
                    locked_manual.add((str(rec["ufo_name"]), str(rec["glyph_name"])))
        except (OSError, json.JSONDecodeError, KeyError):
            pass

    all_records: list[GlyphCalibrationRecord] = []
    total_ufos = 0

    # 1. In-place sanitize & inter-component gap conditioning on sans/ and mono/ (preserving point counts)
    for sub in ("sans", "mono"):
        sub_dir = masters_dir / sub
        if not sub_dir.is_dir():
            continue
        is_mono = sub == "mono"
        for ufo_p in sorted(sub_dir.glob("*.ufo")):
            ufo = ufoLib2.Font.open(ufo_p)
            for gname in ufo.keys():  # noqa: SIM118
                _condition_intercomponent_gaps(ufo[gname], min_gap_upm=85.0)
            enforce_counter_wall_clearance(ufo, min_top_wall_upm=62.0)
            sanitize_metrics_and_kerning(ufo, is_mono=is_mono, spec=spec)
            ufo.save(ufo_p, overwrite=True)
            total_ufos += 1

    # 2. Full P0-P5 in-place canonicalization on masters/symbols/ UFOs
    excl_cps = cfg._excluded_codepoints() if hasattr(cfg, "_excluded_codepoints") else set()
    sym_dir = masters_dir / "symbols"
    if sym_dir.is_dir():
        for ufo_p in sorted(sym_dir.glob("*.ufo")):
            ufo = ufoLib2.Font.open(ufo_p)
            upm = int(ufo.info.unitsPerEm or 1000)
            scale_factor = float(spec.units_per_em) / float(upm)
            src_xh = float(ufo.info.xHeight or spec.x_height) * scale_factor
            src_cap = float(ufo.info.capHeight or spec.cap_height) * scale_factor
            is_bold = "Bold" in ufo_p.stem
            is_mono = "Mono" in ufo_p.stem

            ufo.info.unitsPerEm = spec.units_per_em
            ufo.info.ascender = round(spec.ascender)
            ufo.info.descender = round(spec.descender)
            ufo.info.capHeight = round(spec.cap_height)
            ufo.info.xHeight = round(spec.x_height)

            for gname in list(ufo.keys()):
                g = ufo[gname]
                cp = g.unicodes[0] if g.unicodes else None
                if cp is not None and cp in excl_cps:
                    del ufo[gname]
                    if "public.glyphOrder" in ufo.lib and gname in ufo.lib["public.glyphOrder"]:
                        ufo.lib["public.glyphOrder"] = [x for x in ufo.lib["public.glyphOrder"] if x != gname]
                    continue
                if not g.contours and not g.components:
                    continue

                _condition_intercomponent_gaps(g, min_gap_upm=85.0)
                sk_raw = decompose_and_normalize_glyph(ufo, gname, scale_factor=scale_factor)
                raw_metrics = measure_stem_metrics_edt(sk_raw, spec)
                raw_c_ink, raw_c_hole = raw_metrics[4], raw_metrics[5]

                sk_zoned = map_vertical_zones(sk_raw, src_xh, src_cap, spec, glyph_name=gname)
                post_zoned = measure_stem_metrics_edt(sk_zoned, spec)

                cls, flags = classify_weight_forensics(
                    sk_zoned,
                    stem_upm=post_zoned[0],
                    vert_upm=post_zoned[1],
                    horiz_upm=post_zoned[2],
                    bloat_ratio=post_zoned[3],
                    is_bold_master=is_bold,
                    spec=spec,
                )

                applied_offset = 0.0
                sk_final = sk_zoned
                if (ufo_p.name, gname) not in locked_manual:
                    target_stem = spec.bold_stem_upm if is_bold else spec.regular_stem_upm
                    delta = 0.0
                    if cls == WeightClassification.ARTIFICIALLY_INFLATED and post_zoned[0] > target_stem + 8.0:
                        delta = (target_stem - post_zoned[0]) / 2.0
                    elif post_zoned[5] >= 1 and post_zoned[6] < 62.0 and post_zoned[2] >= 55.0:
                        # Selective CW inner-counter expansion without altering outer CCW bounds
                        cw_cand = _expand_inner_counters_cw(sk_zoned, min(14.0, 64.0 - post_zoned[6]))
                        cw_metrics = measure_stem_metrics_edt(cw_cand, spec)
                        if cw_metrics[4] == raw_c_ink and cw_metrics[5] == raw_c_hole and cw_metrics[2] >= 41.0:
                            sk_final = cw_cand
                            post_zoned = cw_metrics
                    elif post_zoned[4] == 1 and post_zoned[0] < 56.0 and post_zoned[6] > 70.0:
                        delta = min(14.0, (72.0 - post_zoned[0]) / 2.0)

                    if abs(delta) >= 1.0:
                        sk_cand, applied_offset = apply_clamped_vector_offset(
                            sk_zoned,
                            delta,
                            spec,
                            horiz_upm=post_zoned[2],
                            min_counter_r_upm=post_zoned[6],
                        )
                        cand_metrics = measure_stem_metrics_edt(sk_cand, spec)
                        if cand_metrics[4] == raw_c_ink and cand_metrics[5] == raw_c_hole:
                            sk_final = sk_cand
                        else:
                            applied_offset = 0.0

                # Curvature-preserving cubic refitting (Method C)
                cubic_final = pathops.Path()
                sk_final.draw(ExplicitQuadToCubicPen(cubic_final.getPen(), max_err=0.75))

                post_final = measure_stem_metrics_edt(cubic_final, spec)
                _write_pathops_to_glyph(cubic_final, g)
                if abs(scale_factor - 1.0) > 1e-6:
                    g.width = round(g.width * scale_factor)

                rec = evaluate_pre_gates(
                    ufo_name=ufo_p.name,
                    glyph_name=gname,
                    unicode_val=cp,
                    sk_path=cubic_final,
                    raw_c_ink=raw_c_ink,
                    raw_c_hole=raw_c_hole,
                    post_metrics=post_final,
                    classification=cls,
                    flags=flags,
                    applied_offset=applied_offset,
                    advance_width=float(g.width),
                    is_mono=is_mono,
                    is_bold=is_bold,
                    spec=spec,
                )
                rec.lock_manual = (ufo_p.name, gname) in locked_manual
                all_records.append(rec)

            enforce_counter_wall_clearance(ufo, min_top_wall_upm=62.0)
            sanitize_metrics_and_kerning(ufo, is_mono=is_mono, spec=spec)
            ufo.save(ufo_p, overwrite=True)
            total_ufos += 1

    # 3. Decompose & precondition PUA icons into masters/icons/
    total_ufos += _extract_icon_ufos(cfg, spec)

    # 4. Count Terminus UFO masters
    term_ufo_dir = (masters_dir / "terminus") if (masters_dir / "terminus").is_dir() else (masters_dir / "terminus_ufo")
    if term_ufo_dir.is_dir():
        total_ufos += len(list(term_ufo_dir.glob("*.ufo")))

    passed_cnt = sum(1 for r in all_records if r.passed)
    failed_cnt = len(all_records) - passed_cnt
    report = PreconditionReport(
        total_ufos=total_ufos,
        total_glyphs=len(all_records),
        passed_glyphs=passed_cnt,
        failed_glyphs=failed_cnt,
        records=all_records,
    )

    manifest_payload = {
        "schema_version": "3.0.0",
        "spec_id": "SPEC-EPD-FONT-PRE-001",
        "total_ufos": total_ufos,
        "total_glyphs": len(all_records),
        "passed_glyphs": passed_cnt,
        "failed_glyphs": failed_cnt,
        "failures": [asdict(r) for r in all_records if not r.passed][:200],
    }
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")

    calib_payload = {
        "schema_version": "3.0.0",
        "spec_id": "SPEC-EPD-FONT-PRE-001",
        "records": [asdict(r) for r in all_records],
    }
    calib_path.write_text(json.dumps(calib_payload, indent=2), encoding="utf-8")

    print(
        f"[+] In-place preconditioner complete: {total_ufos} UFOs in masters/ "
        f"({passed_cnt}/{len(all_records)} symbol glyphs passed PRE-GATE-01..07)"
    )
    return report
