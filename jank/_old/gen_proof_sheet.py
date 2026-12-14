#!/usr/bin/env python3
"""
SPEC-EPD-TILE-001 (Symbolic Geometric Cell) — Proof Sheet & 1:1 EPD Preview Generator
Dependencies: pip install numpy pillow
Usage:        python tools/gen_proof_sheet.py
"""

from collections import deque
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# =============================================================================
# 1. SYMBOLIC GEOMETRIC CELL DICTIONARY (20 Primitives)
#    Each primitive compiles parametrically to any N x N physical pixel cell.
# =============================================================================

PRIMITIVE_ORDER = [
    "..", "##", "TT", "BB", "LL", "RR",
    "rTL", "rTR", "rBL", "rBR",
    "wTL", "wTR", "wBL", "wBR",
    "dFS", "dBS",
    "qTL", "qTR", "qBL", "qBR",
]


def render_primitive(token: str, n: int) -> np.ndarray:
    """Renders a single symbolic cell token into an (n x n) boolean bitmap."""
    g = np.zeros((n, n), dtype=bool)
    half = max(1, (n + 1) // 2)  # 1@2px, 2@3px, 2@4px, 3@6px

    if token == "..":
        return g
    if token == "##":
        g[:, :] = True
        return g

    # Halves
    if token == "TT":
        g[:half, :] = True
        return g
    if token == "BB":
        g[n - half:, :] = True
        return g
    if token == "LL":
        g[:, :half] = True
        return g
    if token == "RR":
        g[:, n - half:] = True
        return g

    # Outer Quarter-Arcs (named by which outer corner of the letter is rounded)
    if token in ("rTL", "rTR", "rBL", "rBR"):
        # Base rTL: center at bottom-right (n-1, n-1); top-left corner is carved out
        base = np.zeros((n, n), dtype=bool)
        radius = n - 0.7
        for r in range(n):
            for c in range(n):
                if math.hypot((n - 1) - r, (n - 1) - c) <= radius:
                    base[r, c] = True
        if token == "rTL":
            return base
        if token == "rTR":
            return np.fliplr(base)
        if token == "rBL":
            return np.flipud(base)
        return np.flipud(np.fliplr(base))  # rBR

    # 45-Degree Outer Wedges (collapse to same chamfer as arcs at N=2, separate at N>=3)
    if token in ("wTL", "wTR", "wBL", "wBR"):
        base = np.zeros((n, n), dtype=bool)
        for r in range(n):
            for c in range(n):
                if (r + c) >= (n - 1):
                    base[r, c] = True
        if token == "wTL":
            return base
        if token == "wTR":
            return np.fliplr(base)
        if token == "wBL":
            return np.flipud(base)
        return np.flipud(np.fliplr(base))  # wBR

    # Thick 45-Degree Diagonal Bands (snap to solid 2x2 at N=2 to forbid checkerboards)
    if token in ("dBS", "dFS"):
        if n == 2:
            g[:, :] = True
            return g
        band = max(1, n // 3)
        base = np.zeros((n, n), dtype=bool)
        for r in range(n):
            for c in range(n):
                if abs(r - c) <= band:
                    base[r, c] = True
        return base if token == "dBS" else np.fliplr(base)

    # Corner Quadrants / Terminals
    if token == "qTL":
        g[:half, :half] = True
        return g
    if token == "qTR":
        g[:half, n - half:] = True
        return g
    if token == "qBL":
        g[n - half:, :half] = True
        return g
    if token == "qBR":
        g[n - half:, n - half:] = True
        return g

    raise ValueError(f"Unknown cell token: {token!r}")


# =============================================================================
# 2. STARTER SPECIMEN GLYPHS (4 x 6 Macro-Grid: Rows 0..4 = Cap, Row 5 = Desc)
#    Edit any grid below and re-run to iterate on shapes immediately.
# =============================================================================

GLYPHS: dict[str, list[str]] = {
    "A": [
        "wTL ##  ##  wTR",
        "##  ..  ..  ## ",
        "##  ##  ##  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "B": [
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "C": [
        "rTL ##  ##  rTR",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "E": [
        "##  ##  ##  ## ",
        "##  ..  ..  .. ",
        "##  ##  ##  .. ",
        "##  ..  ..  .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "H": [
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ##  ##  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "N": [
        "##  wTR ..  ## ",
        "##  dBS ..  ## ",
        "##  wBL dBS ## ",
        "##  ..  wBL ## ",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "O": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "R": [
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "##  ..  wTR .. ",
        "##  ..  wBL ## ",
        "..  ..  ..  .. ",
    ],
    "S": [
        "rTL ##  ##  rTR",
        "##  ..  ..  .. ",
        "rBL ##  ##  rTR",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "X": [
        "##  wBL wBR ## ",
        "wBL dBS dFS wBR",
        "..  dBS dFS .. ",
        "wTL dFS dBS wTR",
        "##  wTL wTR ## ",
        "..  ..  ..  .. ",
    ],
    "Z": [
        "##  ##  ##  ## ",
        "..  ..  dFS wBR",
        "..  dFS ..  .. ",
        "wTL dFS ..  .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "t": [
        "..  rTL ..  .. ",
        "qTR ##  qTL .. ",
        "..  ##  ..  .. ",
        "..  ##  ..  .. ",
        "..  rBL qBL .. ",
        "..  ..  ..  .. ",
    ],
    "h": [
        "rTL ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "i": [
        "..  rTL ..  .. ",
        "..  ..  ..  .. ",
        "qTR ##  ..  .. ",
        "..  ##  ..  .. ",
        "qBR ##  qBL .. ",
        "..  ..  ..  .. ",
    ],
    "s": [
        "..  ..  ..  .. ",
        "rTL TT  TT  rTR",
        "rBL BB  BB  rTR",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "a": [
        "..  ..  ..  .. ",
        "rTL ##  ##  rTR",
        "rTL ##  ##  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "g": [
        "..  ..  ..  .. ",
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  ## ",
        "rBL ##  ##  rBR",
    ],
    "0": [
        "rTL ##  ##  rTR",
        "##  ..  dFS ## ",
        "##  ..  ..  ## ",
        "##  dFS ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "1": [
        "..  wTL ##  .. ",
        "..  ..  ##  .. ",
        "..  ..  ##  .. ",
        "..  ..  ##  .. ",
        "..  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "2": [
        "rTL ##  ##  rTR",
        "..  ..  ..  ## ",
        "rTL ##  ##  rBR",
        "##  ..  ..  .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "3": [
        "rTL ##  ##  rTR",
        "..  ..  ..  ## ",
        "..  ##  ##  rBR",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "4": [
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ##  ##  ## ",
        "..  ..  ..  ## ",
        "..  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "5": [
        "##  ##  ##  ## ",
        "##  ..  ..  .. ",
        "##  ##  ##  rTR",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "6": [
        "rTL ##  ##  rTR",
        "##  ..  ..  .. ",
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "7": [
        "##  ##  ##  ## ",
        "..  ..  ..  ## ",
        "..  ..  dFS .. ",
        "..  dFS ..  .. ",
        "..  ##  ..  .. ",
        "..  ..  ..  .. ",
    ],
    "8": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "9": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "rBL ##  ##  ## ",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "°": [
        "rTL rTR ..  .. ",
        "rBL rBR ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
    "±": [
        "..  ##  ..  .. ",
        "##  ##  ##  .. ",
        "..  ##  ..  .. ",
        "..  ..  ..  .. ",
        "##  ##  ##  .. ",
        "..  ..  ..  .. ",
    ],
    "Ω": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "wBL ##  ##  wBR",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    ".": [
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ##  ..  .. ",
        "..  ..  ..  .. ",
    ],
    ":": [
        "..  ..  ..  .. ",
        "..  ##  ..  .. ",
        "..  ..  ..  .. ",
        "..  ##  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
    " ": [
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
}


def compile_glyph(rows: list[str], cell_px: int) -> np.ndarray:
    """Compiles a symbolic macro-grid into a 1-bit numpy bitmap."""
    tokens = [r.split() for r in rows]
    hm, wm = len(tokens), len(tokens[0])
    bmp = np.zeros((hm * cell_px, wm * cell_px), dtype=bool)
    for r in range(hm):
        for c in range(wm):
            bmp[r * cell_px:(r + 1) * cell_px, c * cell_px:(c + 1) * cell_px] = (
                render_primitive(tokens[r][c], cell_px)
            )
    return bmp


# =============================================================================
# 3. DETERMINISTIC GATEKEEPER (Pure NumPy — No SciPy Required)
#    Distinguishes legal 1px corner bevels from illegal 1px standalone hairlines.
# =============================================================================

def _connected_components(mask: np.ndarray, connectivity: int = 4) -> tuple[np.ndarray, int]:
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    cur = 0
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connectivity == 8:
        dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    for r in range(h):
        for c in range(w):
            if mask[r, c] and labels[r, c] == 0:
                cur += 1
                q = deque([(r, c)])
                labels[r, c] = cur
                while q:
                    cr, cc = q.popleft()
                    for dr, dc in dirs:
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < h and 0 <= nc < w and mask[nr, nc] and labels[nr, nc] == 0:
                            labels[nr, nc] = cur
                            q.append((nr, nc))
    return labels, cur


def audit_bitmap(bmp: np.ndarray) -> list[str]:
    """Returns a list of real failure codes (empty list = PASS)."""
    if not np.any(bmp):
        return []

    fails = []
    h, w = bmp.shape

    # 1. Checkerboard 2x2 scan
    a, b = bmp[:-1, :-1], bmp[:-1, 1:]
    c, d = bmp[1:, :-1], bmp[1:, 1:]
    if np.any((a & ~b & ~c & d) | (~a & b & c & ~d)):
        fails.append("CHK")

    # 2. Isolated 1x1 pixels (0 orthogonal neighbors)
    pad = np.pad(bmp, 1, constant_values=False)
    ortho = (
        pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1].astype(int) +
        pad[1:-1, :-2].astype(int) + pad[1:-1, 2:].astype(int)
    )
    if np.any(bmp & (ortho == 0)):
        fails.append("ISO")

    # 3. Refined Hairline Check:
    #    Pixels inside any 2x2 solid core are safe.
    #    Single 1px bevel/tip pixels touching a core are safe.
    #    2+ connected pixels outside any 2x2 core = true 1px hairline/bridge -> FAIL.
    cores = a & b & c & d
    core_mask = np.zeros_like(bmp)
    core_mask[:-1, :-1] |= cores
    core_mask[:-1, 1:] |= cores
    core_mask[1:, :-1] |= cores
    core_mask[1:, 1:] |= cores

    non_core = bmp & ~core_mask
    if np.any(non_core):
        nc_labels, nc_count = _connected_components(non_core, connectivity=4)
        for cid in range(1, nc_count + 1):
            if int(np.sum(nc_labels == cid)) >= 2:
                fails.append("HLN")
                break

    # 4. Counter Clearance (>= 2x2 empty block inside every enclosed hole)
    bg_pad = np.pad(~bmp, 1, constant_values=True)
    bg_labels, bg_count = _connected_components(bg_pad, connectivity=8)
    for hid in range(2, bg_count + 1):
        hole = (bg_labels[1:-1, 1:-1] == hid)
        has_2x2 = np.any(hole[:-1, :-1] & hole[:-1, 1:] & hole[1:, :-1] & hole[1:, 1:])
        if not has_2x2:
            fails.append("CNT")
            break

    return fails


# =============================================================================
# 4. PROOF SHEET & 200x200 1:1 EPD RENDERER
# =============================================================================

def blit_bitmap(
    canvas: Image.Image,
    bmp: np.ndarray,
    x: int,
    y: int,
    zoom: int = 1,
    fg=(20, 20, 20),
    bg=(242, 240, 232),
    grid_color=None,
):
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


def render_epd_string(epd: np.ndarray, text: str, x: int, y: int, cell_px: int, gap_px: int):
    cursor = x
    for ch in text:
        if ch not in GLYPHS:
            cursor += cell_px * 4 + gap_px
            continue
        bmp = compile_glyph(GLYPHS[ch], cell_px)
        h, w = bmp.shape
        if cursor + w <= epd.shape[1] and y + h <= epd.shape[0]:
            epd[y:y + h, cursor:cursor + w] |= bmp
        cursor += w + gap_px


def generate_proof_sheet():
    font_sm = ImageFont.load_default()
    strikes = [
        ("10px (2x2)", 2, 4),   # (label, cell_px, proof_zoom)
        ("15px (3x3)", 3, 3),
        ("20px (4x4)", 4, 2),
        ("30px (6x6)", 6, 2),
    ]

    # Canvas sizing
    W, H = 1600, 1520
    img = Image.new("RGB", (W, H), (28, 30, 34))
    draw = ImageDraw.Draw(img)

    # Header
    draw.text((24, 18), "SPEC-EPD-TILE-001 // SYMBOLIC GEOMETRIC CELL PROOF SHEET", fill=(245, 200, 75), font=font_sm)
    draw.text((24, 38), "Target: 200x200 px, 188 DPI, 1 bpp Bilevel EPD | Gatekeeper: OK / HLN (1px hairline) / CNT (<2x2 hole) / CHK / ISO", fill=(180, 185, 195), font=font_sm)

    # -------------------------------------------------------------------------
    # PANEL 1: 20-Primitive Geometric Dictionary across 2x2, 3x3, 4x4, 6x6
    # -------------------------------------------------------------------------
    draw.text((24, 68), "PANEL 1: 20 SYMBOLIC PRIMITIVES (Left-to-Right: 2x2, 3x3, 4x4, 6x6 cell expansion)", fill=(240, 240, 240), font=font_sm)
    px0, py0 = 24, 92
    for idx, tok in enumerate(PRIMITIVE_ORDER):
        col = idx % 10
        row = idx // 10
        bx = px0 + col * 155
        by = py0 + row * 92
        draw.rectangle([bx, by, bx + 148, by + 84], fill=(40, 43, 49), outline=(70, 74, 82))
        draw.text((bx + 6, by + 4), tok, fill=(245, 200, 75), font=font_sm)

        cx = bx + 8
        for cell_n, zoom in [(2, 8), (3, 7), (4, 6), (6, 5)]:
            p_bmp = render_primitive(tok, cell_n)
            blit_bitmap(img, p_bmp, cx, by + 24, zoom=zoom, fg=(245, 185, 55), bg=(22, 23, 26), grid_color=(50, 52, 58))
            cx += cell_n * zoom + 8

    # -------------------------------------------------------------------------
    # PANEL 2: Multi-Strike Specimen Grid + Real Gatekeeper Pass/Fail
    # -------------------------------------------------------------------------
    draw.text((24, 290), "PANEL 2: MULTI-STRIKE SPECIMEN MATRIX (Single 4x6 Symbolic Grid -> 10px, 15px, 20px, 30px)", fill=(240, 240, 240), font=font_sm)
    specimen_chars = [c for c in GLYPHS.keys() if c not in (" ", ".", ":")]

    sy = 314
    for label, cell_px, zoom in strikes:
        draw.text((24, sy), f"Strike {label}  (shown at {zoom}x zoom):", fill=(150, 215, 255), font=font_sm)
        sy += 18
        gx = 24
        row_h = 6 * cell_px * zoom + 24
        for ch in specimen_chars:
            bmp = compile_glyph(GLYPHS[ch], cell_px)
            fails = audit_bitmap(bmp)
            box_w = 4 * cell_px * zoom
            if gx + box_w + 18 > W - 24:
                gx = 24
                sy += row_h + 8

            blit_bitmap(img, bmp, gx, sy, zoom=zoom, fg=(15, 15, 15), bg=(238, 235, 224))
            badge = "OK" if not fails else ",".join(fails)
            b_color = (90, 210, 120) if not fails else (255, 95, 95)
            draw.text((gx, sy + 6 * cell_px * zoom + 3), f"{ch}:{badge}", fill=b_color, font=font_sm)
            gx += max(box_w + 12, 46)
        sy += row_h + 18

    # -------------------------------------------------------------------------
    # PANEL 3: True 200x200 px 1-Bit EPD Simulation (Exported 1:1 + 3x Zoom)
    # -------------------------------------------------------------------------
    epd = np.zeros((200, 200), dtype=bool)
    render_epd_string(epd, "A0123456789", 6, 8, cell_px=2, gap_px=2)     # 10 px telemetry
    render_epd_string(epd, "this 24.8°", 6, 28, cell_px=2, gap_px=2)     # 10 px mixed
    render_epd_string(epd, "HANN 80Ω", 6, 52, cell_px=3, gap_px=3)       # 15 px
    render_epd_string(epd, "this 12:34", 6, 78, cell_px=3, gap_px=3)     # 15 px
    render_epd_string(epd, "±24.8°", 6, 110, cell_px=4, gap_px=4)        # 20 px
    render_epd_string(epd, "80.5Ω", 6, 146, cell_px=6, gap_px=4)         # 30 px

    # Export exact 1:1 1-bit PNG for physical hardware testing
    epd_1bit = Image.fromarray((~epd).astype(np.uint8) * 255, mode="L").convert("1")
    epd_1bit.save("epd_200x200_1to1.png")

    # Place 1:1 and 3x zoomed previews at the bottom of the proof sheet
    py_epd = sy + 10
    if py_epd + 620 > H:
        # Expand canvas cleanly if specimen rows pushed lower
        new_h = py_epd + 640
        expanded = Image.new("RGB", (W, new_h), (28, 30, 34))
        expanded.paste(img, (0, 0))
        img = expanded
        draw = ImageDraw.Draw(img)

    draw.text((24, py_epd), "PANEL 3: 200x200 EPD SIMULATION (Left: 1:1 Native | Right: 3x Zoom)", fill=(240, 240, 240), font=font_sm)
    blit_bitmap(img, epd, 24, py_epd + 22, zoom=1, fg=(15, 15, 15), bg=(235, 232, 220))
    blit_bitmap(img, epd, 260, py_epd + 22, zoom=3, fg=(15, 15, 15), bg=(235, 232, 220))

    img.save("epd_proof_sheet.png")
    print("Wrote epd_proof_sheet.png and epd_200x200_1to1.png")


if __name__ == "__main__":
    generate_proof_sheet()