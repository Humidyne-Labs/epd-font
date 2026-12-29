"""Zero-solver 8x grid-fitted SDF rasterizer with surgical minimal-Hamming CP-SAT repair."""

from __future__ import annotations

__all__ = [
    "rasterize_hybrid_sdf_cpsat",
    "rasterize_raw8x_cpsat",
    "rasterize_raw8x_threshold",
    "rasterize_sdf_direct",
]

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from ortools.sat.python import cp_model

from epd_v5.bitmap_ops import remove_isolated_pixels
from epd_v5.config import MAX_LAZY_CUTS, SOLVER_TIMEOUT_S, StyleSpec
from epd_v5.solver import SolveResult
from epd_v5.topology import (
    CutType,
    GateResult,
    GateStatus,
    LazyCut,
    TopologyTarget,
    evaluate_topology,
)

if TYPE_CHECKING:
    from numpy.typing import NDArray

    from epd_v5.align import AlignedDonor

SKIN_TAG_MAX_COVERAGE = 0.62


@dataclass(frozen=True, slots=True)
class _ThresholdPipelineSpec:
    cov_cutoff: float
    status_prefix: str
    pass_label: str
    drop_isolated: bool
    polish_skin_tags: bool
    repair_on_fail: bool
    enforce_max_holes: bool


@dataclass(frozen=True, slots=True)
class _RepairOutcome:
    bitmap: NDArray[np.uint8]
    admitted: bool
    status: str
    c_fg: int
    c_bg: int
    min_counter_area_px: int | None
    cuts_used: int


def _build_solve_result(
    donor: AlignedDonor,
    style: StyleSpec,
    outcome: _RepairOutcome,
    *,
    elapsed_ms: float,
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
        solve_ms=elapsed_ms,
        c_fg=outcome.c_fg,
        c_bg=outcome.c_bg,
    )


def _polish_skin_tags(bmp: NDArray[np.uint8], donor: AlignedDonor) -> NDArray[np.uint8]:
    """Remove lone 1-px orthogonal pimples protruding from a flat 3-px bar (e.g. '5' crossbar)."""
    out = bmp.copy()
    h, w = out.shape
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if not out[r, c] or donor.cov_lo[r, c] >= SKIN_TAG_MAX_COVERAGE:
                continue
            nbrs = [
                (r + dr, c + dc, dr, dc)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if out[r + dr, c + dc]
            ]
            if len(nbrs) != 1:
                continue
            br, bc, dr, dc = nbrs[0]
            pr, pc = dc, dr  # perpendicular unit step
            if not (
                0 <= br + pr < h
                and 0 <= bc + pc < w
                and 0 <= br - pr < h
                and 0 <= bc - pc < w
            ):
                continue
            if not (out[br + pr, bc + pc] and out[br - pr, bc - pc]):
                continue
            if out[r + pr, c + pc] or out[r - pr, c - pc]:
                continue
            if (
                out[r - dr, c - dc]
                or out[r - dr + pr, c - dc + pc]
                or out[r - dr - pr, c - dc - pc]
            ):
                continue
            out[r, c] = 0
    return out


def _add_cut_to_model(
    model: cp_model.CpModel, x: list[list[cp_model.IntVar]], cut: LazyCut
) -> None:
    if not cut.pixels:
        return
    if cut.cut_type is CutType.INCLUSION:
        model.add(sum(x[r][c] for r, c in cut.pixels) >= 1)
    else:
        model.add(sum(x[r][c] for r, c in cut.pixels) <= len(cut.pixels) - 1)


def _neighbor_vars(
    x: list[list[cp_model.IntVar]], r: int, c: int
) -> list[cp_model.IntVar]:
    h, w = len(x), len(x[0])
    nbrs: list[cp_model.IntVar] = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w:
                nbrs.append(x[nr][nc])
    return nbrs


