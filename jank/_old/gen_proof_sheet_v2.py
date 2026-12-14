#!/usr/bin/env python3
"""
SPEC-EPD-TILE-001 v2.1 (Symbolic Geometric Cell) — Proof Sheet & 1:1 EPD Telemetry Generator
Dependencies: pip install numpy pillow
Usage:        python gen_proof_sheet_v2.py

Outputs:
  1. epd_proof_sheet_v2.png       — Full primitive matrix, 4-strike specimen + live gatekeeper,
                                    and 200x200 SYS TELEMETRY A/B simulation (1:1 and 3x zoom).
  2. epd_telemetry_200x200_v2.png — Exact 1-bit 200x200 PNG ready to flash to 1.54" EPD hardware.
"""

from collections import deque
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# =============================================================================
# 1. SYMBOLIC GEOMETRIC CELL DICTIONARY (20 Primitives)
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

    # 45-Degree Outer Wedges (empty at named corner, filled on opposite triangle)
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
# 2. VARIABLE-WIDTH SYMBOLIC GLYPH DICTIONARY (wm = 1..5, hm = 6)
#    Rows 0..4 = Cap height (10px @ 2x2), Row 5 = Descender (2px @ 2x2).
#    Profile B glyphs (s, °) are explicitly marked so reporting stays honest.
# =============================================================================

PROFILE_B_GLYPHS = {"s", "°"}

