"""Stage 2: Unbiased Pixel-Direct CP-SAT solver with explicit aperture protection and TV smoothness."""

from __future__ import annotations

__all__ = [
    "PixelVar",
    "SolveGrid",
    "SolveResult",
    "solve_glyph",
    "solve_once",
]

import time
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

import numpy as np
from ortools.sat.python import cp_model

from epd_v5.config import MAX_LAZY_CUTS, SOLVER_TIMEOUT_S, StyleSpec
from epd_v5.topology import (
    CutType,
    GateStatus,
    LazyCut,
    TopologyTarget,
    evaluate_topology,
)

if TYPE_CHECKING:
    from numpy.typing import NDArray

    from epd_v5.align import AlignedDonor

PixelVar = cp_model.IntVar | int

EXTERIOR_WEIGHT_FLOOR = -500
SMALL_COUNTER_SIZE_PX = 16
MULTI_COMPONENT_FG = 2


@dataclass(frozen=True, slots=True)
class SolveGrid:
    """Grid-aligned donor objective weights, coverage, and aperture mask for CP-SAT solving."""

    w_obj: NDArray[np.int32]
    cov_lo: NDArray[np.float32]
    aperture_mask: NDArray[np.bool_]


@dataclass(frozen=True, slots=True)
class SolveResult:
    """Deterministic output of coupled Stage 2 Pixel-Direct synthesis + Stage C gate."""

    ch: str
    style_name: str
    admitted: bool
    status: str
    bitmap: NDArray[np.uint8]
    raw_bmp: NDArray[np.uint8]
    sdf_hash: str
    ofs_y: int
    donor_baseline_row: int
    phase_sharpness: float
    min_counter_area_px: int | None
    cuts_used: int
    solve_ms: float
    c_fg: int
    c_bg: int


@dataclass(frozen=True, slots=True)
class _SolveOutcome:
    admitted: bool
    status: str
    bitmap: NDArray[np.uint8]
    min_counter_area_px: int | None
    cuts_used: int
    c_fg: int
    c_bg: int


def _px_at(x: list[list[PixelVar]], r: int, c: int) -> PixelVar:
    if 0 <= r < len(x) and 0 <= c < len(x[0]):
        return x[r][c]
    return 0


def _add_iso_and_chk_constraints(
    model: cp_model.CpModel, x: list[list[PixelVar]]
) -> None:
    """Add hard 4-neighbor ISO and zero-checkerboard (CHK) constraints."""
    h_cell, w_cell = len(x), len(x[0])
    for r in range(h_cell):
        for c in range(w_cell):
            if isinstance(x[r][c], int):
                continue
            model.add(
                x[r][c]
                <= _px_at(x, r - 1, c)
                + _px_at(x, r + 1, c)
                + _px_at(x, r, c - 1)
                + _px_at(x, r, c + 1)
            )
    for r in range(h_cell - 1):
        for c in range(w_cell - 1):
            a, b, d, e = x[r][c], x[r][c + 1], x[r + 1][c], x[r + 1][c + 1]
            if all(isinstance(v, int) for v in (a, b, d, e)):
                continue
            model.add(a + e - b - d <= 1)
            model.add(b + d - a - e <= 1)


def _add_horizontal_run_penalties(
    model: cp_model.CpModel, x: list[list[PixelVar]], style: StyleSpec
) -> list[cp_model.LinearExpr]:
    h_cell, w_cell = len(x), len(x[0])
    penalties: list[cp_model.LinearExpr] = []
    for r in range(h_cell):
        for k in range(1, style.w_stem_min):
            pen = style.thin_penalties[min(k - 1, len(style.thin_penalties) - 1)]
            for c in range(w_cell - k + 1):
                window = [x[r][c + i] for i in range(k)]
                if any(isinstance(v, int) for v in window):
                    continue
                slack = model.new_bool_var(f"sh_{r}_{c}_{k}")
                model.add(
                    sum(window)
                    <= (k - 1) + _px_at(x, r, c - 1) + _px_at(x, r, c + k) + slack
                )
                penalties.append(-pen * slack)
    return penalties


