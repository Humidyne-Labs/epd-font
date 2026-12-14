"""Sigma-14 Movable Sub-Cells Tile-Grammar Compiler (SPEC-EPD-TILE-001 v2.0)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np
from ortools.sat.python import cp_model
from scipy.ndimage import binary_erosion, label

# 14 Valid 2x2 Sub-Pixel Tiles (Excludes the two 1px checkerboard diagonals)
TILE_DEFS: list[tuple[str, list[list[int]]]] = [
    (" ", [[0, 0], [0, 0]]),  # 0: Empty
    ("█", [[1, 1], [1, 1]]),  # 1: Full block
    ("▀", [[1, 1], [0, 0]]),  # 2: Top half
    ("▄", [[0, 0], [1, 1]]),  # 3: Bottom half
    ("▌", [[1, 0], [1, 0]]),  # 4: Left half
    ("▐", [[0, 1], [0, 1]]),  # 5: Right half
    ("▛", [[1, 1], [1, 0]]),  # 6: TL outer / BR chamfer
    ("▜", [[1, 1], [0, 1]]),  # 7: TR outer / BL chamfer
    ("▙", [[1, 0], [1, 1]]),  # 8: BL outer / TR chamfer
    ("▟", [[0, 1], [1, 1]]),  # 9: BR outer / TL chamfer
    ("▘", [[1, 0], [0, 0]]),  # 10: TL quadrant
    ("▝", [[0, 1], [0, 0]]),  # 11: TR quadrant
    ("▖", [[0, 0], [1, 0]]),  # 12: BL quadrant
    ("▗", [[0, 0], [0, 1]]),  # 13: BR quadrant
]

TILE_MATRICES = np.array([m for _, m in TILE_DEFS], dtype=np.int32)
ID_TO_SYM: dict[int, str] = {idx: sym for idx, (sym, _) in enumerate(TILE_DEFS)}
SYM_TO_ID: dict[str, int] = {sym: idx for idx, (sym, _) in enumerate(TILE_DEFS)}

# Deterministic 3x3 LUT for 1.5x (15px) expansion: preserves >=2px stroke floor & counter clearance
TILE_LUT_3X3 = np.array(
    [
        [[0, 0, 0], [0, 0, 0], [0, 0, 0]],  # 0: " "
        [[1, 1, 1], [1, 1, 1], [1, 1, 1]],  # 1: "█"
        [[1, 1, 1], [1, 1, 1], [0, 0, 0]],  # 2: "▀"
        [[0, 0, 0], [1, 1, 1], [1, 1, 1]],  # 3: "▄"
        [[1, 1, 0], [1, 1, 0], [1, 1, 0]],  # 4: "▌"
        [[0, 1, 1], [0, 1, 1], [0, 1, 1]],  # 5: "▐"
        [[1, 1, 1], [1, 1, 1], [1, 1, 0]],  # 6: "▛"
        [[1, 1, 1], [1, 1, 1], [0, 1, 1]],  # 7: "▜"
        [[1, 1, 0], [1, 1, 1], [1, 1, 1]],  # 8: "▙"
        [[0, 1, 1], [1, 1, 1], [1, 1, 1]],  # 9: "▟"
        [[1, 1, 0], [1, 1, 0], [0, 0, 0]],  # 10: "▘"
        [[0, 1, 1], [0, 1, 1], [0, 0, 0]],  # 11: "▝"
        [[0, 0, 0], [1, 1, 0], [1, 1, 0]],  # 12: "▖"
        [[0, 0, 0], [0, 1, 1], [0, 1, 1]],  # 13: "▗"
    ],
    dtype=np.int32,
)


def grid_to_symbols(tile_grid: np.ndarray) -> list[str]:
    """Convert an (Hm, Wm) integer tile grid into Sigma-14 string rows."""
    return ["".join(ID_TO_SYM[int(tid)] for tid in row) for row in tile_grid]


def symbols_to_grid(rows: Sequence[str]) -> np.ndarray:
    """Parse Sigma-14 string rows into an (Hm, Wm) integer tile grid."""
    if not rows:
        raise ValueError("Tile symbol grid cannot be empty")
    width = len(rows[0])
    if width == 0:
        raise ValueError("Tile symbol row width cannot be zero")
    out = np.zeros((len(rows), width), dtype=np.int32)
    for r, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"Inconsistent row width at row {r}: expected {width}, got {len(row)}")
        for c, ch in enumerate(row):
            if ch not in SYM_TO_ID:
                raise ValueError(f"Illegal tile symbol {ch!r} at ({r}, {c}); must be in Sigma-14")
            out[r, c] = SYM_TO_ID[ch]
    return out


def _has_checkerboard(window: np.ndarray) -> bool:
    """Return True if any 2x2 sub-window is a diagonal checkerboard."""
    h, w = window.shape
    for r in range(h - 1):
        for c in range(w - 1):
            sub = window[r : r + 2, c : c + 2]
            if (sub[0, 0] == 1 and sub[0, 1] == 0 and sub[1, 0] == 0 and sub[1, 1] == 1) or (
                sub[0, 0] == 0 and sub[0, 1] == 1 and sub[1, 0] == 1 and sub[1, 1] == 0
            ):
                return True
    return False


def is_valid_pair_h(t_left: int, t_right: int, strict_2px: bool = True) -> bool:
    """Validate horizontal seam (2x4 physical px) against checkerboards and interior 1px hairlines."""
    m = np.hstack([TILE_MATRICES[t_left], TILE_MATRICES[t_right]])
    if _has_checkerboard(m):
        return False
    if strict_2px:
        for r in range(2):
            if m[r, 0] == 0 and m[r, 1] == 1 and m[r, 2] == 0:
                return False
            if m[r, 1] == 0 and m[r, 2] == 1 and m[r, 3] == 0:
                return False
    return True


def is_valid_pair_v(t_top: int, t_bot: int, strict_2px: bool = True) -> bool:
    """Validate vertical seam (4x2 physical px) against checkerboards and interior 1px hairlines."""
    m = np.vstack([TILE_MATRICES[t_top], TILE_MATRICES[t_bot]])
    if _has_checkerboard(m):
        return False
    if strict_2px:
        for c in range(2):
            if m[0, c] == 0 and m[1, c] == 1 and m[2, c] == 0:
                return False
            if m[1, c] == 0 and m[2, c] == 1 and m[3, c] == 0:
                return False
    return True


def expand_tiles(tile_grid: np.ndarray, mode: str = "1x") -> np.ndarray:
    """Expand Hm x Wm tile IDs to 1bpp bool bitmap ('1x' -> 2x2, '1.5x' -> 3x3 LUT, '2x' -> 4x4)."""
    hm, wm = tile_grid.shape
    if mode == "1.5x":
        bmp = np.zeros((hm * 3, wm * 3), dtype=bool)
        for r in range(hm):
            for c in range(wm):
                bmp[r * 3 : (r + 1) * 3, c * 3 : (c + 1) * 3] = TILE_LUT_3X3[int(tile_grid[r, c])]
        return bmp
    if mode not in ("1x", "2x"):
        raise ValueError(f"Unsupported expansion mode: {mode!r}")

    scale = 2 if mode == "2x" else 1
    bmp = np.zeros((hm * 2, wm * 2), dtype=bool)
    for r in range(hm):
        for c in range(wm):
            bmp[r * 2 : (r + 1) * 2, c * 2 : (c + 1) * 2] = TILE_MATRICES[int(tile_grid[r, c])]
    if scale > 1:
        bmp = np.repeat(np.repeat(bmp, scale, axis=0), scale, axis=1)
    return bmp


def validate_glyph_topology(
    bmp: np.ndarray,
    profile: str = "A",
    expected_fg: int | None = None,
    expected_holes: int | None = None,
) -> dict[str, Any]:
    """
    Deterministic Topology Gate: reports pass/fail conditions with explicit failure codes.
      Profile A: >=2px stroke floor (every foreground pixel inside a 2x2 solid block), >=2x2 empty counter kernel.
      Profile B: >=2px primary stem (when height >= 4 and width >= 3), allows 1px secondary bars/counters, forbids checkerboards & isolated 1x1 px.
      Profile C: micro-register (6x6 super/subscripts & small punctuation), allows 1px strokes/counters, forbids checkerboards & isolated 1x1 px.
    """
    if profile not in ("A", "B", "C"):
        raise ValueError(f"Unknown constraint profile: {profile!r}")

    b = np.asarray(bmp, dtype=bool)
    failures: list[str] = []
    h, w = b.shape if b.ndim == 2 else (0, 0)
    if h == 0 or w == 0:
        return {
            "passed": expected_fg in (None, 0),
            "profile": profile,
            "failures": [] if expected_fg in (None, 0) else [f"FG_MISMATCH(got=0,exp={expected_fg})"],
            "fg_components": 0,
            "holes": 0,
            "isolated_1px": 0,
            "hairline_1px": 0,
            "clogged_holes": 0,
        }

    # 1. Checkerboard audit across full physical bitmap
    if h >= 2 and w >= 2 and _has_checkerboard(b.astype(np.int32)):
        failures.append("CHECKERBOARD_2X2")

    # 2. Connected components (4-conn foreground, 8-conn background holes)
    _, fg_count = label(b, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    padded_bg = np.pad(~b, 1, constant_values=True)
    bg_labeled, bg_count = label(padded_bg, structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
    hole_count = max(0, int(bg_count) - 1)

    if expected_fg is not None and int(fg_count) != expected_fg:
        failures.append(f"FG_MISMATCH(got={int(fg_count)},exp={expected_fg})")
    if expected_holes is not None and hole_count != expected_holes:
        failures.append(f"HOLE_MISMATCH(got={hole_count},exp={expected_holes})")

    # 3. Isolated 1x1 foreground pixels (0 orthogonal neighbors)
    padded_fg = np.pad(b, 1, constant_values=False)
    ortho_neighbors = (
        padded_fg[:-2, 1:-1].astype(np.int32)
        + padded_fg[2:, 1:-1].astype(np.int32)
        + padded_fg[1:-1, :-2].astype(np.int32)
        + padded_fg[1:-1, 2:].astype(np.int32)
    )
    isolated_1px = int(np.sum(b & (ortho_neighbors == 0)))
    if isolated_1px > 0:
        failures.append(f"ISOLATED_1PX(count={isolated_1px})")

    # 4. Profile A & B morphological stroke/counter audits
    covered_by_2x2 = np.zeros_like(b)
    if h >= 2 and w >= 2:
        for r in range(h - 1):
            for c in range(w - 1):
                if b[r, c] and b[r, c + 1] and b[r + 1, c] and b[r + 1, c + 1]:
                    covered_by_2x2[r : r + 2, c : c + 2] = True

    hairline_1px = 0
    clogged_holes = 0
    if profile == "A":
        hairline_1px = int(np.sum(b & ~covered_by_2x2))
        if hairline_1px > 0:
            failures.append(f"HAIRLINE_LT_2PX(pixels={hairline_1px})")

        for hole_id in range(2, int(bg_count) + 1):
            hole_mask = bg_labeled[1:-1, 1:-1] == hole_id
            has_2x2_clear = bool(np.any(binary_erosion(hole_mask, structure=np.ones((2, 2), dtype=bool))))
            if not has_2x2_clear:
                clogged_holes += 1
        if clogged_holes > 0:
            failures.append(f"COUNTER_LT_2X2(clogged={clogged_holes})")
    elif profile == "B" and np.any(b) and h >= 4 and w >= 3 and not np.any(covered_by_2x2):
        failures.append("PRIMARY_STEM_LT_2PX")

    return {
        "passed": len(failures) == 0,
        "profile": profile,
        "failures": failures,
        "fg_components": int(fg_count),
        "holes": hole_count,
        "isolated_1px": isolated_1px,
        "hairline_1px": hairline_1px,
        "clogged_holes": clogged_holes,
    }


def compute_aligned_hamming(bmp_a: np.ndarray, bmp_b: np.ndarray) -> int:
    """Compute physical pixel Hamming distance on a bottom-left aligned union canvas."""
    a = np.asarray(bmp_a, dtype=bool)
    b = np.asarray(bmp_b, dtype=bool)
    h = max(a.shape[0], b.shape[0])
    w = max(a.shape[1], b.shape[1])
    ca = np.zeros((h, w), dtype=bool)
    cb = np.zeros((h, w), dtype=bool)
    ca[h - a.shape[0] :, : a.shape[1]] = a
    cb[h - b.shape[0] :, : b.shape[1]] = b
    return int(np.sum(ca ^ cb))


def validate_anti_confusables(
    glyph_bitmaps: dict[int, np.ndarray],
    pairs: Sequence[tuple[int, int]],
    min_hamming_px: int = 4,
) -> list[dict[str, Any]]:
    """Verify non-aliased confusable glyph pairs maintain >= min_hamming_px separation."""
    violations: list[dict[str, Any]] = []
    for cp_a, cp_b in pairs:
        if cp_a not in glyph_bitmaps or cp_b not in glyph_bitmaps:
            continue
        dist = compute_aligned_hamming(glyph_bitmaps[cp_a], glyph_bitmaps[cp_b])
        if dist < min_hamming_px:
            violations.append(
                {
                    "pair": (f"U+{cp_a:04X}", f"U+{cp_b:04X}"),
                    "hamming_px": dist,
                    "min_required_px": min_hamming_px,
                }
            )
    return violations


def solve_tile_glyph(
    target_bmp: np.ndarray,
    hm: int = 5,
    wm: int = 4,
    profile: str = "A",
    fg_weight: int = 3,
    bg_weight: int = 2,
    expected_holes: int | None = None,
    max_time_seconds: float = 1.0,
) -> np.ndarray | None:
    """
    Solve for an optimal Hm x Wm Sigma-14 tile grid matching a (2*Hm, 2*Wm) binary target.
    Uses class-balanced weights (fg_weight > bg_weight) so sparse glyphs are preserved.
    """
    target = np.asarray(target_bmp, dtype=bool)
    if target.shape != (hm * 2, wm * 2):
        raise ValueError(f"Expected target_bmp shape {(hm * 2, wm * 2)}, got {target.shape}")

    strict = profile == "A"
    allowed_h = [(l_id, r_id) for l_id in range(14) for r_id in range(14) if is_valid_pair_h(l_id, r_id, strict)]
    allowed_v = [(t_id, b_id) for t_id in range(14) for b_id in range(14) if is_valid_pair_v(t_id, b_id, strict)]

    model = cp_model.CpModel()
    tiles = [[model.new_int_var(0, 13, f"t_{r}_{c}") for c in range(wm)] for r in range(hm)]

    for r in range(hm):
        for c in range(wm - 1):
            model.add_allowed_assignments([tiles[r][c], tiles[r][c + 1]], allowed_h)
    for r in range(hm - 1):
        for c in range(wm):
            model.add_allowed_assignments([tiles[r][c], tiles[r + 1][c]], allowed_v)

    # Link physical pixel BoolVars and ban 2x2 diagonal checkerboards across all profiles (including 4-tile corners)
    ph, pw = hm * 2, wm * 2
    px_vars = [[model.new_bool_var(f"px_{pr}_{pc}") for pc in range(pw)] for pr in range(ph)]
    for pr in range(ph):
        for pc in range(pw):
            tile_px_table = [(tid, int(TILE_MATRICES[tid][pr % 2, pc % 2])) for tid in range(14)]
            model.add_allowed_assignments([tiles[pr // 2][pc // 2], px_vars[pr][pc]], tile_px_table)

    for pr in range(ph - 1):
        for pc in range(pw - 1):
            model.add_forbidden_assignments(
                [px_vars[pr][pc], px_vars[pr][pc + 1], px_vars[pr + 1][pc], px_vars[pr + 1][pc + 1]],
                [(1, 0, 0, 1), (0, 1, 1, 0)],
            )

    # Ban isolated 1x1 pixels across all profiles (A, B, C)
    for pr in range(ph):
        for pc in range(pw):
            ortho = [
                px_vars[nr][nc]
                for nr, nc in ((pr - 1, pc), (pr + 1, pc), (pr, pc - 1), (pr, pc + 1))
                if 0 <= nr < ph and 0 <= nc < pw
            ]
            if ortho:
                model.add_bool_or([px_vars[pr][pc].negated(), *ortho])

    # Hoist 2x2 solid foreground block BoolVars for Profile A (all pixels) and Profile B (primary stem)
    b2_vars: list[list[cp_model.IntVar]] = []
    if profile in ("A", "B") and ph >= 2 and pw >= 2:
        b2_vars = [[model.new_bool_var(f"b2_{pr}_{pc}") for pc in range(pw - 1)] for pr in range(ph - 1)]
        for pr in range(ph - 1):
            for pc in range(pw - 1):
                quad = [px_vars[pr][pc], px_vars[pr][pc + 1], px_vars[pr + 1][pc], px_vars[pr + 1][pc + 1]]
                model.add_bool_and(quad).only_enforce_if(b2_vars[pr][pc])
                model.add_bool_or([q.negated() for q in quad]).only_enforce_if(b2_vars[pr][pc].negated())

    if strict:
        left_forbidden = [(4,), (10,), (12,)]
        right_forbidden = [(5,), (11,), (13,)]
        top_forbidden = [(2,), (10,), (11,)]
        bot_forbidden = [(3,), (12,), (13,)]
        for r in range(hm):
            model.add_forbidden_assignments([tiles[r][0]], left_forbidden)
            model.add_forbidden_assignments([tiles[r][wm - 1]], right_forbidden)
        for c in range(wm):
            model.add_forbidden_assignments([tiles[0][c]], top_forbidden)
            model.add_forbidden_assignments([tiles[hm - 1][c]], bot_forbidden)

        for pr in range(ph):
            for pc in range(pw):
                covering = [
                    b2_vars[r0][c0]
                    for r0 in (pr - 1, pr)
                    for c0 in (pc - 1, pc)
                    if 0 <= r0 < ph - 1 and 0 <= c0 < pw - 1
                ]
                model.add_bool_or([px_vars[pr][pc].negated(), *covering])

        # Guarantee at least one physical 2x2 empty counter window per required enclosed hole
        if expected_holes is not None and expected_holes >= 1 and ph >= 6 and pw >= 6:
            e2_vars: list[cp_model.IntVar] = []
            for pr in range(1, ph - 2):
                for pc in range(1, pw - 2):
                    e2 = model.new_bool_var(f"e2_{pr}_{pc}")
                    empty_quad = [
                        px_vars[pr][pc].negated(),
                        px_vars[pr][pc + 1].negated(),
                        px_vars[pr + 1][pc].negated(),
                        px_vars[pr + 1][pc + 1].negated(),
                    ]
                    model.add_bool_and(empty_quad).only_enforce_if(e2)
                    model.add_bool_or([px_vars[pr][pc], px_vars[pr][pc + 1], px_vars[pr + 1][pc], px_vars[pr + 1][pc + 1]]).only_enforce_if(e2.negated())
                    e2_vars.append(e2)
            if len(e2_vars) >= expected_holes:
                model.add(sum(e2_vars) >= expected_holes)
    elif profile == "B" and bool(np.any(target)) and ph >= 4 and pw >= 3 and b2_vars:
        model.add_bool_or([b2_vars[pr][pc] for pr in range(ph - 1) for pc in range(pw - 1)])

    score_terms: list[cp_model.IntVar] = []
    max_patch_score = 4 * max(fg_weight, bg_weight)
    for r in range(hm):
        for c in range(wm):
            patch = target[r * 2 : (r + 1) * 2, c * 2 : (c + 1) * 2]
            weights: list[int] = []
            for tid in range(14):
                cand = TILE_MATRICES[tid].astype(bool)
                tp = int(np.sum(cand & patch))
                tn = int(np.sum(~cand & ~patch))
                weights.append(tp * fg_weight + tn * bg_weight)
            tile_score = model.new_int_var(0, max_patch_score, f"sc_{r}_{c}")
            model.add_element(tiles[r][c], weights, tile_score)
            score_terms.append(tile_score)

    model.maximize(sum(score_terms))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(max_time_seconds)
    status = solver.solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return np.array([[int(solver.value(tiles[r][c])) for c in range(wm)] for r in range(hm)], dtype=np.int32)


def try_derive_condensed(tile_grid: np.ndarray, min_cols: int = 3, profile: str = "A") -> np.ndarray | None:
    """
    Attempt to compress an (Hm, Wm) tile grid by dropping one redundant interior column
    whose newly spliced seam passes topology at both 1x and 1.5x. Returns None if no drop is valid.
    """
    _, wm = tile_grid.shape
    if wm <= min_cols or wm < 4:
        return tile_grid.copy()
    candidates: list[tuple[int, int]] = []
    for c in range(1, wm - 1):
        sim_left = int(np.sum(tile_grid[:, c] == tile_grid[:, c - 1]))
        sim_right = int(np.sum(tile_grid[:, c] == tile_grid[:, c + 1]))
        candidates.append((max(sim_left, sim_right), c))
    candidates.sort(key=lambda item: item[0], reverse=True)

    for _, col in candidates:
        cand = np.delete(tile_grid, col, axis=1)
        if validate_glyph_topology(expand_tiles(cand, "1x"), profile=profile)["passed"] and (
            validate_glyph_topology(expand_tiles(cand, "1.5x"), profile=profile)["passed"]
        ):
            return cand
    return None


def derive_condensed(tile_grid: np.ndarray, min_cols: int = 3, profile: str = "A") -> np.ndarray:
    """Compress an (Hm, Wm) tile grid by dropping a seam-valid interior column, or return a copy."""
    res = try_derive_condensed(tile_grid, min_cols=min_cols, profile=profile)
    return res if res is not None else tile_grid.copy()


def _count_valid_holes(bmp: np.ndarray, profile: str) -> tuple[int, int]:
    """Return (total_enclosed_holes, valid_cleared_holes) for a binary bitmap."""
    b = np.asarray(bmp, dtype=bool)
    padded_bg = np.pad(~b, 1, constant_values=True)
    bg_labeled, bg_count = label(padded_bg, structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
    total = max(0, int(bg_count) - 1)
    valid = 0
    for hid in range(2, int(bg_count) + 1):
        mask = bg_labeled[1:-1, 1:-1] == hid
        if profile == "A":
            if np.any(binary_erosion(mask, structure=np.ones((2, 2), dtype=bool))):
                valid += 1
        elif np.any(mask):
            valid += 1
    return total, valid


def _repair_2x2_coverage(bmp: np.ndarray, min_valid_holes: int) -> np.ndarray:
    """Bridge 1px protrusions/overhangs into 2x2 solid blocks without introducing checkerboards or clogging holes."""
    out = np.asarray(bmp, dtype=bool).copy()
    h, w = out.shape
    if h < 2 or w < 2:
        return out

    for _ in range(h * w):
        covered = np.zeros_like(out)
        for r in range(h - 1):
            for c in range(w - 1):
                if out[r, c] and out[r, c + 1] and out[r + 1, c] and out[r + 1, c + 1]:
                    covered[r : r + 2, c : c + 2] = True
        uncovered = np.argwhere(out & ~covered)
        if len(uncovered) == 0:
            break

        ur, uc = int(uncovered[0][0]), int(uncovered[0][1])
        best_cand: np.ndarray | None = None
        best_cost = 99
        for r0 in (ur - 1, ur):
            for c0 in (uc - 1, uc):
                if not (0 <= r0 < h - 1 and 0 <= c0 < w - 1):
                    continue
                cand = out.copy()
                added = int(4 - np.sum(cand[r0 : r0 + 2, c0 : c0 + 2]))
                cand[r0 : r0 + 2, c0 : c0 + 2] = True
                if _has_checkerboard(cand.astype(np.int32)):
                    continue
                _, valid_holes = _count_valid_holes(cand, "A")
                if valid_holes < min_valid_holes:
                    continue
                if added < best_cost:
                    best_cost = added
                    best_cand = cand
        if best_cand is None:
            break
        out = best_cand
    return out


def derive_bold(
    bmp: np.ndarray,
    profile: str = "A",
    max_width: int | None = None,
) -> np.ndarray:
    """
    Apply +1 px horizontal dilation in physical pixel space while clamping enclosed counters
    (>=2x2 for Profile A, >=1x1 for Profile B) and preserving topology validity.
    """
    src = np.asarray(bmp, dtype=bool)
    if src.size == 0 or not np.any(src):
        return src.copy()

    h, w = src.shape
    if max_width is not None and w <= max_width:
        canvas = np.zeros((h, max_width), dtype=bool)
        canvas[:, :w] = src
        out = canvas.copy()
    else:
        out = np.zeros((h, w + 1), dtype=bool)
        out[:, :w] = src

    src_passed = validate_glyph_topology(out, profile=profile)["passed"]
    padded_bg = np.pad(~out, 1, constant_values=True)
    bg_labeled, bg_count = label(padded_bg, structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
    hole_masks = [bg_labeled[1:-1, 1:-1] == hid for hid in range(2, int(bg_count) + 1)]

    cw = out.shape[1]
    for r in range(h):
        for c in range(cw - 1, 0, -1):
            if out[r, c] or not out[r, c - 1]:
                continue
            cand = out.copy()
            cand[r, c] = True
            if _has_checkerboard(cand.astype(np.int32)):
                continue
            hole_ok = True
            for hm_mask in hole_masks:
                rem = hm_mask & ~cand
                if profile == "A":
                    if not np.any(binary_erosion(rem, structure=np.ones((2, 2), dtype=bool))):
                        hole_ok = False
                        break
                elif profile == "B" and not np.any(rem):
                    hole_ok = False
                    break
            if not hole_ok:
                continue
            if src_passed and not validate_glyph_topology(cand, profile=profile)["passed"]:
                continue
            out = cand
    return out


def _repair_checkerboards(bmp: np.ndarray) -> np.ndarray:
    """Eliminate any 2x2 checkerboard corners by filling the adjacent horizontal pixel."""
    out = bmp.copy()
    h, w = out.shape
    for r in range(h - 1):
        for c in range(w - 1):
            sub = out[r : r + 2, c : c + 2]
            if sub[0, 0] and not sub[0, 1] and not sub[1, 0] and sub[1, 1]:
                out[r, c + 1] = True
            elif not sub[0, 0] and sub[0, 1] and sub[1, 0] and not sub[1, 1]:
                out[r, c] = True
    return out


def _shear_and_repair(src: np.ndarray, baseline_row: int | None, angle_deg: float, profile: str, min_valid_holes: int) -> np.ndarray:
    h, w = src.shape
    r_base = (h - 1) if baseline_row is None else baseline_row
    tan_a = math.tan(math.radians(angle_deg))
    shifts = [math.floor((r_base - r) * tan_a) for r in range(h)]
    min_s = min(shifts)
    max_s = max(shifts)
    new_w = w + (max_s - min_s)
    out = np.zeros((h, new_w), dtype=bool)

    for r in range(h):
        dx = shifts[r] - min_s
        out[r, dx : dx + w] = src[r, :]

    for r in range(h):
        c = 0
        while c < new_w:
            if out[r, c]:
                start = c
                while c < new_w and out[r, c]:
                    c += 1
                if c - start == 1:
                    if c < new_w:
                        out[r, c] = True
                    elif start > 0:
                        out[r, start - 1] = True
            else:
                c += 1

    out = _repair_checkerboards(out)
    if profile == "A":
        out = _repair_2x2_coverage(out, min_valid_holes=min_valid_holes)
    return out


def derive_italic(
    bmp: np.ndarray,
    baseline_row: int | None = None,
    angle_deg: float = 16.0,
    profile: str = "A",
) -> np.ndarray:
    """
    Apply a 16-deg row-shear dx(r) = floor((r_base - r) * tan(angle)) followed by
    horizontal 2px run-length repair, checkerboard cleanup, and Profile A 2x2 coverage repair.
    """
    src = np.asarray(bmp, dtype=bool)
    if src.size == 0 or not np.any(src):
        return src.copy()

    src_passed = validate_glyph_topology(src, profile=profile)["passed"]
    _, orig_valid_holes = _count_valid_holes(src, profile)

    out = _shear_and_repair(src, baseline_row, angle_deg, profile, orig_valid_holes)
    if not src_passed or validate_glyph_topology(out, profile=profile)["passed"]:
        return out

    # Retry with gentler 10-deg shear if 16-deg collapsed a tight counter or left a hairline
    out_soft = _shear_and_repair(src, baseline_row, 10.0, profile, orig_valid_holes)
    if validate_glyph_topology(out_soft, profile=profile)["passed"]:
        return out_soft

    return src.copy()