GLYPHS: dict[str, list[str]] = {
    # --- UPPERCASE A-Z ---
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
    "D": [
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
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
    "F": [
        "##  ##  ##  ## ",
        "##  ..  ..  .. ",
        "##  ##  ##  .. ",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
    "G": [
        "rTL ##  ##  rTR",
        "##  ..  ..  .. ",
        "##  ..  ##  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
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
    "I": [
        "##  ##  ## ",
        "..  ##  .. ",
        "..  ##  .. ",
        "..  ##  .. ",
        "##  ##  ## ",
        "..  ..  .. ",
    ],
    "J": [
        "..  ..  ..  ## ",
        "..  ..  ..  ## ",
        "..  ..  ..  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "K": [
        "##  ..  wTL ## ",
        "##  wTL ##  wBR",
        "##  ##  wBR .. ",
        "##  wBL ##  wTR",
        "##  ..  wBL ## ",
        "..  ..  ..  .. ",
    ],
    "L": [
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "M": [
        "##  wTR ..  wTL ## ",
        "##  ##  ..  ##  ## ",
        "##  wBL ##  wBR ## ",
        "##  ..  ..  ..  ## ",
        "##  ..  ..  ..  ## ",
        "..  ..  ..  ..  .. ",
    ],
    "N": [
        "##  wTR ..  ## ",
        "##  ##  wTR ## ",
        "##  wBL ##  ## ",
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
    "P": [
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
    "Q": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  wTL ## ",
        "rBL ##  ##  ## ",
        "..  ..  ..  qTR",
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
    "T": [
        "##  ##  ##  ## ",
        "..  wTL wTR .. ",
        "..  ##  ##  .. ",
        "..  ##  ##  .. ",
        "..  ##  ##  .. ",
        "..  ..  ..  .. ",
    ],
    "U": [
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "V": [
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "wBL ##  ##  wBR",
        "..  wBL wBR .. ",
        "..  ..  ..  .. ",
    ],
    "W": [
        "##  ..  ..  ..  ## ",
        "##  ..  ..  ..  ## ",
        "##  ..  ##  ..  ## ",
        "##  wTL ##  wTR ## ",
        "wBL ##  ..  ##  wBR",
        "..  ..  ..  ..  .. ",
    ],
    "X": [
        "##  wTR wTL ## ",
        "wBL ##  ##  wBR",
        "..  ##  ##  .. ",
        "wTL ##  ##  wTR",
        "##  wBR wBL ## ",
        "..  ..  ..  .. ",
    ],
    "Y": [
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "wBL ##  ##  wBR",
        "..  ##  ##  .. ",
        "..  ##  ##  .. ",
        "..  ..  ..  .. ",
    ],
    "Z": [
        "##  ##  ##  ## ",
        "..  ..  wTL ## ",
        "..  wTL ##  wBR",
        "wTL ##  wBR .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    # --- TABULAR DIGITS 0-9 (Locked wm = 4) ---
    "0": [
        "rTL ##  ##  rTR",
        "##  ..  qBR ## ",
        "##  ..  ..  ## ",
        "##  qTL ..  ## ",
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
        "..  ..  wTL ## ",
        "..  wTL ##  wBR",
        "..  ##  wBR .. ",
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
    # --- LOWERCASE (Variable Widths wm = 1..5) ---
    "a": [
        "..  ..  ..  .. ",
        "rTL ##  ##  rTR",
        "rTL ##  ##  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "d": [
        "..  ..  ..  ## ",
        "..  ..  ..  ## ",
        "rTL ##  ##  ## ",
        "##  ..  ..  ## ",
        "rBL ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    "e": [
        "..  ..  ..  .. ",
        "rTL ##  ##  rTR",
        "##  ##  ##  ## ",
        "##  ..  ..  .. ",
        "rBL ##  ##  rBR",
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
    "h": [
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "..  ..  ..  .. ",
    ],
    "i": [
        "## ",
        ".. ",
        "## ",
        "## ",
        "## ",
        ".. ",
    ],
    "k": [
        "##  ..  ..  .. ",
        "##  ..  wTL ## ",
        "##  ##  wBR .. ",
        "##  wBL ##  wTR",
        "##  ..  wBL ## ",
        "..  ..  ..  .. ",
    ],
    "m": [
        "..  ..  ..  ..  .. ",
        "##  ##  rTR ##  rTR",
        "##  ..  ##  ..  ## ",
        "##  ..  ##  ..  ## ",
        "##  ..  ##  ..  ## ",
        "..  ..  ..  ..  .. ",
    ],
    "p": [
        "..  ..  ..  .. ",
        "##  ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "##  ..  ..  .. ",
        "##  ..  ..  .. ",
    ],
    "s": [
        "..  ..  ..  .. ",
        "rTL TT  TT  TT ",
        "rBL BB  BB  rTR",
        "..  ..  ..  ## ",
        "rBL ##  ##  rBR",
        "..  ..  ..  .. ",
    ],
    "t": [
        "..  ##  .. ",
        "##  ##  ## ",
        "..  ##  .. ",
        "..  ##  .. ",
        "..  rBL ## ",
        "..  ..  .. ",
    ],
    "x": [
        "..  ..  ..  .. ",
        "##  wTR wTL ## ",
        "wBL ##  ##  wBR",
        "wTL ##  ##  wTR",
        "##  wBR wBL ## ",
        "..  ..  ..  .. ",
    ],
    "z": [
        "..  ..  ..  .. ",
        "##  ##  ##  ## ",
        "..  wTL ##  wBR",
        "wTL ##  wBR .. ",
        "##  ##  ##  ## ",
        "..  ..  ..  .. ",
    ],
    # --- TELEMETRY SYMBOLS & PUNCTUATION ---
    ".": [
        ".. ",
        ".. ",
        ".. ",
        ".. ",
        "## ",
        ".. ",
    ],
    ":": [
        ".. ",
        "## ",
        ".. ",
        "## ",
        ".. ",
        ".. ",
    ],
    "+": [
        "..  ..  .. ",
        "..  ##  .. ",
        "##  ##  ## ",
        "..  ##  .. ",
        "..  ..  .. ",
        "..  ..  .. ",
    ],
    "-": [
        "..  ..  .. ",
        "..  ..  .. ",
        "##  ##  ## ",
        "..  ..  .. ",
        "..  ..  .. ",
        "..  ..  .. ",
    ],
    "=": [
        "..  ..  .. ",
        "##  ##  ## ",
        "..  ..  .. ",
        "##  ##  ## ",
        "..  ..  .. ",
        "..  ..  .. ",
    ],
    "/": [
        "..  ..  wTL ## ",
        "..  wTL ##  wBR",
        "wTL ##  wBR .. ",
        "##  wBR ..  .. ",
        "##  ..  ..  .. ",
        "..  ..  ..  .. ",
    ],
    "%": [
        "##  ..  ..  wTL ## ",
        "..  ..  wTL ##  wBR",
        "..  wTL ##  wBR .. ",
        "wTL ##  wBR ..  .. ",
        "##  wBR ..  ..  ## ",
        "..  ..  ..  ..  .. ",
    ],
    "°": [
        "rTL TT  rTR",
        "LL  ..  RR ",
        "rBL BB  rBR",
        "..  ..  .. ",
        "..  ..  .. ",
        "..  ..  .. ",
    ],
    "±": [
        "..  ##  .. ",
        "##  ##  ## ",
        "..  ##  .. ",
        "..  ..  .. ",
        "##  ##  ## ",
        "..  ..  .. ",
    ],
    "µ": [
        "..  ..  ..  .. ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "##  ##  ##  rBR",
        "##  ..  ..  .. ",
    ],
    "Ω": [
        "rTL ##  ##  rTR",
        "##  ..  ..  ## ",
        "##  ..  ..  ## ",
        "wBL ..  ..  wBR",
        "##  LL  RR  ## ",
        "..  ..  ..  .. ",
    ],
    "↑": [
        "..  wTL wTR .. ",
        "wTL ##  ##  wTR",
        "..  ##  ##  .. ",
        "..  ##  ##  .. ",
        "..  ##  ##  .. ",
        "..  ..  ..  .. ",
    ],
    "[": [
        "##  ## ",
        "##  .. ",
        "##  .. ",
        "##  .. ",
        "##  ## ",
        "..  .. ",
    ],
    "]": [
        "##  ## ",
        "..  ## ",
        "..  ## ",
        "..  ## ",
        "##  ## ",
        "..  .. ",
    ],
    " ": [
        "..  .. ",
        "..  .. ",
        "..  .. ",
        "..  .. ",
        "..  .. ",
        "..  .. ",
    ],
}


def compile_glyph(rows: list[str], cell_px: int) -> np.ndarray:
    """Compiles a variable-width symbolic macro-grid into a 1-bit numpy bitmap."""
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
# 3. DETERMINISTIC GATEKEEPER (Honest Pass/Fail — No Silent Overrides)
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
    """Returns a list of real failure codes (empty list = strict Profile A PASS)."""
    if not np.any(bmp):
        return []
    fails = []

    # 1. Checkerboard 2x2 scan
    a, b = bmp[:-1, :-1], bmp[:-1, 1:]
    c, d = bmp[1:, :-1], bmp[1:, 1:]
    if np.any((a & ~b & ~c & d) | (~a & b & c & ~d)):
        fails.append("CHK")

    # 2. Isolated 1x1 pixels
    pad = np.pad(bmp, 1, constant_values=False)
    ortho = (
        pad[:-2, 1:-1].astype(int) + pad[2:, 1:-1].astype(int) +
        pad[1:-1, :-2].astype(int) + pad[1:-1, 2:].astype(int)
    )
    if np.any(bmp & (ortho == 0)):
        fails.append("ISO")

    # 3. Hairline check: 2+ connected pixels outside any 2x2 solid core -> HLN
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

    # 4. Counter clearance: every enclosed hole must contain a >= 2x2 empty block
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
# 4. PROOF SHEET & 200x200 SYS TELEMETRY A/B RENDERER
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


def render_epd_string(
    epd: np.ndarray,
    text: str,
    x: int,
    y: int,
    cell_px: int,
    gap_px: int,
    invert_bg: bool = False,
):
    """Renders a variable-width string onto the 200x200 1-bit framebuffer."""
    cursor = x
    for ch in text:
        if ch not in GLYPHS:
            cursor += cell_px * 3 + gap_px
            continue
        bmp = compile_glyph(GLYPHS[ch], cell_px)
        h, w = bmp.shape
        # Clip cleanly to 200x200 framebuffer bounds
        y2 = min(y + h, epd.shape[0])
        x2 = min(cursor + w, epd.shape[1])
        if x2 > cursor and y2 > y:
            sub = bmp[:y2 - y, :x2 - cursor]
            if invert_bg:
                epd[y:y2, cursor:x2] &= ~sub
            else:
                epd[y:y2, cursor:x2] |= sub
        cursor += w + gap_px


def build_telemetry_screen() -> np.ndarray:
    """Reproduces the 200x200 SYS TELEMETRY layout for direct A/B comparison."""
    epd = np.zeros((200, 200), dtype=bool)

    # Inverted header bar (10px cap height + 2px top/bottom padding = 14px bar)
    epd[0:14, 0:200] = True
    render_epd_string(epd, "SYS TELEMETRY 188DPI", 3, 2, cell_px=2, gap_px=2, invert_bg=True)

    # 12 tight telemetry rows (14px line pitch at 10px cap height)
    lines = [
        "BAT: 4.18V  94% ↑CHG",
        "CUR: +142.5mA  0.59W",
        "TEMP: 24.6°C  RH=41%",
        "PRES: 1013.2 hPa",
        "CPU: 160MHz  LOAD:18",
        "RAM: 148/512 KB  29%",
        "NET: -64dBm  CH=06",
        "GPS: 40.00N 082.68W",
        "ALT: 312.4m  SPD=0.0",
        "ADC0: 1.024V 10.2kΩ",
        "DAC1: 850µA OK[0x00]",
        "this ±24.8°  80.5Ω",
    ]
    y = 18
    for line in lines:
        render_epd_string(epd, line, 2, y, cell_px=2, gap_px=2)
        y += 15

    return epd


def build_multistrike_screen() -> np.ndarray:
    """Shows 10px, 15px, 20px, and 30px strikes together on one 200x200 panel."""
    epd = np.zeros((200, 200), dtype=bool)
    render_epd_string(epd, "A0123456789 ±°Ω", 4, 6, cell_px=2, gap_px=2)
    render_epd_string(epd, "this 24.6°C 10.2kΩ", 4, 24, cell_px=2, gap_px=2)
    render_epd_string(epd, "HANN 80Ω", 4, 46, cell_px=3, gap_px=3)
    render_epd_string(epd, "this 12:34", 4, 72, cell_px=3, gap_px=3)
    render_epd_string(epd, "±24.8°", 4, 102, cell_px=4, gap_px=4)
    render_epd_string(epd, "80.5Ω", 4, 142, cell_px=6, gap_px=4)
    return epd


def generate_proof_sheet():
    font_sm = ImageFont.load_default()
    strikes = [
        ("10px (2x2)", 2, 3),
        ("15px (3x3)", 3, 2),
        ("20px (4x4)", 4, 2),
        ("30px (6x6)", 6, 1),
    ]

    W, H = 1720, 2100
    img = Image.new("RGB", (W, H), (28, 30, 34))
    draw = ImageDraw.Draw(img)

    draw.text((24, 16), "SPEC-EPD-TILE-001 v2.1 // SYMBOLIC GEOMETRIC CELL PROOF SHEET (VARIABLE WIDTH wm=1..5)", fill=(245, 200, 75), font=font_sm)
    draw.text((24, 34), "Target: 200x200 px, 188 DPI, 1 bpp Bilevel EPD | Badges: OK (Profile A) | B:HLN (Profile B 1px bar @ 10px) | RED = True Failure", fill=(180, 185, 195), font=font_sm)

    # PANEL 1: 20 Primitives
    draw.text((24, 60), "PANEL 1: 20 SYMBOLIC PRIMITIVES (2x2, 3x3, 4x4, 6x6 cell expansion)", fill=(240, 240, 240), font=font_sm)
    px0, py0 = 24, 80
    for idx, tok in enumerate(PRIMITIVE_ORDER):
        col = idx % 10
        row = idx // 10
        bx = px0 + col * 166
        by = py0 + row * 86
        draw.rectangle([bx, by, bx + 158, by + 78], fill=(40, 43, 49), outline=(70, 74, 82))
        draw.text((bx + 6, by + 4), tok, fill=(245, 200, 75), font=font_sm)
        cx = bx + 8
        for cell_n, zoom in [(2, 7), (3, 6), (4, 5), (6, 4)]:
            p_bmp = render_primitive(tok, cell_n)
            blit_bitmap(img, p_bmp, cx, by + 22, zoom=zoom, fg=(245, 185, 55), bg=(22, 23, 26), grid_color=(50, 52, 58))
            cx += cell_n * zoom + 7

    # PANEL 2: Multi-Strike Specimen Grid
    specimen_chars = [c for c in GLYPHS.keys() if c != " "]
    sy = 266
    draw.text((24, sy), f"PANEL 2: {len(specimen_chars)}-GLYPH MULTI-STRIKE MATRIX & LIVE GATEKEEPER AUDIT", fill=(240, 240, 240), font=font_sm)
    sy += 20

    summary_lines = []
    for label, cell_px, zoom in strikes:
        pass_a = 0
        prof_b_ok = 0
        hard_fails = []
        draw.text((24, sy), f"Strike {label}  ({zoom}x zoom):", fill=(150, 215, 255), font=font_sm)
        sy += 16
        gx = 24
        row_h = 6 * cell_px * zoom + 20
        for ch in specimen_chars:
            bmp = compile_glyph(GLYPHS[ch], cell_px)
            fails = audit_bitmap(bmp)
            box_w = bmp.shape[1] * zoom
            slot_w = max(box_w + 10, 42)
            if gx + slot_w > W - 24:
                gx = 24
                sy += row_h + 6

            blit_bitmap(img, bmp, gx, sy, zoom=zoom, fg=(15, 15, 15), bg=(238, 235, 224))
            if not fails:
                badge = "OK"
                b_color = (90, 210, 120)
                pass_a += 1
            elif ch in PROFILE_B_GLYPHS and fails == ["HLN"] and cell_px == 2:
                badge = "B:HLN"
                b_color = (245, 195, 70)
                prof_b_ok += 1
            else:
                badge = ",".join(fails)
                b_color = (255, 85, 85)
                hard_fails.append(f"{ch}:{badge}")

            draw.text((gx, sy + 6 * cell_px * zoom + 2), f"{ch}:{badge}", fill=b_color, font=font_sm)
            gx += slot_w
        sy += row_h + 14
        summary_lines.append(
            f"{label}: {pass_a}/{len(specimen_chars)} Profile-A PASS | {prof_b_ok} Profile-B (expected @10px) | {len(hard_fails)} HARD FAIL {hard_fails}"
        )

    # PANEL 3: 200x200 EPD Simulations
    epd_tel = build_telemetry_screen()
    epd_ms = build_multistrike_screen()

    # Export exact 1:1 1-bit PNGs for hardware flashing
    Image.fromarray((~epd_tel).astype(np.uint8) * 255, mode="L").convert("1").save("epd_telemetry_200x200_v2.png")
    Image.fromarray((~epd_ms).astype(np.uint8) * 255, mode="L").convert("1").save("epd_multistrike_200x200_v2.png")

    py_epd = sy + 8
    needed_h = py_epd + 660
    if needed_h > H:
        expanded = Image.new("RGB", (W, needed_h), (28, 30, 34))
        expanded.paste(img, (0, 0))
        img = expanded
        draw = ImageDraw.Draw(img)

    draw.text((24, py_epd), "PANEL 3: 200x200 EPD A/B SIMULATIONS (Left: SYS TELEMETRY 1:1 & 3x | Right: Multi-Strike 1:1 & 3x)", fill=(240, 240, 240), font=font_sm)
    # Telemetry 1:1 + 3x
    blit_bitmap(img, epd_tel, 24, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_tel, 240, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))
    # Multi-strike 1:1 + 3x
    blit_bitmap(img, epd_ms, 868, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_ms, 1084, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))

    img.save("epd_proof_sheet_v2.png")
    print("Generated:")
    print("  - epd_proof_sheet_v2.png")
    print("  - epd_telemetry_200x200_v2.png")
    print("  - epd_multistrike_200x200_v2.png")
    print("\nGatekeeper Summary:")
    for s in summary_lines:
        print(" ", s)


if __name__ == "__main__":
    generate_proof_sheet()
