"""Stage 1: 8x affine grid-fit alignment, unbiased coverage, and explicit aperture extraction."""

from __future__ import annotations

__all__ = [
    "AlignOptions",
    "AlignedDonor",
    "EmptyDonorRasterError",
    "affine_grid_fit_8x",
    "align_donor_glyph",
    "compute_aperture_mask",
    "required_min_ink_width",
]

import hashlib
from dataclasses import dataclass
from typing import TYPE_CHECKING

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull, QhullError

from epd_v5.config import (
    OPEN_GLYPHS,
    SDF_SCALE_FACTOR,
    SINGLE_COUNTER_GLYPHS,
    SUPERSAMPLE,
    SYMMETRIC_CENTER_STEM_GLYPHS,
    THREE_STEM_GLYPHS,
    StyleSpec,
)
from epd_v5.topology import count_topology

if TYPE_CHECKING:
    from pathlib import Path

    from numpy.typing import NDArray

GRAYSCALE_MIDPOINT = 128
MIN_HULL_POINTS = 3
BAY_COVERAGE_THRESHOLD = 0.55
BAY_MAX_INK_COVERAGE = 0.15
SMALL_PARITY_MAX_SIZE_PX = 14


class EmptyDonorRasterError(ValueError):
    """Raised when a donor TTF glyph renders with zero ink pixels."""

    def __init__(self, ch: str, size_px: int, font_name: str) -> None:
        """Initialize the error with the glyph, strike size, and font filename."""
        super().__init__(
            f"Empty donor raster for {ch!r} at {size_px} px in {font_name}"
        )


@dataclass(frozen=True, slots=True)
class AlignOptions:
    """Optional alignment controls for Stage 1 donor rasterization."""

    pad_px: int = 2
    grid_fit: bool = True
    horiz_dilate_8x: int = 0


@dataclass(frozen=True, slots=True)
class AlignedDonor:
    """Subpixel-aligned donor glyph features ready for Stage 2 CP-SAT solving."""

    ch: str
    size_px: int
    w_obj: NDArray[np.int32]  # unbiased (cov - cov_threshold)*1000 / SDF*1000
    cov_lo: NDArray[np.float32]  # [0, 1] pixel area coverage
    aperture_mask: NDArray[np.bool_]  # protected concave open bays
    sdf_hash: str
    raw_bmp: NDArray[np.uint8]
    ofs_y: int  # crop top relative to Pillow origin_y
    donor_baseline_row: int  # row index in cell corresponding to font baseline
    phase_sharpness: float  # [0, 1] higher = cleaner stroke alignment to integer grid
    donor_fg: int
    donor_bg: int
    donor_hole_masks: tuple[NDArray[np.float32], ...]


def required_min_ink_width(ch: str, style: StyleSpec) -> int | None:
    """Return minimum physical ink width required for 3-stem glyphs to avoid stem/gap collapse."""
    if ch in THREE_STEM_GLYPHS:
        return 3 * style.w_stem_min + 2
    return None


def affine_grid_fit_8x(
    hi_ink_slice: NDArray[np.bool_],
    *,
    ss: int = SUPERSAMPLE,
    min_w_px: int | None = None,
    target_w_parity: int | None = None,
    pad_px: int = 2,
) -> NDArray[np.bool_]:
    """Snap a tight 8x ink slice to exact integer pixel bounds (target_w*ss x target_h*ss) via bicubic resample.

    Eliminates subpixel boundary straddling on outer vertical walls (a, s) and arch tops (m)
    without shrinking 2 px / 3 px stems onto 1 px columns. When `target_w_parity` is set
    (0 = even, 1 = odd), symmetric center-stem glyphs align to matching grid parity.
    """
    hi_h, hi_w = hi_ink_slice.shape
    target_h_px = max(1, round(hi_h / float(ss)))
    target_w_px = max(1, round(hi_w / float(ss)))
    if min_w_px is not None:
        target_w_px = max(target_w_px, min_w_px)
    if target_w_parity is not None and (target_w_px % 2) != target_w_parity:
        target_w_px += 1

    pil_ink = Image.fromarray((hi_ink_slice.astype(np.uint8) * 255), mode="L")
    fitted = pil_ink.resize(
        (target_w_px * ss, target_h_px * ss), resample=Image.Resampling.BICUBIC
    )
    fitted_bool = np.asarray(fitted, dtype=np.uint8) >= GRAYSCALE_MIDPOINT
    return np.pad(
        fitted_bool,
        ((pad_px * ss, pad_px * ss), (pad_px * ss, pad_px * ss)),
        mode="constant",
        constant_values=False,
    )