def _build_repair_model(
    base_bmp: NDArray[np.uint8],
    donor: AlignedDonor,
    *,
    cov_cutoff: float,
    initial_cuts: list[LazyCut],
) -> tuple[cp_model.CpModel, list[list[cp_model.IntVar]]]:
    """Build the Hamming-anchored CP-SAT repair model for a topology-failing SDF bitmap."""
    h, w = base_bmp.shape
    model = cp_model.CpModel()
    x = [[model.new_bool_var(f"x_{r}_{c}") for c in range(w)] for r in range(h)]

    obj_terms = []
    for r in range(h):
        for c in range(w):
            margin = max(
                25, round(abs(float(donor.cov_lo[r, c]) - cov_cutoff) * 1000.0)
            )
            obj_terms.append((margin if base_bmp[r, c] else -margin) * x[r][c])

    for r in range(h):
        for c in range(w):
            nbrs = _neighbor_vars(x, r, c)
            if nbrs:
                model.add(sum(nbrs) >= x[r][c])

    for cut in initial_cuts:
        _add_cut_to_model(model, x, cut)

    model.maximize(sum(obj_terms))
    return model, x


def _eval_sdf_gate(
    bmp: NDArray[np.uint8], donor: AlignedDonor, *, enforce_max_holes: bool
) -> GateResult:
    target = TopologyTarget(
        expected_fg=donor.donor_fg,
        min_bg_holes=donor.donor_bg,
        donor_hole_masks=donor.donor_hole_masks,
        min_counter_area_px=1,
        max_bg_holes=donor.donor_bg if enforce_max_holes else None,
    )
    return evaluate_topology(bmp, donor.w_obj, target)


def _repair_sdf_with_cpsat(
    base_bmp: NDArray[np.uint8],
    donor: AlignedDonor,
    *,
    cov_cutoff: float,
    initial_cuts: list[LazyCut],
    status_prefix: str,
) -> _RepairOutcome:
    """Surgical minimal-Hamming CP-SAT repair anchored to the thresholded bitmap."""
    h, w = base_bmp.shape
    model, x = _build_repair_model(
        base_bmp, donor, cov_cutoff=cov_cutoff, initial_cuts=initial_cuts
    )

    best_bmp = base_bmp
    cuts_used = len(initial_cuts)
    for _ in range(MAX_LAZY_CUTS):
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = SOLVER_TIMEOUT_S
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 42
        if solver.Solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break

        cand = np.array(
            [[solver.Value(x[r][c]) for c in range(w)] for r in range(h)],
            dtype=np.uint8,
        )
        gate = _eval_sdf_gate(cand, donor, enforce_max_holes=True)
        best_bmp = cand
        if gate.status is GateStatus.ADMITTED:
            return _RepairOutcome(
                bitmap=cand,
                admitted=True,
                status=f"{status_prefix}:REPAIRED({cuts_used})",
                c_fg=gate.c_fg,
                c_bg=gate.c_bg,
                min_counter_area_px=gate.min_counter_area_px,
                cuts_used=cuts_used,
            )
        if gate.lazy_cut is None or not gate.lazy_cut.pixels:
            return _RepairOutcome(
                bitmap=cand,
                admitted=False,
                status=f"{status_prefix}:{gate.status.value}",
                c_fg=gate.c_fg,
                c_bg=gate.c_bg,
                min_counter_area_px=gate.min_counter_area_px,
                cuts_used=cuts_used,
            )
        cuts_used += 1
        _add_cut_to_model(model, x, gate.lazy_cut)

    final_gate = _eval_sdf_gate(best_bmp, donor, enforce_max_holes=True)
    return _RepairOutcome(
        bitmap=best_bmp,
        admitted=final_gate.status is GateStatus.ADMITTED,
        status=f"{status_prefix}:{final_gate.status.value}",
        c_fg=final_gate.c_fg,
        c_bg=final_gate.c_bg,
        min_counter_area_px=final_gate.min_counter_area_px,
        cuts_used=cuts_used,
    )