def _add_vertical_run_penalties(
    model: cp_model.CpModel, x: list[list[PixelVar]], style: StyleSpec
) -> list[cp_model.LinearExpr]:
    h_cell, w_cell = len(x), len(x[0])
    penalties: list[cp_model.LinearExpr] = []
    for c in range(w_cell):
        for k in range(1, style.h_bar_min):
            pen = style.thin_penalties[min(k - 1, len(style.thin_penalties) - 1)]
            for r in range(h_cell - k + 1):
                window = [x[r + i][c] for i in range(k)]
                if any(isinstance(v, int) for v in window):
                    continue
                slack = model.new_bool_var(f"sv_{r}_{c}_{k}")
                model.add(
                    sum(window)
                    <= (k - 1) + _px_at(x, r - 1, c) + _px_at(x, r + k, c) + slack
                )
                penalties.append(-pen * slack)
    return penalties


def _add_tv_penalties(
    model: cp_model.CpModel, x: list[list[PixelVar]], style: StyleSpec
) -> list[cp_model.LinearExpr]:
    if style.tv_penalty <= 0:
        return []
    h_cell, w_cell = len(x), len(x[0])
    penalties: list[cp_model.LinearExpr] = []
    for r in range(1, h_cell):
        for c in range(w_cell):
            cur, prev = x[r][c], x[r - 1][c]
            if isinstance(cur, int) and isinstance(prev, int):
                continue
            tv = model.new_bool_var(f"tv_{r}_{c}")
            model.add(cur - prev <= tv)
            model.add(prev - cur <= tv)
            penalties.append(-style.tv_penalty * tv)
    return penalties


def _add_stroke_and_tv_penalties(
    model: cp_model.CpModel,
    x: list[list[PixelVar]],
    style: StyleSpec,
) -> list[cp_model.LinearExpr]:
    """Add apex-aware horizontal/vertical run-length penalties and vertical TV smoothness."""
    return [
        *_add_horizontal_run_penalties(model, x, style),
        *_add_vertical_run_penalties(model, x, style),
        *_add_tv_penalties(model, x, style),
    ]


def _build_pixel_vars(
    model: cp_model.CpModel,
    grid: SolveGrid,
    forced_candidates: set[tuple[int, int]],
) -> list[list[PixelVar]]:
    h_cell, w_cell = grid.w_obj.shape
    rows: list[list[PixelVar]] = []
    for r in range(h_cell):
        row: list[PixelVar] = []
        for c in range(w_cell):
            is_active = (r, c) in forced_candidates or (
                not bool(grid.aperture_mask[r, c])
                and (
                    float(grid.cov_lo[r, c]) > 0.0
                    or int(grid.w_obj[r, c]) >= EXTERIOR_WEIGHT_FLOOR
                )
            )
            row.append(model.new_bool_var(f"x_{r}_{c}") if is_active else 0)
        rows.append(row)
    return rows


def _add_lazy_cuts(
    model: cp_model.CpModel,
    x: list[list[PixelVar]],
    cuts: list[LazyCut],
) -> None:
    for cut in cuts:
        terms = [x[r][c] for (r, c) in cut.pixels if not isinstance(x[r][c], int)]
        if not terms:
            continue
        if cut.cut_type is CutType.EXCLUSION:
            model.add(sum(terms) <= len(terms) - 1)
        else:
            model.add(sum(terms) >= 1)


def _extract_solved_bitmap(
    solver: cp_model.CpSolver,
    x: list[list[PixelVar]],
) -> NDArray[np.uint8]:
    h_cell = len(x)
    w_cell = len(x[0]) if h_cell else 0
    bmp = np.zeros((h_cell, w_cell), dtype=np.uint8)
    for r in range(h_cell):
        for c in range(w_cell):
            val = x[r][c]
            if not isinstance(val, int) and solver.Value(val):
                bmp[r, c] = 1
    return bmp