def compute_aperture_mask(
    hi_mask: NDArray[np.bool_],
    hi_hole_labels: NDArray[np.int32],
    cov_lo: NDArray[np.float32],
    *,
    ss: int = SUPERSAMPLE,
) -> NDArray[np.bool_]:
    """Detect concave open bays (convex_hull & ~ink & ~enclosed_holes) to prevent V-bay/hook fills."""
    out_h, out_w = cov_lo.shape
    pts = np.argwhere(hi_mask)
    if len(pts) < MIN_HULL_POINTS:
        return np.zeros((out_h, out_w), dtype=bool)
    try:
        hull = ConvexHull(pts)
    except QhullError:
        return np.zeros((out_h, out_w), dtype=bool)

    hi_h, hi_w = hi_mask.shape
    hull_img = Image.new("L", (hi_w, hi_h), 0)
    poly = [(float(pts[v, 1]), float(pts[v, 0])) for v in hull.vertices]
    ImageDraw.Draw(hull_img).polygon(poly, fill=1)
    hull_mask = np.asarray(hull_img, dtype=bool)

    open_bays = hull_mask & (~hi_mask) & (hi_hole_labels == 0)
    n_bays, bay_labels = cv2.connectedComponents(
        open_bays.astype(np.uint8), connectivity=4
    )
    keep_bays = np.zeros_like(open_bays)
    min_bay_area = max(32, 2 * ss * ss)
    for bid in range(1, int(n_bays)):
        comp = bay_labels == bid
        if int(np.sum(comp)) >= min_bay_area:
            keep_bays |= comp

    bay_cov = keep_bays.reshape(out_h, ss, out_w, ss).mean(axis=(1, 3))
    mask = (bay_cov >= BAY_COVERAGE_THRESHOLD) & (cov_lo <= BAY_MAX_INK_COVERAGE)
    return np.asarray(mask, dtype=np.bool_)


def _render_donor_8x(
    ttf_path: Path,
    ch: str,
    size_px: int,
    *,
    ss: int,
    horiz_dilate_8x: int,
) -> tuple[NDArray[np.bool_], ImageFont.FreeTypeFont, int, int, int, int]:
    """Render an 8x donor glyph canvas with optional 1D horizontal dilation."""
    hi_font = ImageFont.truetype(str(ttf_path), size=size_px * ss)
    lo_font = ImageFont.truetype(str(ttf_path), size=size_px)
    canvas_w = max(size_px * 3, 48)
    canvas_h = max(size_px * 3, 48)
    origin_x, origin_y = size_px, size_px

    hi_img = Image.new("L", (canvas_w * ss, canvas_h * ss), 255)
    ImageDraw.Draw(hi_img).text(
        (origin_x * ss, origin_y * ss), ch, font=hi_font, fill=0
    )
    hi_arr = np.asarray(hi_img, dtype=np.uint8) < GRAYSCALE_MIDPOINT

    if horiz_dilate_8x > 0:
        # Pure 1D horizontal dilation at 8x: thickens vertical stems only (0 vertical growth)
        kernel = np.ones((1, horiz_dilate_8x), dtype=np.uint8)
        hi_arr = cv2.dilate(hi_arr.astype(np.uint8), kernel, iterations=1) > 0
    return hi_arr, lo_font, canvas_w, canvas_h, origin_x, origin_y


def _extract_donor_topology(
    hi_aligned: NDArray[np.bool_],
    ch: str,
    *,
    out_h: int,
    out_w: int,
    ss: int,
) -> tuple[int, int, NDArray[np.int32], tuple[NDArray[np.float32], ...]]:
    """Extract donor foreground/hole topology and low-res hole coverage masks."""
    donor_fg, donor_bg, _, hi_hole_labels = count_topology(hi_aligned)
    if ch in OPEN_GLYPHS:
        donor_bg = 0
    elif ch in SINGLE_COUNTER_GLYPHS and ch != "0":
        donor_bg = min(donor_bg, 1)

    donor_holes = tuple(
        (hi_hole_labels == hid)
        .reshape(out_h, ss, out_w, ss)
        .mean(axis=(1, 3))
        .astype(np.float32)
        for hid in range(1, donor_bg + 1)
    )
    return donor_fg, donor_bg, hi_hole_labels, donor_holes