def _rasterize_threshold_pipeline(
    donor: AlignedDonor,
    style: StyleSpec,
    spec: _ThresholdPipelineSpec,
) -> SolveResult:
    """Shared threshold -> optional polish -> topology gate -> optional surgical CP-SAT pipeline."""
    t0 = time.perf_counter()
    bmp = (donor.cov_lo >= spec.cov_cutoff).astype(np.uint8)
    if spec.drop_isolated:
        bmp = remove_isolated_pixels(bmp)
    if spec.polish_skin_tags:
        bmp = _polish_skin_tags(bmp, donor)

    gate = _eval_sdf_gate(bmp, donor, enforce_max_holes=spec.enforce_max_holes)
    if gate.status is GateStatus.ADMITTED or not spec.repair_on_fail:
        admitted = gate.status is GateStatus.ADMITTED
        status = (
            f"{spec.status_prefix}:{spec.pass_label}"
            if admitted
            else f"{spec.status_prefix}:{gate.status.value}"
        )
        outcome = _RepairOutcome(
            bitmap=bmp,
            admitted=admitted,
            status=status,
            c_fg=gate.c_fg,
            c_bg=gate.c_bg,
            min_counter_area_px=gate.min_counter_area_px,
            cuts_used=0,
        )
        return _build_solve_result(
            donor, style, outcome, elapsed_ms=(time.perf_counter() - t0) * 1000.0
        )

    seed_cuts = [gate.lazy_cut] if gate.lazy_cut is not None else []
    outcome = _repair_sdf_with_cpsat(
        bmp,
        donor,
        cov_cutoff=spec.cov_cutoff,
        initial_cuts=seed_cuts,
        status_prefix=spec.status_prefix,
    )
    return _build_solve_result(
        donor, style, outcome, elapsed_ms=(time.perf_counter() - t0) * 1000.0
    )


def rasterize_sdf_direct(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float | None = None,
) -> SolveResult:
    """Threshold 8x grid-fitted coverage/SDF directly (zero CP-SAT) and audit topology."""
    spec = _ThresholdPipelineSpec(
        cov_cutoff=style.sdf_cutoff if cov_cutoff is None else cov_cutoff,
        status_prefix="SDF",
        pass_label="OK",
        drop_isolated=True,
        polish_skin_tags=False,
        repair_on_fail=False,
        enforce_max_holes=False,
    )
    return _rasterize_threshold_pipeline(donor, style, spec)


def rasterize_hybrid_sdf_cpsat(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float | None = None,
) -> SolveResult:
    """Onion pipeline: Pure SDF -> skin-tag polish -> surgical CP-SAT repair ONLY on topology fail."""
    spec = _ThresholdPipelineSpec(
        cov_cutoff=style.sdf_cutoff if cov_cutoff is None else cov_cutoff,
        status_prefix="HYBRID",
        pass_label="SDF",
        drop_isolated=True,
        polish_skin_tags=True,
        repair_on_fail=True,
        enforce_max_holes=True,
    )
    return _rasterize_threshold_pipeline(donor, style, spec)


def rasterize_raw8x_threshold(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float = 0.50,
) -> SolveResult:
    """Pure 8x upscale + threshold raw proof (zero grid-fit, zero SDF polish, zero CP-SAT)."""
    spec = _ThresholdPipelineSpec(
        cov_cutoff=cov_cutoff,
        status_prefix="RAW8X",
        pass_label="OK",
        drop_isolated=False,
        polish_skin_tags=False,
        repair_on_fail=False,
        enforce_max_holes=True,
    )
    return _rasterize_threshold_pipeline(donor, style, spec)


def rasterize_raw8x_cpsat(
    donor: AlignedDonor,
    style: StyleSpec,
    *,
    cov_cutoff: float = 0.50,
) -> SolveResult:
    """Pure 8x upscale + threshold anchored to surgical CP-SAT repair on topology failures."""
    spec = _ThresholdPipelineSpec(
        cov_cutoff=cov_cutoff,
        status_prefix="RAW8X_CPSAT",
        pass_label="RAW",
        drop_isolated=False,
        polish_skin_tags=False,
        repair_on_fail=True,
        enforce_max_holes=True,
    )
    return _rasterize_threshold_pipeline(donor, style, spec)
