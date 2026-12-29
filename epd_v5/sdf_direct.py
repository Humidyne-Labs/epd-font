"""Zero-solver 8x grid-fitted SDF rasterizer with read-only OpenCV topology audit."""

from __future__ import annotations

import time

import numpy as np
from ortools.sat.python import cp_model

from epd_v5.align import AlignedDonor
from epd_v5.config import MAX_LAZY_CUTS, SOLVER_TIMEOUT_S, StyleSpec
from epd_v5.solver import SolveResult
from epd_v5.topology import CutType, GateStatus, LazyCut, evaluate_topology


def _remove_isolated_pixels(bmp: np.ndarray) -> np.ndarray:
    """Drop stray single 0-neighbor pixels (8-connected) without breaking diagonals."""
    out = bmp.copy()
    h, w = out.shape
    for r in range(h):
        for c in range(w):
            if not out[r, c]:
                continue
            has_nbr = False
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w and out[nr, nc]:
                        has_nbr = True
                        break
                if has_nbr:
                    break
            if not has_nbr:
                out[r, c] = 0
    return out


def rasterize_sdf_direct(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float | None = None,
) -> SolveResult:
    """Threshold 8x grid-fitted coverage/SDF directly (zero CP-SAT) and audit topology."""
    t0 = time.perf_counter()
    if cov_cutoff is None:
        # Bold uses a slightly lower iso-contour cutoff to keep +1 px stem separation
        # without merging multi-part dots (i, j, ")
        cov_cutoff = 0.42 if style.name == "Bold" else 0.44
    bmp = (donor.cov_lo >= cov_cutoff).astype(np.uint8)
    bmp = _remove_isolated_pixels(bmp)

    gate = evaluate_topology(
        bmp,
        donor.w_obj,
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=(gate.status is GateStatus.ADMITTED),
        status="SDF:OK" if gate.status is GateStatus.ADMITTED else f"SDF:{gate.status.value}",
        bitmap=bmp,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=gate.min_counter_area_px,
        cuts_used=0,
        solve_ms=elapsed_ms,
        c_fg=gate.c_fg,
        c_bg=gate.c_bg,
    )


def _polish_skin_tags(bmp: np.ndarray, donor: AlignedDonor) -> np.ndarray:
    """Remove lone 1-px orthogonal pimples protruding from a flat 3-px bar (e.g. '5' crossbar)."""
    out = bmp.copy()
    h, w = out.shape
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if not out[r, c] or donor.cov_lo[r, c] >= 0.62:
                continue
            # Check 4-neighbors: must attach to exactly 1 flat bar pixel
            nbrs = [
                (r + dr, c + dc, dr, dc)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if out[r + dr, c + dc]
            ]
            if len(nbrs) != 1:
                continue
            br, bc, dr, dc = nbrs[0]
            # The bar pixel (br, bc) must have ink on BOTH perpendicular sides (flat 3-px shelf)
            pr, pc = dc, dr  # perpendicular unit step
            if not (0 <= br + pr < h and 0 <= bc + pc < w and 0 <= br - pr < h and 0 <= bc - pc < w):
                continue
            if not (out[br + pr, bc + pc] and out[br - pr, bc - pc]):
                continue
            # All 5 surrounding pixels on the protruding side must be empty (pure skin tag)
            if out[r + pr, c + pc] or out[r - pr, c - pc]:
                continue
            if out[r - dr, c - dc] or out[r - dr + pr, c - dc + pc] or out[r - dr - pr, c - dc - pc]:
                continue
            out[r, c] = 0
    return out


