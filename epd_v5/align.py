"""Stage 1: Subpixel 4x4 phase alignment, unbiased coverage, and explicit aperture extraction."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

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

PHASE_SHIFTS: tuple[int, ...] = (0, 2, 4, 6)  # 0.00, 0.25, 0.50, 0.75 px at 8x


@dataclass(frozen=True)
class AlignedDonor:
    """Subpixel-aligned donor glyph features ready for Stage 2 CP-SAT solving."""

    ch: str
    size_px: int
    w_obj: np.ndarray          # int32: unbiased (cov - 0.50)*1000 inside/boundary, SDF*1000 exterior
    cov_lo: np.ndarray         # float32 [0, 1] pixel area coverage
    aperture_mask: np.ndarray  # bool: protected concave open bays (V-bays, descender bays)
    sdf_hash: str
    raw_bmp: np.ndarray
    ofs_y: int                 # crop top relative to Pillow origin_y
    donor_baseline_row: int    # row index in cell corresponding to font baseline
    phase_sharpness: float     # [0, 1] higher = cleaner stroke alignment to integer grid
    donor_fg: int
    donor_bg: int
    donor_hole_masks: tuple[np.ndarray, ...]


def required_min_ink_width(ch: str, style: StyleSpec) -> int | None:
    """Return minimum physical ink width required for 3-stem glyphs to avoid stem/gap collapse."""
    if ch in THREE_STEM_GLYPHS:
        return 3 * style.w_stem_min + 2
    return None


def affine_grid_fit_8x(
    hi_ink_slice: np.ndarray,
    ss: int = SUPERSAMPLE,
    min_w_px: int | None = None,
    target_w_parity: int | None = None,
    pad_px: int = 2,
) -> np.ndarray:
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
    fitted_bool = np.asarray(fitted, dtype=np.uint8) >= 128
    return np.pad(
        fitted_bool,
        ((pad_px * ss, pad_px * ss), (pad_px * ss, pad_px * ss)),
        mode="constant",
        constant_values=False,
    )


def compute_aperture_mask(
    hi_mask: np.ndarray,
    hi_hole_labels: np.ndarray,
    cov_lo: np.ndarray,
    ss: int = SUPERSAMPLE,
) -> np.ndarray:
    """Detect concave open bays (convex_hull & ~ink & ~enclosed_holes) to prevent V-bay/hook fills."""
    out_h, out_w = cov_lo.shape
    pts = np.argwhere(hi_mask)
    if len(pts) < 3:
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
    n_bays, bay_labels = cv2.connectedComponents(open_bays.astype(np.uint8), connectivity=4)
    keep_bays = np.zeros_like(open_bays)
    min_bay_area = max(32, 2 * ss * ss)
    for bid in range(1, int(n_bays)):
        comp = bay_labels == bid
        if int(np.sum(comp)) >= min_bay_area:
            keep_bays |= comp

    bay_cov = keep_bays.reshape(out_h, ss, out_w, ss).mean(axis=(1, 3))
    return (bay_cov >= 0.55) & (cov_lo <= 0.15)


def align_donor_glyph(
    ttf_path: Path,
    ch: str,
    size_px: int,
    style: StyleSpec,
    pad_px: int = 2,
    *,
    grid_fit: bool = True,
    horiz_dilate_8x: int = 0,
) -> AlignedDonor:
    """Render 8x TTF, run 4x4 subpixel phase alignment, and extract unbiased coverage & apertures."""
    ss = SUPERSAMPLE
    hi_font = ImageFont.truetype(str(ttf_path), size=size_px * ss)
    lo_font = ImageFont.truetype(str(ttf_path), size=size_px)
    ascent_px, _ = lo_font.getmetrics()

    canvas_w = max(size_px * 3, 48)
    canvas_h = max(size_px * 3, 48)
    origin_x = size_px
    origin_y = size_px

    hi_img = Image.new("L", (canvas_w * ss, canvas_h * ss), 255)
    ImageDraw.Draw(hi_img).text((origin_x * ss, origin_y * ss), ch, font=hi_font, fill=0)

    hi_arr = np.asarray(hi_img, dtype=np.uint8) < 128
    if horiz_dilate_8x > 0:
        # Pure 1D horizontal dilation at 8x: thickens vertical stems only (0 vertical growth)
        kernel = np.ones((1, horiz_dilate_8x), dtype=np.uint8)
        hi_arr = cv2.dilate(hi_arr.astype(np.uint8), kernel, iterations=1) > 0
    ys, xs = np.where(hi_arr)
    if len(ys) == 0:
        raise ValueError(f"Empty donor raster for {ch!r} at {size_px} px in {ttf_path.name}")

    r0 = max(0, int(ys.min() // ss) - pad_px)
    r1 = min(canvas_h, int(ys.max() // ss) + 1 + pad_px)
    c0 = max(0, int(xs.min() // ss) - pad_px)
    c1 = min(canvas_w, int(xs.max() // ss) + 1 + pad_px)

    # 8x affine grid-fit: snap tight ink bounds (x_min..x_max, y_min..y_max) onto exact
    # integer pixel boundaries (and guarantee 3*W_stem + 2 width for 3-stem glyphs m, w, M, W)
    if grid_fit:
        ink_slice = hi_arr[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]
        min_w = required_min_ink_width(ch, style)
        # At <= 14 px, center stems target 2 px (even width) across all styles;
        # odd parity at 12 px forces Bold T/Y/W center stems down to 1 px.
        if ch in SYMMETRIC_CENTER_STEM_GLYPHS:
            parity: int | None = 0 if size_px <= 14 else (style.w_stem_min % 2)
        else:
            parity = None
        hi_aligned = affine_grid_fit_8x(
            ink_slice, ss=ss, min_w_px=min_w, target_w_parity=parity, pad_px=pad_px
        )
    else:
        # Pure 8x upscale + threshold without affine grid-fit or parity nudging
        hi_aligned = hi_arr[r0 * ss : r1 * ss, c0 * ss : c1 * ss]
    out_h = hi_aligned.shape[0] // ss
    out_w = hi_aligned.shape[1] // ss

    cov_lo = hi_aligned.reshape(out_h, ss, out_w, ss).mean(axis=(1, 3)).astype(np.float32)
    nonzero = max(1.0, float(np.sum(cov_lo > 0.0)))
    blur = float(np.sum(cov_lo * (1.0 - cov_lo)))
    phase_sharpness = max(0.0, 1.0 - (blur / (0.25 * nonzero)))

    d_in = distance_transform_edt(hi_aligned) - 0.5
    d_out = distance_transform_edt(~hi_aligned) - 0.5
    sdf_hi = np.where(hi_aligned, d_in, -d_out) / float(ss)
    sdf_lo = sdf_hi[ss // 2 :: ss, ss // 2 :: ss]

    w_cov = (cov_lo - style.cov_threshold) * float(SDF_SCALE_FACTOR)
    w_combined = np.where(cov_lo > 0.0, w_cov, sdf_lo * float(SDF_SCALE_FACTOR))
    w_obj = np.rint(w_combined).astype(np.int32)
    sdf_hash = hashlib.sha256(w_obj.tobytes()).hexdigest()

    donor_fg, donor_bg, _, hi_hole_labels = count_topology(hi_aligned)
    if ch in OPEN_GLYPHS:
        donor_bg = 0
    elif ch in SINGLE_COUNTER_GLYPHS and ch != "0":
        donor_bg = min(donor_bg, 1)

    donor_holes: list[np.ndarray] = []
    for hid in range(1, donor_bg + 1):
        h_mask = hi_hole_labels == hid
        lo_cov = h_mask.reshape(out_h, ss, out_w, ss).mean(axis=(1, 3)).astype(np.float32)
        donor_holes.append(lo_cov)

    aperture_mask = compute_aperture_mask(hi_aligned, hi_hole_labels, cov_lo, ss=ss)

    # Reference raw 1-bpp bitmap for visual side-by-side comparison
    lo_img = Image.new("1", (canvas_w, canvas_h), 1)
    lo_draw = ImageDraw.Draw(lo_img)
    lo_draw.fontmode = "1"
    lo_draw.text((origin_x, origin_y), ch, font=lo_font, fill=0)
    raw_full = (np.asarray(lo_img, dtype=np.uint8) == 0).astype(np.uint8)
    raw_bmp = raw_full[r0:r1, c0:c1]

    ofs_y = r0 - origin_y
    donor_baseline_row = (origin_y + ascent_px) - r0

    return AlignedDonor(
        ch=ch,
        size_px=size_px,
        w_obj=w_obj,
        cov_lo=cov_lo,
        aperture_mask=aperture_mask,
        sdf_hash=sdf_hash,
        raw_bmp=raw_bmp,
        ofs_y=ofs_y,
        donor_baseline_row=donor_baseline_row,
        phase_sharpness=phase_sharpness,
        donor_fg=donor_fg,
        donor_bg=donor_bg,
        donor_hole_masks=tuple(donor_holes),
    )
