"""Stage 2: Unbiased Pixel-Direct CP-SAT solver with explicit aperture protection and TV smoothness."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from ortools.sat.python import cp_model

from epd_v5.align import AlignedDonor
from epd_v5.config import MAX_LAZY_CUTS, SOLVER_TIMEOUT_S, StyleSpec
from epd_v5.topology import CutType, GateStatus, LazyCut, evaluate_topology


@dataclass(frozen=True)
class SolveResult:
    """Deterministic output of coupled Stage 2 Pixel-Direct synthesis + Stage C gate."""

    ch: str
    style_name: str
    admitted: bool
    status: str
    bitmap: np.ndarray
    raw_bmp: np.ndarray
    sdf_hash: str
    ofs_y: int
    donor_baseline_row: int
    phase_sharpness: float
    min_counter_area_px: int | None
    cuts_used: int
    solve_ms: float
    c_fg: int
    c_bg: int


def solve_once(
    w_obj: np.ndarray,
    cov_lo: np.ndarray,
    aperture_mask: np.ndarray,
    style: StyleSpec,
    cuts: list[LazyCut],
    *,
    timeout_s: float = SOLVER_TIMEOUT_S,
    seed: int = 42,
) -> tuple[str, np.ndarray | None]:
    """Solve one unbiased Pixel-Direct CP-SAT iteration."""
    h_cell, w_cell = w_obj.shape
    model = cp_model.CpModel()

    forced_candidates: set[tuple[int, int]] = set()
    for cut in cuts:
        if cut.cut_type is CutType.INCLUSION:
            forced_candidates.update(cut.pixels)

    # Hard-zero protected concave apertures and exterior pixels > 0.50 px outside the outline
    # (unless explicitly requested by a Stage C INCLUSION bridge cut)
    x: list[list[cp_model.IntVar | int]] = [
        [
            model.NewBoolVar(f"x_{r}_{c}")
            if (
                (r, c) in forced_candidates
                or (
                    not bool(aperture_mask[r, c])
                    and (float(cov_lo[r, c]) > 0.0 or int(w_obj[r, c]) >= -500)
                )
            )
            else 0
            for c in range(w_cell)
        ]
        for r in range(h_cell)
    ]

    def px(r: int, c: int) -> cp_model.IntVar | int:
        if 0 <= r < h_cell and 0 <= c < w_cell:
            return x[r][c]
        return 0

    penalties: list[cp_model.LinearExpr] = []

    # 1. Hard ISO: every active pixel needs >= 1 4-neighbor
    for r in range(h_cell):
        for c in range(w_cell):
            if isinstance(x[r][c], int):
                continue
            model.Add(
                x[r][c] <= px(r - 1, c) + px(r + 1, c) + px(r, c - 1) + px(r, c + 1)
            )

    # 2. Hard CHK: zero 2x2 checkerboards
    for r in range(h_cell - 1):
        for c in range(w_cell - 1):
            a, b, d, e = x[r][c], x[r][c + 1], x[r + 1][c], x[r + 1][c + 1]
            if all(isinstance(v, int) for v in (a, b, d, e)):
                continue
            model.Add(a + e - b - d <= 1)
            model.Add(b + d - a - e <= 1)

    # 3. Apex-aware horizontal run-length >= w_stem_min
    for r in range(h_cell):
        for k in range(1, style.w_stem_min):
            pen = style.thin_penalties[min(k - 1, len(style.thin_penalties) - 1)]
            for c in range(w_cell - k + 1):
                window = [x[r][c + i] for i in range(k)]
                if any(isinstance(v, int) for v in window):
                    continue
                slack = model.NewBoolVar(f"sh_{r}_{c}_{k}")
                model.Add(
                    sum(window) <= (k - 1) + px(r, c - 1) + px(r, c + k) + slack
                )
                penalties.append(-pen * slack)

    # 4. Apex-aware vertical run-length >= h_bar_min (when h_bar_min >= 2)
    for c in range(w_cell):
        for k in range(1, style.h_bar_min):
            pen = style.thin_penalties[min(k - 1, len(style.thin_penalties) - 1)]
            for r in range(h_cell - k + 1):
                window = [x[r + i][c] for i in range(k)]
                if any(isinstance(v, int) for v in window):
                    continue
                slack = model.NewBoolVar(f"sv_{r}_{c}_{k}")
                model.Add(
                    sum(window) <= (k - 1) + px(r - 1, c) + px(r + k, c) + slack
                )
                penalties.append(-pen * slack)

    # 5. Vertical-edge Total Variation (TV) smoothness on active candidate transitions
    if style.tv_penalty > 0:
        for r in range(1, h_cell):
            for c in range(w_cell):
                cur, prev = x[r][c], x[r - 1][c]
                if isinstance(cur, int) and isinstance(prev, int):
                    continue
                tv = model.NewBoolVar(f"tv_{r}_{c}")
                model.Add(cur - prev <= tv)
                model.Add(prev - cur <= tv)
                penalties.append(-style.tv_penalty * tv)

    # 6. Stage C polarity-aware pixel lazy cuts
    for cut in cuts:
        terms = [x[r][c] for (r, c) in cut.pixels if not isinstance(x[r][c], int)]
        if not terms:
            continue
        if cut.cut_type is CutType.EXCLUSION:
            model.Add(sum(terms) <= len(terms) - 1)
        else:
            model.Add(sum(terms) >= 1)

    obj_terms = [
        int(w_obj[r, c]) * x[r][c]
        for r in range(h_cell)
        for c in range(w_cell)
        if not isinstance(x[r][c], int) and int(w_obj[r, c]) != 0
    ]
    model.Maximize(sum(obj_terms) + sum(penalties))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = min(timeout_s, 0.8)
    solver.parameters.num_search_workers = 4
    solver.parameters.random_seed = seed

    status = solver.Solve(model)
    status_name = solver.StatusName(status)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return status_name, None

    bmp = np.zeros((h_cell, w_cell), dtype=np.uint8)
    for r in range(h_cell):
        for c in range(w_cell):
            val = x[r][c]
            if not isinstance(val, int) and solver.Value(val):
                bmp[r, c] = 1
    return status_name, bmp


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
    last_fg = 0
    last_bg = 0
    last_min_area: int | None = None
    last_status = "UNSOLVED"

    eff_h_bar = (
        1
        if (donor.donor_bg >= 1 and donor.size_px < 16 and style.h_bar_min > 1)
        else style.h_bar_min
    )
    eff_tv = 0 if donor.donor_fg >= 2 else style.tv_penalty
    effective_style = (
        StyleSpec(
            name=style.name,
            ttf_suffix=style.ttf_suffix,
            w_stem_min=style.w_stem_min,
            h_bar_min=eff_h_bar,
            tv_penalty=eff_tv,
            thin_penalties=style.thin_penalties,
            target_gap_px=style.target_gap_px,
        )
        if (eff_h_bar != style.h_bar_min or eff_tv != style.tv_penalty)
        else style
    )

    for iteration in range(max_cuts + 1):
        status_name, bmp = solve_once(
            donor.w_obj,
            donor.cov_lo,
            donor.aperture_mask,
            effective_style,
            cuts,
            timeout_s=timeout_s,
            seed=seed,
        )
        if bmp is None:
            return SolveResult(
                ch=donor.ch,
                style_name=style.name,
                admitted=False,
                status=status_name,
                bitmap=last_bmp,
                raw_bmp=donor.raw_bmp,
                sdf_hash=donor.sdf_hash,
                ofs_y=donor.ofs_y,
                donor_baseline_row=donor.donor_baseline_row,
                phase_sharpness=donor.phase_sharpness,
                min_counter_area_px=last_min_area,
                cuts_used=iteration,
                solve_ms=(time.perf_counter() - t0) * 1000.0,
                c_fg=last_fg,
                c_bg=last_bg,
            )

        gate = evaluate_topology(
            bmp,
            donor.w_obj,
            expected_fg=donor.donor_fg,
            min_bg_holes=donor.donor_bg,
            donor_hole_masks=donor.donor_hole_masks,
        )
        last_bmp = bmp
        last_fg = gate.c_fg
        last_bg = gate.c_bg
        last_min_area = gate.min_counter_area_px
        last_status = gate.status.value

        if gate.status is GateStatus.ADMITTED:
            return SolveResult(
                ch=donor.ch,
                style_name=style.name,
                admitted=True,
                status="OK" if iteration == 0 else f"CUT:{iteration}",
                bitmap=bmp,
                raw_bmp=donor.raw_bmp,
                sdf_hash=donor.sdf_hash,
                ofs_y=donor.ofs_y,
                donor_baseline_row=donor.donor_baseline_row,
                phase_sharpness=donor.phase_sharpness,
                min_counter_area_px=gate.min_counter_area_px,
                cuts_used=iteration,
                solve_ms=(time.perf_counter() - t0) * 1000.0,
                c_fg=gate.c_fg,
                c_bg=gate.c_bg,
            )

        if iteration == max_cuts or gate.lazy_cut is None or gate.lazy_cut in cuts:
            break
        cuts.append(gate.lazy_cut)

    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=False,
        status=last_status,
        bitmap=last_bmp,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=last_min_area,
        cuts_used=len(cuts),
        solve_ms=(time.perf_counter() - t0) * 1000.0,
        c_fg=last_fg,
        c_bg=last_bg,
    )