def _compute_sdf_weights(
    hi_aligned: NDArray[np.bool_],
    cov_lo: NDArray[np.float32],
    style: StyleSpec,
    *,
    ss: int,
) -> NDArray[np.int32]:
    """Compute int32 unbiased coverage/SDF objective weights for Stage 2 solving."""
    sdf_hi = np.where(
        hi_aligned,
        distance_transform_edt(hi_aligned) - 0.5,
        -(distance_transform_edt(~hi_aligned) - 0.5),
    ) / float(ss)
    sdf_lo = sdf_hi[ss // 2 :: ss, ss // 2 :: ss]
    w_combined = np.where(
        cov_lo > 0.0,
        (cov_lo - style.cov_threshold) * float(SDF_SCALE_FACTOR),
        sdf_lo * float(SDF_SCALE_FACTOR),
    )
    return np.asarray(np.rint(w_combined), dtype=np.int32)


def align_donor_glyph(
    ttf_path: Path,
    ch: str,
    size_px: int,
    *,
    style: StyleSpec,
    options: AlignOptions | None = None,
) -> AlignedDonor:
    """Render 8x TTF, apply optional horizontal dilation and affine grid-fit, and extract coverage & apertures."""
    opts = options or AlignOptions()
    ss = SUPERSAMPLE
    hi_arr, lo_font, canvas_w, canvas_h, origin_x, origin_y = _render_donor_8x(
        ttf_path, ch, size_px, ss=ss, horiz_dilate_8x=opts.horiz_dilate_8x
    )
    ascent_px, _ = lo_font.getmetrics()
    ys, xs = np.where(hi_arr)
    if len(ys) == 0:
        raise EmptyDonorRasterError(ch, size_px, ttf_path.name)

    r0 = max(0, int(ys.min() // ss) - opts.pad_px)
    r1 = min(canvas_h, int(ys.max() // ss) + 1 + opts.pad_px)
    c0 = max(0, int(xs.min() // ss) - opts.pad_px)
    c1 = min(canvas_w, int(xs.max() // ss) + 1 + opts.pad_px)

    if opts.grid_fit:
        ink_slice = hi_arr[
            int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1
        ]
        # At <= 14 px, center stems target 2 px (even width) across all styles
        parity: int | None = (
            (0 if size_px <= SMALL_PARITY_MAX_SIZE_PX else (style.w_stem_min % 2))
            if ch in SYMMETRIC_CENTER_STEM_GLYPHS
            else None
        )
        hi_aligned = affine_grid_fit_8x(
            ink_slice,
            ss=ss,
            min_w_px=required_min_ink_width(ch, style),
            target_w_parity=parity,
            pad_px=opts.pad_px,
        )
    else:
        hi_aligned = hi_arr[r0 * ss : r1 * ss, c0 * ss : c1 * ss]

    out_h, out_w = hi_aligned.shape[0] // ss, hi_aligned.shape[1] // ss
    cov_lo = (
        hi_aligned.reshape(out_h, ss, out_w, ss).mean(axis=(1, 3)).astype(np.float32)
    )
    nonzero = max(1.0, float(np.sum(cov_lo > 0.0)))
    phase_sharpness = max(
        0.0, 1.0 - (float(np.sum(cov_lo * (1.0 - cov_lo))) / (0.25 * nonzero))
    )
    w_obj = _compute_sdf_weights(hi_aligned, cov_lo, style, ss=ss)

    donor_fg, donor_bg, hi_hole_labels, donor_holes = _extract_donor_topology(
        hi_aligned, ch, out_h=out_h, out_w=out_w, ss=ss
    )
    aperture_mask = compute_aperture_mask(hi_aligned, hi_hole_labels, cov_lo, ss=ss)

    lo_img = Image.new("1", (canvas_w, canvas_h), 1)
    lo_draw = ImageDraw.Draw(lo_img)
    lo_draw.fontmode = "1"
    lo_draw.text((origin_x, origin_y), ch, font=lo_font, fill=0)
    raw_bmp = (np.asarray(lo_img, dtype=np.uint8) == 0).astype(np.uint8)[r0:r1, c0:c1]

    return AlignedDonor(
        ch=ch,
        size_px=size_px,
        w_obj=w_obj,
        cov_lo=cov_lo,
        aperture_mask=aperture_mask,
        sdf_hash=hashlib.sha256(w_obj.tobytes()).hexdigest(),
        raw_bmp=raw_bmp,
        ofs_y=r0 - origin_y,
        donor_baseline_row=(origin_y + ascent_px) - r0,
        phase_sharpness=phase_sharpness,
        donor_fg=donor_fg,
        donor_bg=donor_bg,
        donor_hole_masks=donor_holes,
    )
