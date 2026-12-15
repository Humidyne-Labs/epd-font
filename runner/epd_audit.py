"""Shared EPD Topology & Recognition Auditor, Box Decomposition, and Proof Blitters."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

DESCENDER_CHARS: set[str] = set("gjpqy,;ç|") | {
    chr(cp)
    for cp in (
        0x00E7, 0x00F0, 0x00FD, 0x00FE, 0x00FF,
        0x03B2, 0x03B3, 0x03B6, 0x03B7, 0x03BC, 0x03BE, 0x03C1, 0x03C2, 0x03C6, 0x03C7, 0x03C8,
    )
}
BASELINE_SITTING_CHARS: set[str] = (
    (set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.") - {"Q"})
    | (set("abcdefghijklmnopqrstuvwxyz") - set("gjpqy"))
    | {chr(cp) for cp in range(0x00C0, 0x00D7) if cp != 0x00C7}
    | {chr(cp) for cp in range(0x00D8, 0x00DF)}
    | {chr(cp) for cp in range(0x00E0, 0x00F7) if cp not in (0x00E7, 0x00F0)}
    | {chr(cp) for cp in range(0x00F8, 0x00FD)}
    | {chr(cp) for cp in range(0x0391, 0x03A2)}
    | {chr(cp) for cp in range(0x03A3, 0x03AA)}
)
FLOATING_CENTERED_CHARS: set[str] = set("-=+*:°'\"^~±×÷≤≥≠←→↑↓")
PROFILE_B_MICRO_CHARS: set[str] = (
    {chr(cp) for cp in range(0x1D62, 0x1D66)}
    | {chr(cp) for cp in range(0x2070, 0x20A0)}
    | {chr(cp) for cp in (0x00AA, 0x00B0, 0x00B2, 0x00B3, 0x00B7, 0x00B9, 0x00BA, 0x00AB, 0x00BB, 0x00BC, 0x00BD, 0x00BE)}
)
PROFILE_B_DENSE_MICRO_CHARS: set[str] = set("$%¢℉℃Θ⇔≈")
CONFUSE_EXEMPT_PAIRS: set[tuple[str, str]] = {
    ("I", "l"), ("l", "I"),
    ("0", "O"), ("O", "0"),
}

_STRUCT_4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
_STRUCT_8 = np.ones((3, 3), dtype=np.int32)


@dataclass(frozen=True)
class InkBox:
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class CounterBox:
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class PlugPixel:
    x: int
    y: int
    cov: float


@dataclass(frozen=True)
class HoleSpec:
    hy: float
    hx: float
    mask: np.ndarray
    target_h: int


@dataclass
class MatrixFitStats:
    sx: float
    tx: float
    ty: float
    t_native_px: float
    delta_px: float
    crispness: float


@dataclass
class StrikeGlyph:
    char: str
    cap_px: int
    width: int
    height: int
    solve_mode: str
    bmp: np.ndarray
    ink_boxes: list[InkBox]
    counter_boxes: list[CounterBox]
    plugs_1px: list[PlugPixel]
    fit: MatrixFitStats
    audit: list[str]
    confused_with: str | None = None
    advance_px: int = 0
    ofs_x: int = 0
    headroom_px: int = 0

    def __post_init__(self) -> None:
        if self.advance_px <= 0:
            self.advance_px = self.width


def connected_components(mask: np.ndarray, connectivity: int = 4) -> tuple[np.ndarray, int]:
    """Label 4- or 8-connected components in a boolean bitmap."""
    struct = _STRUCT_8 if connectivity == 8 else _STRUCT_4
    labeled, cur = label(mask, structure=struct)
    return np.asarray(labeled, dtype=np.int32), int(cur)


def audit_bitmap(bmp: np.ndarray, allow_hairline: bool = False) -> list[str]:
    """Return local topology failure codes (empty list = strict Profile A PASS)."""
    if not np.any(bmp):
        return []
    fails: list[str] = []

    a, b = bmp[:-1, :-1], bmp[:-1, 1:]
    c, d = bmp[1:, :-1], bmp[1:, 1:]
    if np.any((a & ~b & ~c & d) | (~a & b & c & ~d)):
        fails.append("CHK")

    pad = np.pad(bmp, 1, constant_values=False)
    ortho = (
        pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1].astype(int)
        + pad[1:-1, :-2].astype(int) + pad[1:-1, 2:].astype(int)
    )
    if np.any(bmp & (ortho == 0)):
        fails.append("ISO")

    cores = a & b & c & d
    core_mask = np.zeros_like(bmp)
    core_mask[:-1, :-1] |= cores
    core_mask[:-1, 1:] |= cores
    core_mask[1:, :-1] |= cores
    core_mask[1:, 1:] |= cores

    if not allow_hairline:
        non_core = bmp & ~core_mask
        if np.any(non_core):
            nc_labels, nc_count = connected_components(non_core, connectivity=4)
            for cid in range(1, nc_count + 1):
                if int(np.sum(nc_labels == cid)) >= 2:
                    fails.append("HLN")
                    break

        bg_pad = np.pad(~bmp, 1, constant_values=True)
        bg_labels, bg_count = connected_components(bg_pad, connectivity=8)
        for hid in range(2, bg_count + 1):
            hole = bg_labels[1:-1, 1:-1] == hid
            has_2x2 = np.any(hole[:-1, :-1] & hole[:-1, 1:] & hole[1:, :-1] & hole[1:, 1:])
            if not has_2x2:
                fails.append("CNT")
                break

    return fails


def _pad_center(bmp: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    h, w = bmp.shape
    out = np.zeros((target_h, target_w), dtype=bool)
    ox = max(0, (target_w - w) // 2)
    cy = min(h, target_h)
    cx = min(w, target_w - ox)
    out[:cy, ox:ox + cx] = bmp[:cy, :cx]
    return out


def audit_recognition(
    g: StrikeGlyph,
    hole_specs: list[HoleSpec],
    donor_masks: dict[str, np.ndarray],
    expected_fg: int | None = None,
    donor_fg_counts: dict[str, int] | None = None,
    solved_masks: dict[str, np.ndarray] | None = None,
) -> tuple[list[str], str | None]:
    """Check BASE, FG_LOSS, HOLE_DRIFT, and CONFUSE recognition invariants."""
    flags: list[str] = []
    confused_with: str | None = None
    if g.char in (" ", "\u00a0") or not np.any(g.bmp):
        return flags, confused_with

    _, own_fg_cnt = connected_components(g.bmp, connectivity=4)
    if expected_fg is not None and own_fg_cnt < expected_fg:
        flags.append("FG_LOSS")

    if g.char in BASELINE_SITTING_CHARS and np.any(g.bmp[g.headroom_px + g.cap_px:, :]):
        flags.append("BASE")

    bg_pad = np.pad(~g.bmp, 1, constant_values=True)
    bg_labels, bg_cnt = connected_components(bg_pad, connectivity=8)
    out_holes = [bg_labels[1:-1, 1:-1] == hid for hid in range(2, bg_cnt + 1)]
    if len(out_holes) > len(hole_specs):
        flags.append("SPURIOUS_HOLE")
    if hole_specs:
        if not out_holes:
            flags.append("HOLE_DRIFT")
        else:
            for spec in hole_specs:
                dil = binary_dilation(spec.mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
                if not any(np.any(oh & dil) for oh in out_holes):
                    flags.append("HOLE_DRIFT")
                    break

    peer_masks = solved_masks if solved_masks is not None else donor_masks
    own_donor = donor_masks[g.char]
    inter_own = int(np.sum(g.bmp & own_donor))
    union_own = int(np.sum(g.bmp | own_donor))
    own_iou = inter_own / max(1, union_own)
    w_tol = 2 if g.cap_px < 20 else 5
    best_other_iou = 0.0
    for other_ch, other_mask in peer_masks.items():
        if other_ch in (" ", "\u00a0", g.char) or (g.char, other_ch) in CONFUSE_EXEMPT_PAIRS:
            continue
        other_fg_cnt = (
            donor_fg_counts[other_ch]
            if donor_fg_counts is not None and other_ch in donor_fg_counts
            else connected_components(other_mask, connectivity=4)[1]
        )
        if own_fg_cnt != other_fg_cnt:
            continue
        if abs(other_mask.shape[1] - g.width) > w_tol:
            continue
        tw = max(g.width, other_mask.shape[1])
        th = g.height
        a = _pad_center(g.bmp, th, tw)
        b = _pad_center(other_mask, th, tw)
        if solved_masks is not None and g.headroom_px > 0 and (ord(g.char) >= 0x00C0 or ord(other_ch) >= 0x00C0):
            band_h = min(th, g.headroom_px + max(2, g.cap_px // 4))
            top_a = a[:band_h, :]
            top_b = b[:band_h, :]
            top_iou = int(np.sum(top_a & top_b)) / max(1, int(np.sum(top_a | top_b)))
            if top_iou < 0.70:
                continue
        base_y = g.headroom_px + g.cap_px
        if solved_masks is not None and base_y < th:
            desc_a = int(np.sum(a[base_y:, :]))
            desc_b = int(np.sum(b[base_y:, :]))
            if (desc_a >= 4 and desc_b == 0) or (desc_b >= 4 and desc_a == 0):
                continue
        iou = int(np.sum(a & b)) / max(1, int(np.sum(a | b)))
        if iou > best_other_iou:
            best_other_iou = iou
            confused_with = other_ch
    confuse_hit = best_other_iou >= 0.88 if solved_masks is not None else best_other_iou > own_iou + 0.03
    if confuse_hit:
        flags.append("CONFUSE")
    else:
        confused_with = None

    return flags, confused_with


def decompose_ink_boxes(bmp: np.ndarray) -> list[InkBox]:
    """Decompose a binary bitmap into maximal >= 2x2 InkBoxes."""
    h, w = bmp.shape
    a, b = bmp[:-1, :-1], bmp[:-1, 1:]
    c, d = bmp[1:, :-1], bmp[1:, 1:]
    cores = a & b & c & d
    core_mask = np.zeros_like(bmp)
    core_mask[:-1, :-1] |= cores
    core_mask[:-1, 1:] |= cores
    core_mask[1:, :-1] |= cores
    core_mask[1:, 1:] |= cores

    uncovered = core_mask.copy()
    ink_boxes: list[InkBox] = []
    while np.any(uncovered):
        best_score = (0, 0)
        best_rect: tuple[int, int, int, int] | None = None
        for y0 in range(h - 1):
            for x0 in range(w - 1):
                if not np.all(core_mask[y0, x0:x0 + 2]):
                    continue
                max_x = w
                for y1 in range(y0 + 1, h):
                    if not np.all(core_mask[y1, x0:x0 + 2]):
                        break
                    cur_w = 2
                    while x0 + cur_w < max_x and np.all(core_mask[y0:y1 + 1, x0 + cur_w]):
                        cur_w += 1
                    max_x = min(max_x, x0 + cur_w)
                    bh = y1 - y0 + 1
                    bw = max_x - x0
                    if bw >= 2 and bh >= 2:
                        new_cov = int(np.sum(uncovered[y0:y1 + 1, x0:x0 + bw]))
                        area = bw * bh
                        if (new_cov, area) > best_score:
                            best_score = (new_cov, area)
                            best_rect = (x0, y0, bw, bh)
        if best_rect is None or best_score[0] == 0:
            break
        rx, ry, rw, rh = best_rect
        ink_boxes.append(InkBox(x=rx, y=ry, w=rw, h=rh))
        uncovered[ry:ry + rh, rx:rx + rw] = False
    return ink_boxes


def blit_bitmap(
    canvas: Image.Image,
    bmp: np.ndarray,
    x: int,
    y: int,
    zoom: int = 1,
    fg: tuple[int, int, int] = (16, 16, 16),
    bg: tuple[int, int, int] = (238, 235, 224),
    grid_color: tuple[int, int, int] | None = None,
) -> None:
    """Blit a 1-bit numpy bitmap onto an RGB PIL canvas at integer zoom."""
    h, w = bmp.shape
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([x, y, x + w * zoom - 1, y + h * zoom - 1], fill=bg)
    for r in range(h):
        for c in range(w):
            if bmp[r, c]:
                draw.rectangle(
                    [x + c * zoom, y + r * zoom, x + (c + 1) * zoom - 1, y + (r + 1) * zoom - 1],
                    fill=fg,
                )
    if grid_color and zoom >= 4:
        for r in range(h + 1):
            draw.line([x, y + r * zoom, x + w * zoom, y + r * zoom], fill=grid_color)
        for c in range(w + 1):
            draw.line([x + c * zoom, y, x + c * zoom, y + h * zoom], fill=grid_color)


def blit_anatomy(canvas: Image.Image, g: StrikeGlyph, x: int, y: int, zoom: int = 6) -> None:
    """Render zoomed glyph anatomy showing InkBoxes (gold), CounterBoxes (cyan), and 1px plugs (green)."""
    blit_bitmap(canvas, g.bmp, x, y, zoom=zoom, fg=(34, 38, 44), bg=(235, 232, 220), grid_color=(205, 202, 192))
    draw = ImageDraw.Draw(canvas)
    for box in g.ink_boxes:
        draw.rectangle(
            [x + box.x * zoom, y + box.y * zoom, x + (box.x + box.w) * zoom - 1, y + (box.y + box.h) * zoom - 1],
            outline=(245, 180, 45),
            width=2,
        )
    for cb in g.counter_boxes:
        draw.rectangle(
            [x + cb.x * zoom, y + cb.y * zoom, x + (cb.x + cb.w) * zoom - 1, y + (cb.y + cb.h) * zoom - 1],
            outline=(45, 200, 235),
            width=2,
        )
    for plug in g.plugs_1px:
        draw.rectangle(
            [x + plug.x * zoom + 1, y + plug.y * zoom + 1, x + (plug.x + 1) * zoom - 2, y + (plug.y + 1) * zoom - 2],
            outline=(80, 235, 130),
            width=2,
        )


def render_epd_string(
    epd: np.ndarray,
    glyph_map: dict[str, StrikeGlyph],
    text: str,
    x: int,
    y: int,
    gap_px: int,
    invert_bg: bool = False,
) -> None:
    """Render a string of StrikeGlyph bitmaps onto a 1-bit EPD framebuffer."""
    cursor = x
    for ch in text:
        if ch not in glyph_map:
            cursor += 6 + gap_px
            continue
        g = glyph_map[ch]
        bmp = g.bmp
        h, w = bmp.shape
        draw_x = cursor + g.ofs_x
        src_x0 = max(0, -draw_x)
        dst_x0 = max(0, draw_x)
        y2 = min(y + h, epd.shape[0])
        x2 = min(draw_x + w, epd.shape[1])
        if x2 > dst_x0 and y2 > y:
            sub = bmp[: y2 - y, src_x0 : src_x0 + (x2 - dst_x0)]
            if invert_bg:
                epd[y:y2, dst_x0:x2] &= ~sub
            else:
                epd[y:y2, dst_x0:x2] |= sub
        cursor += (g.advance_px or w) + gap_px
