#!/usr/bin/env python3
"""
SPEC-EPD-TILE-001 (Production Proof Script)
Complete 95-char Basic Latin ASCII + 13 Core SI/Telemetry Symbols (108 Glyphs)
Symbolic Geometric Cell Renderer + Honest Gatekeeper + Style Preview + 1:1 200x200 EPD Exports

Dependencies: pip install numpy pillow
Usage:        python epd_production_proof.py

Outputs:
  1. epd_production_proof.png      — 20 primitives, 107 non-space glyphs across 4 strikes (10/15/20/30px),
                                     honest pass/fail audit, and 200x200 telemetry + style mockups.
  2. epd_telemetry_200x200.png     — Exact 1-bit 200x200 SYS TELEMETRY screen for hardware flashing.
  3. epd_multistrike_200x200.png   — Exact 1-bit 200x200 multi-strike + style screen for hardware.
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
        return np.flipud(np.fliplr(base))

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
        return np.flipud(np.fliplr(base))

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
# 2. COMPLETE 108-GLYPH SYMBOLIC MASTER (95 Basic Latin ASCII + 13 Core SI)
#    Rows 0..4 = Cap height (5 cells), Row 5 = Descender (1 cell).
#    Variable macro-width wm = 1..5; tabular digits 0-9 locked at wm = 4.
# =============================================================================

# Explicit Profile B allowance at 10px (2x2) only: 1px horizontal bar/ring
PROFILE_B_GLYPHS = {"s", "°"}

GLYPHS: dict[str, list[str]] = {
    # --- SPACE ---
    " ": ["..  .. ", "..  .. ", "..  .. ", "..  .. ", "..  .. ", "..  .. "],

    # --- UPPERCASE A-Z ---
    "A": ["wTL ##  ##  wTR", "##  ..  ..  ## ", "##  ##  ##  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "..  ..  ..  .. "],
    "B": ["##  ##  ##  rTR", "##  ..  ..  ## ", "##  ##  ##  rBR", "##  ..  ..  ## ", "##  ##  ##  rBR", "..  ..  ..  .. "],
    "C": ["rTL ##  ##  rTR", "##  ..  ..  .. ", "##  ..  ..  .. ", "##  ..  ..  .. ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "D": ["##  ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ##  ##  rBR", "..  ..  ..  .. "],
    "E": ["##  ##  ##  ## ", "##  ..  ..  .. ", "##  ##  ##  .. ", "##  ..  ..  .. ", "##  ##  ##  ## ", "..  ..  ..  .. "],
    "F": ["##  ##  ##  ## ", "##  ..  ..  .. ", "##  ##  ##  .. ", "##  ..  ..  .. ", "##  ..  ..  .. ", "..  ..  ..  .. "],
    "G": ["rTL ##  ##  rTR", "##  ..  ..  .. ", "##  ..  ##  ## ", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "H": ["##  ..  ..  ## ", "##  ..  ..  ## ", "##  ##  ##  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "..  ..  ..  .. "],
    "I": ["##  ##  ## ", "..  ##  .. ", "..  ##  .. ", "..  ##  .. ", "##  ##  ## ", "..  ..  .. "],
    "J": ["..  ..  ..  ## ", "..  ..  ..  ## ", "..  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "K": ["##  ..  wTL ## ", "##  wTL ##  wBR", "##  ##  wBR .. ", "##  wBL ##  wTR", "##  ..  wBL ## ", "..  ..  ..  .. "],
    "L": ["##  ..  ..  .. ", "##  ..  ..  .. ", "##  ..  ..  .. ", "##  ..  ..  .. ", "##  ##  ##  ## ", "..  ..  ..  .. "],
    "M": ["##  wTR ..  wTL ## ", "##  ##  ..  ##  ## ", "##  wBL ##  wBR ## ", "##  ..  ..  ..  ## ", "##  ..  ..  ..  ## ", "..  ..  ..  ..  .. "],
    "N": ["##  wTR ..  ## ", "##  ##  wTR ## ", "##  wBL ##  ## ", "##  ..  wBL ## ", "##  ..  ..  ## ", "..  ..  ..  .. "],
    "O": ["rTL ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "P": ["##  ##  ##  rTR", "##  ..  ..  ## ", "##  ##  ##  rBR", "##  ..  ..  .. ", "##  ..  ..  .. ", "..  ..  ..  .. "],
    "Q": ["rTL ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  wTL ## ", "rBL ##  ##  ## ", "..  ..  ..  qTR"],
    "R": ["##  ##  ##  rTR", "##  ..  ..  ## ", "##  ##  ##  rBR", "##  ..  wTR .. ", "##  ..  wBL ## ", "..  ..  ..  .. "],
    "S": ["rTL ##  ##  rTR", "##  ..  ..  .. ", "rBL ##  ##  rTR", "..  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "T": ["##  ##  ## ", "..  ##  .. ", "..  ##  .. ", "..  ##  .. ", "..  ##  .. ", "..  ..  .. "],
    "U": ["##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "V": ["##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "wBL ##  ##  wBR", "..  wBL wBR .. ", "..  ..  ..  .. "],
    "W": ["##  ..  ..  ..  ## ", "##  ..  ..  ..  ## ", "##  ..  ##  ..  ## ", "##  wTL ##  wTR ## ", "wBL ##  ..  ##  wBR", "..  ..  ..  ..  .. "],
    "X": ["##  wTR wTL ## ", "wBL ##  ##  wBR", "..  ##  ##  .. ", "wTL ##  ##  wTR", "##  wBR wBL ## ", "..  ..  ..  .. "],
    "Y": ["##  ..  ## ", "##  ..  ## ", "wBL ##  wBR", "..  ##  .. ", "..  ##  .. ", "..  ..  .. "],
    "Z": ["##  ##  ##  ## ", "..  ..  wTL ## ", "..  wTL ##  wBR", "wTL ##  wBR .. ", "##  ##  ##  ## ", "..  ..  ..  .. "],

    # --- LOWERCASE a-z ---
    "a": ["..  ..  ..  .. ", "rTL ##  ##  rTR", "rTL ##  ##  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "..  ..  ..  .. "],
    "b": ["##  ..  ..  .. ", "##  ..  ..  .. ", "##  ##  ##  rTR", "##  ..  ..  ## ", "##  ##  ##  rBR", "..  ..  ..  .. "],
    "c": ["..  ..  ..  .. ", "rTL ##  ##  rTR", "##  ..  ..  .. ", "##  ..  ..  .. ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "d": ["..  ..  ..  ## ", "..  ..  ..  ## ", "rTL ##  ##  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "..  ..  ..  .. "],
    "e": ["..  ..  ..  .. ", "rTL ##  ##  rTR", "##  ##  ##  ## ", "##  ..  ..  .. ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "f": ["..  rTL ## ", "..  ##  .. ", "##  ##  ## ", "..  ##  .. ", "..  ##  .. ", "..  ..  .. "],
    "g": ["..  ..  ..  .. ", "rTL ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "rBL ##  ##  rBR"],
    "h": ["##  ..  ..  .. ", "##  ..  ..  .. ", "##  ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "..  ..  ..  .. "],
    "i": ["## ", ".. ", "## ", "## ", "## ", ".. "],
    "j": ["..  ## ", "..  .. ", "..  ## ", "..  ## ", "..  ## ", "##  rBR"],
    "k": ["##  ..  .. ", "##  ..  ## ", "##  wTL wBR", "##  wBL wTR", "##  ..  ## ", "..  ..  .. "],
    "l": ["##  .. ", "##  .. ", "##  .. ", "##  .. ", "rBL ## ", "..  .. "],
    "m": ["..  ..  ..  ..  .. ", "##  ##  rTR ##  rTR", "##  ..  ##  ..  ## ", "##  ..  ##  ..  ## ", "##  ..  ##  ..  ## ", "..  ..  ..  ..  .. "],
    "n": ["..  ..  ..  .. ", "##  ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "..  ..  ..  .. "],
    "o": ["..  ..  ..  .. ", "rTL ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "p": ["..  ..  ..  .. ", "##  ##  ##  rTR", "##  ..  ..  ## ", "##  ##  ##  rBR", "##  ..  ..  .. ", "##  ..  ..  .. "],
    "q": ["..  ..  ..  .. ", "rTL ##  ##  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "..  ..  ..  ## ", "..  ..  ..  ## "],
    "r": ["..  ..  .. ", "rTL ##  rTR", "##  ..  .. ", "##  ..  .. ", "##  ..  .. ", "..  ..  .. "],
    "s": ["..  ..  ..  .. ", "rTL TT  TT  TT ", "rBL BB  BB  rTR", "..  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "t": ["..  ##  .. ", "##  ##  ## ", "..  ##  .. ", "..  ##  .. ", "..  rBL ## ", "..  ..  .. "],
    "u": ["..  ..  ..  .. ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "..  ..  ..  .. "],
    "v": ["..  ..  ..  .. ", "##  ..  ..  ## ", "##  ..  ..  ## ", "wBL ##  ##  wBR", "..  wBL wBR .. ", "..  ..  ..  .. "],
    "w": ["..  ..  ..  ..  .. ", "##  ..  ..  ..  ## ", "##  ..  ##  ..  ## ", "##  wTL ##  wTR ## ", "wBL ##  ..  ##  wBR", "..  ..  ..  ..  .. "],
    "x": ["..  ..  .. ", "##  ..  ## ", "wBL ##  wBR", "wTL ##  wTR", "##  ..  ## ", "..  ..  .. "],
    "y": ["..  ..  ..  .. ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "rBL ##  ##  ## ", "rBL ##  ##  rBR"],
    "z": ["..  ..  ..  .. ", "##  ##  ##  ## ", "..  wTL ##  wBR", "wTL ##  wBR .. ", "##  ##  ##  ## ", "..  ..  ..  .. "],

    # --- TABULAR DIGITS 0-9 (Locked wm = 4) ---
    "0": ["rTL ##  ##  rTR", "##  ..  qBR ## ", "##  ..  ..  ## ", "##  qTL ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "1": ["..  wTL ##  .. ", "..  ..  ##  .. ", "..  ..  ##  .. ", "..  ..  ##  .. ", "..  ##  ##  ## ", "..  ..  ..  .. "],
    "2": ["rTL ##  ##  rTR", "..  ..  ..  ## ", "rTL ##  ##  rBR", "##  ..  ..  .. ", "##  ##  ##  ## ", "..  ..  ..  .. "],
    "3": ["rTL ##  ##  rTR", "..  ..  ..  ## ", "..  ##  ##  rBR", "..  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "4": ["##  ..  ..  ## ", "##  ..  ..  ## ", "##  ##  ##  ## ", "..  ..  ..  ## ", "..  ..  ..  ## ", "..  ..  ..  .. "],
    "5": ["##  ##  ##  ## ", "##  ..  ..  .. ", "##  ##  ##  rTR", "..  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "6": ["rTL ##  ##  rTR", "##  ..  ..  .. ", "##  ##  ##  rTR", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "7": ["##  ##  ##  ## ", "..  ..  wTL ## ", "..  wTL ##  wBR", "..  ##  wBR .. ", "..  ##  ..  .. ", "..  ..  ..  .. "],
    "8": ["rTL ##  ##  rTR", "##  ..  ..  ## ", "rBL ##  ##  rBR", "##  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],
    "9": ["rTL ##  ##  rTR", "##  ..  ..  ## ", "rBL ##  ##  ## ", "..  ..  ..  ## ", "rBL ##  ##  rBR", "..  ..  ..  .. "],

    # --- ASCII PUNCTUATION & OPERATORS ---
    "!": ["## ", "## ", "## ", ".. ", "## ", ".. "],
    '"': ["##  ..  ## ", "##  ..  ## ", "..  ..  .. ", "..  ..  .. ", "..  ..  .. ", "..  ..  .. "],
    "#": ["..  ##  ..  ##  .. ", "##  ##  ##  ##  ## ", "..  ##  ..  ##  .. ", "##  ##  ##  ##  ## ", "..  ##  ..  ##  .. ", "..  ..  ..  ..  .. "],
    "$": ["..  ##  ##  .. ", "rTL ##  ##  rTR", "rBL ##  ##  rTR", "rBL ##  ##  rBR", "..  ##  ##  .. ", "..  ..  ..  .. "],
    "%": ["##  ..  ..  wTL ## ", "..  ..  wTL ##  wBR", "..  wTL ##  wBR .. ", "wTL ##  wBR ..  .. ", "##  wBR ..  ..  ## ", "..  ..  ..  ..  .. "],
    "&": ["rTL ##  rTR .. ", "##  ..  ##  .. ", "rTL ##  rBR .. ", "##  ..  wBL ## ", "rBL ##  ##  ## ", "..  ..  ..  .. "],
    "'": ["## ", "## ", ".. ", ".. ", ".. ", ".. "],
    "(": ["rTL ## ", "##  .. ", "##  .. ", "##  .. ", "rBL ## ", "..  .. "],
    ")": ["##  rTR", "..  ## ", "..  ## ", "..  ## ", "##  rBR", "..  .. "],
    "*": ["wBL ##  wBR", "wTL ##  wTR", "..  ..  .. ", "..  ..  .. ", "..  ..  .. ", "..  ..  .. "],
    "+": ["..  ..  .. ", "..  ##  .. ", "##  ##  ## ", "..  ##  .. ", "..  ..  .. ", "..  ..  .. "],
    ",": [".. ", ".. ", ".. ", ".. ", "## ", "wBR"],
    "-": ["..  ..  .. ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. ", "..  ..  .. ", "..  ..  .. "],
    ".": [".. ", ".. ", ".. ", ".. ", "## ", ".. "],
    "/": ["..  ..  wTL ## ", "..  wTL ##  wBR", "wTL ##  wBR .. ", "##  wBR ..  .. ", "##  ..  ..  .. ", "..  ..  ..  .. "],
    ":": [".. ", "## ", ".. ", "## ", ".. ", ".. "],
    ";": [".. ", "## ", ".. ", ".. ", "## ", "wBR"],
    "<": ["..  ..  wTL", "..  wTL ## ", "wTL ##  .. ", "wBL ##  .. ", "..  wBL ## ", "..  ..  .. "],
    "=": ["..  ..  .. ", "##  ##  ## ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. ", "..  ..  .. "],
    ">": ["wTR ..  .. ", "##  wTR .. ", "..  ##  wTR", "..  ##  wBR", "##  wBR .. ", "..  ..  .. "],
    "?": ["rTL ##  ##  rTR", "..  ..  ..  ## ", "..  rTL ##  rBR", "..  ..  ..  .. ", "..  ##  ..  .. ", "..  ..  ..  .. "],
    "@": ["rTL ##  ##  ##  rTR", "##  ..  ..  ..  ## ", "##  ..  ##  ##  ## ", "##  ..  ##  ..  ## ", "rBL ##  ##  ##  rBR", "..  ..  ..  ..  .. "],
    "[": ["##  ## ", "##  .. ", "##  .. ", "##  .. ", "##  ## ", "..  .. "],
    "\\": ["##  wTR ..  .. ", "wBL ##  wTR .. ", "..  wBL ##  wTR", "..  ..  wBL ## ", "..  ..  ..  ## ", "..  ..  ..  .. "],
    "]": ["##  ## ", "..  ## ", "..  ## ", "..  ## ", "##  ## ", "..  .. "],
    "^": ["..  wTL wTR .. ", "wTL ##  ##  wTR", "..  ..  ..  .. ", "..  ..  ..  .. ", "..  ..  ..  .. ", "..  ..  ..  .. "],
    "_": ["..  ..  .. ", "..  ..  .. ", "..  ..  .. ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. "],
    "`": ["##  .. ", "wBL ## ", "..  .. ", "..  .. ", "..  .. ", "..  .. "],
    "{": ["..  rTL ## ", "..  ##  .. ", "##  rBR .. ", "..  ##  .. ", "..  rBL ## ", "..  ..  .. "],
    "|": ["## ", "## ", "## ", "## ", "## ", ".. "],
    "}": ["##  rTR .. ", "..  ##  .. ", "..  rBL ## ", "..  ##  .. ", "##  rBR .. ", "..  ..  .. "],
    "~": ["..  ..  ..  .. ", "rTL ##  wTR .. ", "wBL ..  wBL rBR", "..  ..  ..  .. ", "..  ..  ..  .. ", "..  ..  ..  .. "],

    # --- CORE SI / TELEMETRY SYMBOLS ---
    "°": ["rTL TT  rTR", "LL  ..  RR ", "rBL BB  rBR", "..  ..  .. ", "..  ..  .. ", "..  ..  .. "],
    "±": ["..  ##  .. ", "##  ##  ## ", "..  ##  .. ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. "],
    "µ": ["..  ..  ..  .. ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ..  ..  ## ", "##  ##  ##  rBR", "##  ..  ..  .. "],
    "Ω": ["rTL ##  ##  rTR", "##  ..  ..  ## ", "##  ..  ..  ## ", "wBL ..  ..  wBR", "##  LL  RR  ## ", "..  ..  ..  .. "],
    "×": ["..  ..  .. ", "##  ..  ## ", "wBL ##  wBR", "wTL ##  wTR", "##  ..  ## ", "..  ..  .. "],
    "÷": ["..  ##  .. ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. ", "..  ##  .. ", "..  ..  .. "],
    "≤": ["..  wTL ## ", "wTL ##  .. ", "..  wBL ## ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. "],
    "≥": ["##  wTR .. ", "..  ##  wTR", "##  wBR .. ", "..  ..  .. ", "##  ##  ## ", "..  ..  .. "],
    "≠": ["..  ..  wTL ## ", "##  ##  ##  ## ", "..  wTL ##  wBR", "##  ##  ##  ## ", "##  wBR ..  .. ", "..  ..  ..  .. "],
    "↑": ["..  wTL wTR .. ", "wTL ##  ##  wTR", "..  ##  ##  .. ", "..  ##  ##  .. ", "..  ##  ##  .. ", "..  ..  ..  .. "],
    "↓": ["..  ##  ##  .. ", "..  ##  ##  .. ", "..  ##  ##  .. ", "wBL ##  ##  wBR", "..  wBL wBR .. ", "..  ..  ..  .. "],
    "←": ["..  wTL ..  .. ", "wTL ##  ##  ## ", "wBL ##  ##  ## ", "..  wBL ..  .. ", "..  ..  ..  .. ", "..  ..  ..  .. "],
    "→": ["..  ..  wTR .. ", "##  ##  ##  wTR", "##  ##  ##  wBR", "..  ..  wBR .. ", "..  ..  ..  .. ", "..  ..  ..  .. "],
}


# =============================================================================
# 3. COMPILER & STYLE DERIVATION ENGINE (normal, bold, italic, condensed)
# =============================================================================

def _condense_tokens(tokens: list[list[str]]) -> list[list[str]]:
    """
    Removes 1 column on wm >= 4 glyphs to form a condensed strike:
    1) Drops an empty outer column first (preserves primary stems on glyphs like '1').
    2) Otherwise drops the sparsest interior column (1 .. wm-2).
    """
    wm = len(tokens[0])
    if wm < 4:
        return tokens

    # Prefer dropping an all-empty outer margin column if present
    if all(row[0] == ".." for row in tokens):
        drop_col = 0
    elif all(row[wm - 1] == ".." for row in tokens):
        drop_col = wm - 1
    else:
        # Pick the interior column with the fewest non-empty cells
        interior_counts = [
            (sum(1 for row in tokens if row[c] != ".."), c)
            for c in range(1, wm - 1)
        ]
        drop_col = min(interior_counts)[1]

    return [row[:drop_col] + row[drop_col + 1:] for row in tokens]


def compile_glyph(rows: list[str], cell_px: int, style: str = "normal") -> np.ndarray:
    """Compiles a symbolic macro-grid into a 1-bit bitmap with optional style transform."""
    tokens = [r.split() for r in rows]
    if "condensed" in style:
        tokens = _condense_tokens(tokens)

    hm, wm = len(tokens), len(tokens[0])
    bmp = np.zeros((hm * cell_px, wm * cell_px), dtype=bool)
    for r in range(hm):
        for c in range(wm):
            bmp[r * cell_px:(r + 1) * cell_px, c * cell_px:(c + 1) * cell_px] = (
                render_primitive(tokens[r][c], cell_px)
            )

    if "bold" in style:
        # Physical +1px horizontal stem expansion (widens canvas by +1px to protect counters)
        h, w = bmp.shape
        bold_bmp = np.zeros((h, w + 1), dtype=bool)
        bold_bmp[:, :w] |= bmp
        bold_bmp[:, 1:w + 1] |= bmp
        bmp = bold_bmp

    if "italic" in style:
        # 16-degree top-right shear
        h, w = bmp.shape
        base_r = h - cell_px
        max_shift = max(1, int(round(base_r * math.tan(math.radians(16.0)))))
        min_shift = int(round((base_r - (h - 1)) * math.tan(math.radians(16.0))))
        total_shift = max_shift - min_shift
        it_bmp = np.zeros((h, w + total_shift), dtype=bool)
        for r in range(h):
            dx = int(round((base_r - r) * math.tan(math.radians(16.0)))) - min_shift
            it_bmp[r, dx:dx + w] = bmp[r, :]
        bmp = it_bmp

    return bmp


# =============================================================================
# 4. DETERMINISTIC GATEKEEPER (Honest Pass/Fail — No Silent Overrides)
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
    """Returns real failure codes (empty list = strict Profile A PASS)."""
    if not np.any(bmp):
        return []
    fails = []

    # 1. 2x2 Checkerboard scan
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
# 5. PROOF SHEET & 200x200 1:1 HARDWARE EXPORT RENDERER
# =============================================================================

def blit_bitmap(
    canvas: Image.Image,
    bmp: np.ndarray,
    x: int,
    y: int,
    zoom: int = 1,
    fg=(16, 16, 16),
    bg=(238, 235, 224),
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
    style: str = "normal",
    invert_bg: bool = False,
):
    cursor = x
    for ch in text:
        if ch not in GLYPHS:
            cursor += cell_px * 3 + gap_px
            continue
        bmp = compile_glyph(GLYPHS[ch], cell_px, style=style)
        h, w = bmp.shape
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
    """200x200 1:1 SYS TELEMETRY screen for physical hardware inspection."""
    epd = np.zeros((200, 200), dtype=bool)
    epd[0:14, 0:200] = True
    render_epd_string(epd, "SYS TELEMETRY 188DPI", 3, 2, cell_px=2, gap_px=2, invert_bg=True)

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
        "The quick brown fox!",
    ]
    y = 18
    for line in lines:
        render_epd_string(epd, line, 2, y, cell_px=2, gap_px=2)
        y += 15
    return epd


def build_multistrike_style_screen() -> np.ndarray:
    """200x200 1:1 Multi-Strike + Style comparison screen (all lines fit within 200px)."""
    epd = np.zeros((200, 200), dtype=bool)
    render_epd_string(epd, "NORMAL 10px ±24.8°C", 4, 4, cell_px=2, gap_px=2, style="normal")
    render_epd_string(epd, "BOLD   10px ±24.8°C", 4, 20, cell_px=2, gap_px=2, style="bold")
    render_epd_string(epd, "ITALIC 10px ±24.8°", 4, 36, cell_px=2, gap_px=2, style="italic")
    render_epd_string(epd, "CONDENSED 0123456789", 4, 52, cell_px=2, gap_px=2, style="condensed")
    render_epd_string(epd, "15px HANN 80Ω", 4, 72, cell_px=3, gap_px=3, style="normal")
    render_epd_string(epd, "15px BOLD 80Ω", 4, 96, cell_px=3, gap_px=3, style="bold")
    render_epd_string(epd, "±24.8°C", 4, 122, cell_px=4, gap_px=4, style="normal")
    render_epd_string(epd, "80.5Ω", 4, 156, cell_px=6, gap_px=4, style="normal")
    return epd


def generate_production_proof():
    font_sm = ImageFont.load_default()
    specimen_chars = [c for c in GLYPHS.keys() if c != " "]

    strikes = [
        ("10px (2x2)", 2, 3),
        ("15px (3x3)", 3, 2),
        ("20px (4x4)", 4, 2),
        ("30px (6x6)", 6, 1),
    ]

    W, H = 1860, 2600
    img = Image.new("RGB", (W, H), (28, 30, 34))
    draw = ImageDraw.Draw(img)

    draw.text((24, 16), f"SPEC-EPD-TILE-001 // PRODUCTION PROOF SHEET ({len(GLYPHS)} GLYPHS: 95 ASCII + 13 CORE SI)", fill=(245, 200, 75), font=font_sm)
    draw.text((24, 34), "Target: 200x200 px, 188 DPI, 1 bpp Bilevel EPD | Badges: OK (Profile A) | B:HLN (Profile B @10px) | RED = Hard Failure", fill=(180, 185, 195), font=font_sm)

    # PANEL 1: 20 Primitives
    draw.text((24, 58), "PANEL 1: 20 SYMBOLIC PRIMITIVES (2x2, 3x3, 4x4, 6x6 expansion)", fill=(240, 240, 240), font=font_sm)
    px0, py0 = 24, 78
    for idx, tok in enumerate(PRIMITIVE_ORDER):
        col, row = idx % 10, idx // 10
        bx, by = px0 + col * 180, py0 + row * 84
        draw.rectangle([bx, by, bx + 172, by + 76], fill=(40, 43, 49), outline=(70, 74, 82))
        draw.text((bx + 6, by + 4), tok, fill=(245, 200, 75), font=font_sm)
        cx = bx + 8
        for cell_n, zoom in [(2, 7), (3, 6), (4, 5), (6, 4)]:
            p_bmp = render_primitive(tok, cell_n)
            blit_bitmap(img, p_bmp, cx, by + 20, zoom=zoom, fg=(245, 185, 55), bg=(22, 23, 26), grid_color=(50, 52, 58))
            cx += cell_n * zoom + 8

    # PANEL 2: 107 Non-Space Glyphs Multi-Strike Matrix + Live Gatekeeper
    sy = 260
    draw.text((24, sy), f"PANEL 2: {len(specimen_chars)}-GLYPH MULTI-STRIKE SPECIMEN MATRIX & LIVE GATEKEEPER AUDIT", fill=(240, 240, 240), font=font_sm)
    sy += 20

    summary_lines = []
    for label, cell_px, zoom in strikes:
        pass_a, prof_b_ok, hard_fails = 0, 0, []
        draw.text((24, sy), f"Strike {label} ({zoom}x zoom):", fill=(150, 215, 255), font=font_sm)
        sy += 16
        gx = 24
        row_h = 6 * cell_px * zoom + 20
        for ch in specimen_chars:
            bmp = compile_glyph(GLYPHS[ch], cell_px)
            fails = audit_bitmap(bmp)
            box_w = bmp.shape[1] * zoom
            slot_w = max(box_w + 10, 40)
            if gx + slot_w > W - 24:
                gx = 24
                sy += row_h + 6

            blit_bitmap(img, bmp, gx, sy, zoom=zoom)
            if not fails:
                badge, b_color = "OK", (90, 210, 120)
                pass_a += 1
            elif ch in PROFILE_B_GLYPHS and fails == ["HLN"] and cell_px == 2:
                badge, b_color = "B:HLN", (245, 195, 70)
                prof_b_ok += 1
            else:
                badge, b_color = ",".join(fails), (255, 85, 85)
                hard_fails.append(f"{ch}:{badge}")

            draw.text((gx, sy + 6 * cell_px * zoom + 2), f"{ch}:{badge}", fill=b_color, font=font_sm)
            gx += slot_w
        sy += row_h + 14
        summary_lines.append(
            f"{label}: {pass_a}/{len(specimen_chars)} Profile-A PASS | {prof_b_ok} Profile-B (@10px) | {len(hard_fails)} HARD FAIL {hard_fails}"
        )

    # PANEL 3: 200x200 1:1 & 3x Zoom Hardware Previews
    epd_tel = build_telemetry_screen()
    epd_ms = build_multistrike_style_screen()

    Image.fromarray((~epd_tel).astype(np.uint8) * 255, mode="L").convert("1").save("epd_telemetry_200x200.png")
    Image.fromarray((~epd_ms).astype(np.uint8) * 255, mode="L").convert("1").save("epd_multistrike_200x200.png")

    py_epd = sy + 10
    needed_h = py_epd + 650
    if needed_h > H:
        expanded = Image.new("RGB", (W, needed_h), (28, 30, 34))
        expanded.paste(img, (0, 0))
        img = expanded
        draw = ImageDraw.Draw(img)

    draw.text((24, py_epd), "PANEL 3: 200x200 EPD SIMULATIONS (Left: SYS TELEMETRY 1:1 & 3x | Right: Multi-Strike & Styles 1:1 & 3x)", fill=(240, 240, 240), font=font_sm)
    blit_bitmap(img, epd_tel, 24, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_tel, 240, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_ms, 880, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_ms, 1096, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))

    final_h = py_epd + 640
    img = img.crop((0, 0, W, final_h))
    img.save("epd_production_proof.png")

    print("Generated:")
    print("  - epd_production_proof.png")
    print("  - epd_telemetry_200x200.png")
    print("  - epd_multistrike_200x200.png")
    print(f"\nGatekeeper Summary ({len(specimen_chars)} non-space glyphs, {len(GLYPHS)} total):")
    for s in summary_lines:
        print(" ", s)


if __name__ == "__main__":
    generate_production_proof()