def _repair_sdf_with_cpsat(
    base_bmp: np.ndarray,
    donor: AlignedDonor,
    cov_cutoff: float,
    initial_cuts: list[LazyCut],
) -> tuple[np.ndarray, int, bool, str, int, int, int | None]:
    """Surgical minimal-Hamming CP-SAT repair anchored to the pure SDF bitmap."""
    h, w = base_bmp.shape
    model = cp_model.CpModel()
    x = [[model.NewBoolVar(f"x_{r}_{c}") for c in range(w)] for r in range(h)]

    # Anchor tightly to base_bmp: flipping confident SDF pixels is expensive,
    # flipping uncertain boundary pixels near cov_cutoff is cheap.
    obj_terms = []
    for r in range(h):
        for c in range(w):
            margin = max(25, round(abs(float(donor.cov_lo[r, c]) - cov_cutoff) * 1000.0))
            if base_bmp[r, c]:
                obj_terms.append(margin * x[r][c])
            else:
                obj_terms.append(-margin * x[r][c])

    # Prevent stray 8-isolated ink pixels
    for r in range(h):
        for c in range(w):
            nbrs = [
                x[r + dr][c + dc]
                for dr in (-1, 0, 1)
                for dc in (-1, 0, 1)
                if (dr != 0 or dc != 0) and 0 <= r + dr < h and 0 <= c + dc < w
            ]
            if nbrs:
                model.Add(sum(nbrs) >= x[r][c])

    # Seed with the initial topology failure cut from base_bmp
    for cut in initial_cuts:
        if not cut.pixels:
            continue
        if cut.cut_type is CutType.INCLUSION:
            model.Add(sum(x[r][c] for r, c in cut.pixels) >= 1)
        else:
            model.Add(sum(x[r][c] for r, c in cut.pixels) <= len(cut.pixels) - 1)

    model.Maximize(sum(obj_terms))

    best_bmp = base_bmp
    cuts_used = len(initial_cuts)
    for _ in range(MAX_LAZY_CUTS):
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = SOLVER_TIMEOUT_S
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 42
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break

        cand = np.array(
            [[solver.Value(x[r][c]) for c in range(w)] for r in range(h)], dtype=np.uint8
        )
        gate = evaluate_topology(
            cand,
            donor.w_obj,
            expected_fg=donor.donor_fg,
            min_bg_holes=donor.donor_bg,
            donor_hole_masks=donor.donor_hole_masks,
            min_counter_area_px=1,
            max_bg_holes=donor.donor_bg,
        )
        best_bmp = cand
        if gate.status is GateStatus.ADMITTED:
            return (
                cand,
                cuts_used,
                True,
                f"HYBRID:REPAIRED({cuts_used})",
                gate.c_fg,
                gate.c_bg,
                gate.min_counter_area_px,
            )
        if gate.lazy_cut is None or not gate.lazy_cut.pixels:
            return (
                cand,
                cuts_used,
                False,
                f"HYBRID:{gate.status.value}",
                gate.c_fg,
                gate.c_bg,
                gate.min_counter_area_px,
            )
        cuts_used += 1
        if gate.lazy_cut.cut_type is CutType.INCLUSION:
            model.Add(sum(x[r][c] for r, c in gate.lazy_cut.pixels) >= 1)
        else:
            model.Add(
                sum(x[r][c] for r, c in gate.lazy_cut.pixels) <= len(gate.lazy_cut.pixels) - 1
            )

    final_gate = evaluate_topology(
        best_bmp,
        donor.w_obj,
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
        max_bg_holes=donor.donor_bg,
    )
    return (
        best_bmp,
        cuts_used,
        final_gate.status is GateStatus.ADMITTED,
        f"HYBRID:{final_gate.status.value}",
        final_gate.c_fg,
        final_gate.c_bg,
        final_gate.min_counter_area_px,
    )