def solve_once(
    grid: SolveGrid,
    style: StyleSpec,
    cuts: list[LazyCut],
    *,
    timeout_s: float = SOLVER_TIMEOUT_S,
    seed: int = 42,
) -> tuple[str, NDArray[np.uint8] | None]:
    """Solve one unbiased Pixel-Direct CP-SAT iteration."""
    h_cell, w_cell = grid.w_obj.shape
    model = cp_model.CpModel()

    forced_candidates: set[tuple[int, int]] = set()
    for cut in cuts:
        if cut.cut_type is CutType.INCLUSION:
            forced_candidates.update(cut.pixels)

    x = _build_pixel_vars(model, grid, forced_candidates)
    _add_iso_and_chk_constraints(model, x)
    penalties = _add_stroke_and_tv_penalties(model, x, style)
    _add_lazy_cuts(model, x, cuts)

    obj_terms = []
    for r in range(h_cell):
        for c in range(w_cell):
            weight = int(grid.w_obj[r, c])
            if not isinstance(x[r][c], int) and weight != 0:
                obj_terms.append(weight * x[r][c])
    model.maximize(sum(obj_terms) + sum(penalties))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = min(timeout_s, 0.8)
    solver.parameters.num_search_workers = 4
    solver.parameters.random_seed = seed

    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return status_name, None
    return status_name, _extract_solved_bitmap(solver, x)


def _make_solve_result(
    donor: AlignedDonor,
    style: StyleSpec,
    outcome: _SolveOutcome,
    *,
    t0: float,
) -> SolveResult:
    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=outcome.admitted,
        status=outcome.status,
        bitmap=outcome.bitmap,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=outcome.min_counter_area_px,
        cuts_used=outcome.cuts_used,
        solve_ms=(time.perf_counter() - t0) * 1000.0,
        c_fg=outcome.c_fg,
        c_bg=outcome.c_bg,
    )


def solve_glyph(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    max_cuts: int = MAX_LAZY_CUTS,
    timeout_s: float = SOLVER_TIMEOUT_S,
    seed: int = 42,
) -> SolveResult:
    """Run coupled Stage 2 Pixel-Direct CP-SAT + Stage C lazy-cut loop."""
    cuts: list[LazyCut] = []
    t0 = time.perf_counter()
    last_bmp = np.zeros(donor.w_obj.shape, dtype=np.uint8)
    last_fg, last_bg, last_min_area, last_status = 0, 0, None, "UNSOLVED"

    eff_h_bar = (
        1
        if (
            donor.donor_bg >= 1
            and donor.size_px < SMALL_COUNTER_SIZE_PX
            and style.h_bar_min > 1
        )
        else style.h_bar_min
    )
    eff_tv = 0 if donor.donor_fg >= MULTI_COMPONENT_FG else style.tv_penalty
    effective_style = (
        replace(style, h_bar_min=eff_h_bar, tv_penalty=eff_tv)
        if (eff_h_bar != style.h_bar_min or eff_tv != style.tv_penalty)
        else style
    )
    grid = SolveGrid(
        w_obj=donor.w_obj, cov_lo=donor.cov_lo, aperture_mask=donor.aperture_mask
    )
    target = TopologyTarget(
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
    )

    for iteration in range(max_cuts + 1):
        status_name, bmp = solve_once(
            grid, effective_style, cuts, timeout_s=timeout_s, seed=seed
        )
        if bmp is None:
            outcome = _SolveOutcome(
                admitted=False,
                status=status_name,
                bitmap=last_bmp,
                min_counter_area_px=last_min_area,
                cuts_used=iteration,
                c_fg=last_fg,
                c_bg=last_bg,
            )
            return _make_solve_result(donor, style, outcome, t0=t0)

        gate = evaluate_topology(bmp, donor.w_obj, target)
        last_bmp, last_fg, last_bg, last_min_area, last_status = (
            bmp,
            gate.c_fg,
            gate.c_bg,
            gate.min_counter_area_px,
            gate.status.value,
        )

        if gate.status is GateStatus.ADMITTED:
            outcome = _SolveOutcome(
                admitted=True,
                status="OK" if iteration == 0 else f"CUT:{iteration}",
                bitmap=bmp,
                min_counter_area_px=gate.min_counter_area_px,
                cuts_used=iteration,
                c_fg=gate.c_fg,
                c_bg=gate.c_bg,
            )
            return _make_solve_result(donor, style, outcome, t0=t0)
        if iteration == max_cuts or gate.lazy_cut is None or gate.lazy_cut in cuts:
            break
        cuts.append(gate.lazy_cut)

    final_outcome = _SolveOutcome(
        admitted=False,
        status=last_status,
        bitmap=last_bmp,
        min_counter_area_px=last_min_area,
        cuts_used=len(cuts),
        c_fg=last_fg,
        c_bg=last_bg,
    )
    return _make_solve_result(donor, style, final_outcome, t0=t0)
