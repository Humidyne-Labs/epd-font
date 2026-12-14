"""Unit and integration tests for SPEC-EPD-FONT-OPT-002 (msdf, quantizer, serializers)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pathops
from runner.hint_raster import CompiledStrike, RasterizedGlyph
from runner.msdf import compute_msdf_scalar_field
from runner.quantizer import (
    StyleProfile,
    _scanline_run_multiplicity,
    add_complete_interior_background_topology,
    add_exact_stem_run_constraints,
    add_spanning_tree_connectivity,
    compute_dual_axis_stem_budget,
    compute_moat_and_exempt_masks,
    compute_scanline_stem_budget_v2,
    extract_hole_poles_of_inaccessibility,
    extract_primary_stroke_mask,
    extract_reference_invariants,
    measure_medial_ridge_diameter_px,
    pad_active_envelope_for_counter_walls,
    place_disjoint_counter_seeds,
    precondition_glyph_stage1,
    solve_epd_glyph,
    verify_dual_axis_stem_width,
)
from runner.serializers import export_afm, export_bdf, export_lvgl_c_file


def _make_hollow_o_path() -> pathops.Path:
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo((100, 0))
    pen.lineTo((550, 0))
    pen.lineTo((550, 711))
    pen.lineTo((100, 711))
    pen.closePath()
    pen.moveTo((210, 110))
    pen.lineTo((210, 601))
    pen.lineTo((440, 601))
    pen.lineTo((440, 110))
    pen.closePath()
    p.simplify(fix_winding=True)
    return p


def _make_italic_bar_path() -> pathops.Path:
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo((100, 0))
    pen.lineTo((210, 0))
    pen.lineTo((335, 711))
    pen.lineTo((225, 711))
    pen.closePath()
    p.simplify(fix_winding=True)
    return p


def test_msdf_corner_and_sign_fidelity() -> None:
    sk = _make_italic_bar_path()
    d_field, _ox, _oy = compute_msdf_scalar_field(sk, ppem=16, upm=1000, pad_px=1)
    assert d_field.ndim == 2
    # Exterior border must be strictly negative
    assert float(np.max(d_field[0, :])) < 0.0
    assert float(np.max(d_field[-1, :])) < 0.0
    # Interior must have positive distance
    assert float(np.max(d_field)) > 0.3


def test_quantizer_upright_o_preserves_counter_and_determinism() -> None:
    sk = _make_hollow_o_path()
    inv = extract_reference_invariants(sk, upm=1000, ref_ppem=64)
    assert inv.num_ink_components == 1
    assert inv.num_counters == 1

    cov, is_msdf, dx1, _, _ = precondition_glyph_stage1(
        sk, inv, StyleProfile.UPRIGHT, ppem=14, upm=1000, is_bold=False
    )
    assert is_msdf is False
    bmp1, aud1 = solve_epd_glyph(
        cov, inv, StyleProfile.UPRIGHT, target_ppem=14, x_height_px=7, is_bold=False, is_msdf=False, delta_x_shift=dx1, glyph_name="O"
    )
    bmp2, aud2 = solve_epd_glyph(
        cov, inv, StyleProfile.UPRIGHT, target_ppem=14, x_height_px=7, is_bold=False, is_msdf=False, delta_x_shift=dx1, glyph_name="O"
    )
    assert aud1.passed is True
    assert aud2.passed is True
    assert np.array_equal(bmp1, bmp2)


def test_quantizer_italic_msdf_cpsat_and_tier1_bold_relaxation() -> None:
    sk = _make_italic_bar_path()
    inv = extract_reference_invariants(sk, upm=1000, ref_ppem=64)
    assert inv.num_ink_components == 1

    d_field, is_msdf, _, _, _ = precondition_glyph_stage1(
        sk, inv, StyleProfile.ITALIC, ppem=16, upm=1000, is_bold=False
    )
    assert is_msdf is True
    bmp, aud = solve_epd_glyph(
        d_field, inv, StyleProfile.ITALIC, target_ppem=16, x_height_px=8, is_bold=False, is_msdf=True, glyph_name="I"
    )
    assert aud.passed is True
    assert np.count_nonzero(bmp) > 10

    # Tier-1 Bold Relaxation at 14px (x_height_px=7 -> 3*3+2=11 > 7)
    sk_o = _make_hollow_o_path()
    inv_o = extract_reference_invariants(sk_o, upm=1000, ref_ppem=64)
    cov_o, _, dx_o, _, _ = precondition_glyph_stage1(sk_o, inv_o, StyleProfile.UPRIGHT, ppem=14, upm=1000, is_bold=True)
    _, aud_b = solve_epd_glyph(
        cov_o, inv_o, StyleProfile.UPRIGHT, target_ppem=14, x_height_px=7, is_bold=True, is_msdf=False, delta_x_shift=dx_o, glyph_name="O"
    )
    assert aud_b.tier1_bold_relaxed is True
    assert aud_b.solver_status in ("OPTIMAL", "FEASIBLE")


def test_serializers_bdf22_afm_and_lvgl_h_kern(tmp_path: Path) -> None:
    bmp = np.ones((4, 3), dtype=np.uint8)
    g1 = RasterizedGlyph(65, 1, "A", 160, 10, 3, 4, 0, 0, bmp)
    g2 = RasterizedGlyph(86, 2, "V", 160, 10, 3, 4, 0, 0, bmp)
    strike = CompiledStrike(
        ppem=16,
        modifier="sans",
        style="normal",
        symbol_name="humid1_font_epd_sans_normal_16",
        ttf_path=tmp_path / "dummy.ttf",
        font_ascent=13,
        font_descent=3,
        line_height=16,
        base_line=3,
        glyphs=[g1, g2],
        kern_pairs=[(1, 2, 65, 86, -1)],
    )
    bdf_p = export_bdf(strike, tmp_path / "test.bdf")
    assert "STARTFONT 2.2" in bdf_p.read_text(encoding="utf-8")

    afm_p = export_afm(strike, tmp_path / "test.afm")
    assert afm_p is not None
    assert "KPX A V -1" in afm_p.read_text(encoding="utf-8")

    c_p = tmp_path / "humid1_font_epd_sans_normal_16.c"
    export_lvgl_c_file(strike, c_p)
    h_p = c_p.with_suffix(".h")
    assert h_p.is_file()
    assert "extern const lv_font_t humid1_font_epd_sans_normal_16;" in h_p.read_text(encoding="utf-8")
    c_txt = c_p.read_text(encoding="utf-8")
    assert ".kern_dsc = &kern_pairs" in c_txt
    assert ".kern_scale = 16" in c_txt


def test_rem006_pole_of_inaccessibility_annular_and_spanning_tree() -> None:
    from ortools.sat.python import cp_model

    # 17x17 annular ring: outer ink box [2..14, 2..14], inner island [6..10, 6..10]
    # Center of mass of the ring hole is (8, 8) which lies ON the inner island;
    # EDT Pole of Inaccessibility must lie inside the open ring (hole == 0).
    ring = np.zeros((17, 17), dtype=np.int32)
    ring[2:15, 2:15] = 1
    ring[4:13, 4:13] = 0
    ring[6:11, 6:11] = 1

    poles = extract_hole_poles_of_inaccessibility(ring, min_hole_area=4)
    assert len(poles) == 1
    pr, pc = round(poles[0][0] * 16), round(poles[0][1] * 16)
    assert ring[pr, pc] == 0

    # Counter-wall 3x3 padding
    env = np.zeros((9, 9), dtype=bool)
    padded = pad_active_envelope_for_counter_walls(env, [(4, 4)])
    assert bool(np.all(padded[3:6, 3:6]))

    # Spanning-tree connectivity on 3x3 grid with sink at (0, 0)
    model = cp_model.CpModel()
    nodes = [(r, c) for r in range(3) for c in range(3)]
    x = {u: model.new_bool_var(f"x_{u[0]}_{u[1]}") for u in nodes}
    model.add(x[(0, 0)] == 1)
    model.add(x[(2, 2)] == 1)
    dist, _parents = add_spanning_tree_connectivity(
        model=model,
        nodes=nodes,
        sinks={(0, 0)},
        active_expr={u: x[u] for u in nodes},
        directions=((-1, 0), (1, 0), (0, -1), (0, 1)),
        prefix="t",
        max_depth=9,
    )
    model.minimize(sum(x.values()))
    solver = cp_model.CpSolver()
    st = solver.solve(model)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    assert solver.value(dist[(2, 2)]) == 4


def test_rem006_dual_axis_stem_budget_and_verify() -> None:
    # 3 vertical stems in a 10px wide glyph -> 3*3 + 2*1 = 11 > 10 -> bold v_stem_min relaxes to 2
    ref = np.zeros((16, 16), dtype=np.int32)
    ref[2:14, 1:4] = 1
    ref[2:14, 7:10] = 1
    ref[2:14, 13:16] = 1
    _nb, n_stems, v_min, h_min, _hr, v_rel = compute_dual_axis_stem_budget(
        ref,
        target_ink_height_px=14,
        target_ink_width_px=10,
        num_counters=0,
        target_ppem=24,
        is_bold=True,
    )
    assert n_stems == 3
    assert v_min == 2
    assert v_rel is True
    assert h_min == 3

    # Independent axis verification: 2px vertical stems pass v_stem_min=2
    bmp = np.zeros((10, 10), dtype=np.uint8)
    bmp[1:9, 2:4] = 1
    bmp[1:9, 6:8] = 1
    ok, _msg = verify_dual_axis_stem_width(bmp, v_stem_min=2, h_bar_min=2)
    assert ok is True

    # 1px vertical stem with no horizontal bar fails v_stem_min=2
    thin = np.zeros((10, 10), dtype=np.uint8)
    thin[1:9, 4:5] = 1
    ok_thin, msg_thin = verify_dual_axis_stem_width(thin, v_stem_min=2, h_bar_min=2)
    assert ok_thin is False
    assert "GATE-04 FAIL" in msg_thin


def test_rem007_primary_mask_scanline_and_joint_counter_placement() -> None:
    from ortools.sat.python import cp_model

    # Bold 'i' with 2x3 floating tittle (area 6 > 4) + 3x8 vertical stem
    bold_i = np.zeros((14, 7), dtype=np.uint8)
    bold_i[1:3, 2:5] = 1
    bold_i[5:13, 2:5] = 1
    prim = extract_primary_stroke_mask(bold_i)
    assert np.count_nonzero(prim[1:3, :]) == 0
    assert np.count_nonzero(prim[5:13, :]) == 24

    # Symmetric quotedbl preserves both strokes
    qdbl = np.zeros((10, 10), dtype=np.uint8)
    qdbl[1:5, 2:4] = 1
    qdbl[1:5, 6:8] = 1
    assert np.array_equal(extract_primary_stroke_mask(qdbl), qdbl)

    # Scanline run multiplicity on 3-stroke pattern
    assert _scanline_run_multiplicity(qdbl, axis=1) == 2
    assert measure_medial_ridge_diameter_px(bold_i[5:13, :]) >= 2.0

    # Smallest-first joint counter seed placement
    h_small = np.zeros((10, 10), dtype=np.float64)
    h_small[4, 4] = 1.0
    h_ring = np.zeros((10, 10), dtype=np.float64)
    h_ring[2:8, 2:8] = 1.0
    h_ring[3:7, 3:7] = 0.0
    cov = np.zeros((10, 10), dtype=np.float64)
    placed = place_disjoint_counter_seeds(cov, [(10, h_small), (100, h_ring)])
    assert len(placed) == 2
    assert placed[0] == (4, 4)
    assert abs(placed[1][0] - 4) + abs(placed[1][1] - 4) >= 2

    # Moat boundary & run >= 3 constraint
    rp0 = np.zeros((7, 7), dtype=bool)
    rp0[1:6, 1:4] = True
    rp1 = np.zeros((7, 7), dtype=bool)
    rp1[1:6, 4:6] = True
    moat, exempt = compute_moat_and_exempt_masks([rp0, rp1], [(3, 2)], 7, 7, 14)
    assert bool(moat[3, 3]) is True
    assert bool(exempt[3, 3]) is True

    m = cp_model.CpModel()
    x = {(r, c): m.new_bool_var(f"x_{r}_{c}") for r in range(5) for c in range(7)}
    m.add(x[(2, 2)] == 1)
    add_exact_stem_run_constraints(m, x, 5, 7, eff_v_stem_min=3, exempt_mask=np.zeros((5, 7), dtype=bool))
    for r in range(5):
        for c in range(7):
            if r != 2:
                m.add(x[(r, c)] == 0)
    m.minimize(sum(x.values()))
    s = cp_model.CpSolver()
    assert s.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    assert sum(int(s.value(x[(2, c)])) for c in range(7)) >= 3


def test_rem008_msdf_budget_density_and_complete_interior_bg() -> None:
    from ortools.sat.python import cp_model

    # 1. MSDF-aware bbox prevents fallback to target_ppem=14 on thin 4px-tall '=' bar
    ref_eq = np.zeros((18, 24), dtype=np.int32)
    ref_eq[2:6, 2:22] = 1
    ref_eq[12:16, 2:22] = 1
    msdf_eq = np.full((6, 9), -1.2, dtype=np.float32)
    msdf_eq[1, 2:7] = -0.05
    msdf_eq[4, 2:7] = -0.05
    nb, _ns, _v_min, h_min, h_rel, _vr = compute_scanline_stem_budget_v2(
        ref_eq,
        target_ink_height_px=4,
        target_ink_width_px=5,
        num_counters=0,
        target_ppem=14,
        is_bold=False,
        is_italic=True,
        cov_or_msdf=msdf_eq,
        is_msdf=True,
    )
    assert nb == 2
    assert h_min == 1
    assert h_rel is True

    # 2. C_hole >= 3 density budget relaxes v_stem_min=2 -> 1 when 3*2 + 2 = 8 > 7 at 7px
    ref_cp = np.zeros((32, 32), dtype=np.int32)
    ref_cp[2:30, 2:30] = 1
    cov_cp = np.zeros((10, 10), dtype=np.float32)
    cov_cp[1:8, 1:8] = 200.0
    _nb2, _ns2, v_min2, h_min2, _hr2, vr2 = compute_scanline_stem_budget_v2(
        ref_cp,
        target_ink_height_px=7,
        target_ink_width_px=7,
        num_counters=4,
        target_ppem=16,
        is_bold=False,
        cov_or_msdf=cov_cp,
        is_msdf=False,
    )
    assert v_min2 == 1
    assert h_min2 == 1
    assert vr2 is True

    # 3. Complete-interior background topology includes ~active_fg interior cavity pixels
    active_fg = np.ones((7, 7), dtype=bool)
    active_fg[0, :] = active_fg[-1, :] = active_fg[:, 0] = active_fg[:, -1] = False
    active_fg[3, 3] = False  # interior ~active_fg cavity pixel
    fixed_ones = np.zeros((7, 7), dtype=bool)
    m = cp_model.CpModel()
    x = {(r, c): m.new_bool_var(f"x_{r}_{c}") for r in range(7) for c in range(7)}
    v_bg_nodes, _sinks, _rext, _bgd, _bgp = add_complete_interior_background_topology(
        model=m, x=x, height=7, width=7, active_fg=active_fg, fixed_ones=fixed_ones, counter_seeds=[(3, 3)]
    )
    assert (3, 3) in set(v_bg_nodes)