def rasterize_hybrid_sdf_cpsat(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float | None = None,
) -> SolveResult:
    """Onion pipeline: Pure SDF -> skin-tag polish -> surgical CP-SAT repair ONLY on topology fail."""
    t0 = time.perf_counter()
    if cov_cutoff is None:
        cov_cutoff = 0.42 if style.name == "Bold" else 0.44

    bmp = (donor.cov_lo >= cov_cutoff).astype(np.uint8)
    bmp = _remove_isolated_pixels(bmp)
    polished = _polish_skin_tags(bmp, donor)

    gate = evaluate_topology(
        polished,
        donor.w_obj,
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
        max_bg_holes=donor.donor_bg,
    )
    if gate.status is GateStatus.ADMITTED:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            ch=donor.ch,
            style_name=style.name,
            admitted=True,
            status="HYBRID:SDF",
            bitmap=polished,
            raw_bmp=donor.raw_bmp,
            sdf_hash=donor.sdf_hash,
            ofs_y=donor.ofs_y,
            donor_baseline_row=donor.donor_baseline_row,
            phase_sharpness=donor.phase_sharpness,
            min_counter_area_px=gate.min_counter_area_px,
            cuts_used=0,
            solve_ms=elapsed_ms,
            c_fg=gate.c_fg,
            c_bg=gate.c_bg,
        )

    # Topology failed on SDF -> surgical minimal-Hamming CP-SAT repair
    seed_cuts = [gate.lazy_cut] if gate.lazy_cut is not None else []
    repaired, cuts_used, admitted, status_str, c_fg, c_bg, min_area = _repair_sdf_with_cpsat(
        polished, donor, cov_cutoff, seed_cuts
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=admitted,
        status=status_str,
        bitmap=repaired,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=min_area,
        cuts_used=cuts_used,
        solve_ms=elapsed_ms,
        c_fg=c_fg,
        c_bg=c_bg,
    )


def rasterize_raw8x_threshold(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float = 0.50,
) -> SolveResult:
    """Pure 8x upscale + threshold raw proof (zero grid-fit, zero SDF polish, zero CP-SAT)."""
    t0 = time.perf_counter()
    bmp = (donor.cov_lo >= cov_cutoff).astype(np.uint8)
    gate = evaluate_topology(
        bmp,
        donor.w_obj,
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
        max_bg_holes=donor.donor_bg,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=(gate.status is GateStatus.ADMITTED),
        status="RAW8X:OK" if gate.status is GateStatus.ADMITTED else f"RAW8X:{gate.status.value}",
        bitmap=bmp,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=gate.min_counter_area_px,
        cuts_used=0,
        solve_ms=elapsed_ms,
        c_fg=gate.c_fg,
        c_bg=gate.c_bg,
    )


def rasterize_raw8x_cpsat(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float = 0.50,
) -> SolveResult:
    """Pure 8x upscale + threshold anchored to surgical CP-SAT repair on topology failures."""
    t0 = time.perf_counter()
    bmp = (donor.cov_lo >= cov_cutoff).astype(np.uint8)
    gate = evaluate_topology(
        bmp,
        donor.w_obj,
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
        max_bg_holes=donor.donor_bg,
    )
    if gate.status is GateStatus.ADMITTED:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            ch=donor.ch,
            style_name=style.name,
            admitted=True,
            status="RAW8X_CPSAT:RAW",
            bitmap=bmp,
            raw_bmp=donor.raw_bmp,
            sdf_hash=donor.sdf_hash,
            ofs_y=donor.ofs_y,
            donor_baseline_row=donor.donor_baseline_row,
            phase_sharpness=donor.phase_sharpness,
            min_counter_area_px=gate.min_counter_area_px,
            cuts_used=0,
            solve_ms=elapsed_ms,
            c_fg=gate.c_fg,
            c_bg=gate.c_bg,
        )

    seed_cuts = [gate.lazy_cut] if gate.lazy_cut is not None else []
    repaired, cuts_used, admitted, status_str, c_fg, c_bg, min_area = _repair_sdf_with_cpsat(
        bmp, donor, cov_cutoff, seed_cuts
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SolveResult(
        ch=donor.ch,
        style_name=style.name,
        admitted=admitted,
        status=status_str.replace("HYBRID:", "RAW8X_CPSAT:"),
        bitmap=repaired,
        raw_bmp=donor.raw_bmp,
        sdf_hash=donor.sdf_hash,
        ofs_y=donor.ofs_y,
        donor_baseline_row=donor.donor_baseline_row,
        phase_sharpness=donor.phase_sharpness,
        min_counter_area_px=min_area,
        cuts_used=cuts_used,
        solve_ms=elapsed_ms,
        c_fg=c_fg,
        c_bg=c_bg,
    )
