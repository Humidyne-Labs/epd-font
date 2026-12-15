"""Tests for CP-SAT tile synthesis, donor rasterization, and conflict-free style derivations."""

from __future__ import annotations

import numpy as np
from runner.config import load_config
from runner.reference import DonorRasterizer, assign_glyph_spec
from tools.tile_compiler import (
    _has_checkerboard,
    derive_bold,
    derive_condensed,
    derive_italic,
    expand_tiles,
    solve_tile_glyph,
    symbols_to_grid,
    validate_anti_confusables,
    validate_glyph_topology,
)


def test_cpsat_preserves_sparse_punctuation() -> None:
    # 4x4 target with a 2x2 dot in bottom-left
    target = np.zeros((4, 4), dtype=bool)
    target[2:4, 0:2] = True
    grid = solve_tile_glyph(target, hm=2, wm=2, profile="C", fg_weight=3, bg_weight=2)
    assert grid is not None
    bmp = expand_tiles(grid, mode="1x")
    assert int(np.sum(bmp)) >= 4


def test_donor_to_cpsat_to_topology_gate_representative_glyphs() -> None:
    cfg = load_config()
    rasterizer = DonorRasterizer(cfg.repo_root)
    tabular_cps = cfg.tabular_codepoints()

    for cp in (0x0030, 0x0038, 0x0041, 0x004F, 0x002B, 0x0061, 0x0065, 0x002E, 0x00B2):
        spec = assign_glyph_spec(cp, tabular_cps=tabular_cps)
        donor_bmp, _, exp_holes = rasterizer.render_target_bitmap(
            cp, target_h=spec.hm * 2, target_w=spec.wm * 2, ofs_y_1x=spec.ofs_y_1x
        )
        grid = solve_tile_glyph(
            donor_bmp,
            hm=spec.hm,
            wm=spec.wm,
            profile=spec.profile,
            expected_holes=exp_holes if spec.profile == "A" else None,
        )
        if grid is None and spec.profile == "A":
            grid = solve_tile_glyph(donor_bmp, hm=spec.hm, wm=spec.wm, profile="B")
            prof = "B"
        else:
            prof = spec.profile
        assert grid is not None, f"Solver returned None for U+{cp:04X}"
        bmp = expand_tiles(grid, mode="1x")
        topo = validate_glyph_topology(bmp, profile=prof)
        assert topo["passed"], f"Topology failed for U+{cp:04X} ({prof}): {topo['failures']}"


def test_style_derivations_bold_condensed_italic() -> None:
    # Tabular '0' in 6px drawn width inside 8px max_width box
    zero_6px = np.ones((10, 6), dtype=bool)
    zero_6px[2:8, 2:4] = False  # 2x6 inner counter
    bold_8px = derive_bold(zero_6px, profile="A", max_width=8)
    assert bold_8px.shape == (10, 8)
    assert validate_glyph_topology(bold_8px, profile="A", expected_holes=1)["passed"]

    # Condensed 5x4 -> 5x3
    wide_grid = np.array(
        [
            [1, 1, 1, 1],
            [1, 0, 0, 1],
            [1, 0, 0, 1],
            [1, 0, 0, 1],
            [1, 1, 1, 1],
        ],
        dtype=np.int32,
    )
    cond = derive_condensed(wide_grid, min_cols=3)
    assert cond.shape == (5, 3)

    # Italic 16-deg shear + 2px horizontal run-length repair, zero checkerboards
    italic_bmp = derive_italic(zero_6px)
    assert italic_bmp.shape[0] == 10
    assert italic_bmp.shape[1] > 6
    assert not _has_checkerboard(italic_bmp.astype(np.int32))


def test_profile_c_superscript_accented_and_override_confusables() -> None:
    cfg = load_config()
    rasterizer = DonorRasterizer(cfg.repo_root)

    # Profile C superscript '6' (U+2076) must not collapse to a 1x1 dot
    sup_bmp, _, _ = rasterizer.render_target_bitmap(0x2076, target_h=6, target_w=6, profile="C")
    assert int(np.sum(sup_bmp)) >= 6
    sup_grid = solve_tile_glyph(sup_bmp, hm=3, wm=3, profile="C")
    assert sup_grid is not None
    sup_res = validate_glyph_topology(expand_tiles(sup_grid, "1x"), profile="C")
    assert sup_res["passed"] and sup_res["isolated_1px"] == 0

    # Profile B accented 'Ä' (U+00C4) must solve with 0 isolated 1x1 pixels
    a_uml_bmp, _, _ = rasterizer.render_target_bitmap(0x00C4, target_h=12, target_w=8, profile="B")
    a_uml_grid = solve_tile_glyph(a_uml_bmp, hm=6, wm=4, profile="B")
    assert a_uml_grid is not None
    a_uml_res = validate_glyph_topology(expand_tiles(a_uml_grid, "1x"), profile="B")
    assert a_uml_res["passed"], a_uml_res["failures"]

    # Representative 1x tile grids for 1, I, l, | must pass topology & >= 4px anti-confusable separation
    sample_grids = {
        0x0031: ("A", ["██ ", " █ ", " █ ", " █ ", "███"]),
        0x0049: ("A", ["████", " ▐▌ ", " ▐▌ ", " ▐▌ ", "████"]),
        0x006C: ("B", [" █  ", " █  ", " █  ", " █  ", " ██ "]),
        0x007C: ("B", [" ▐▌ ", " ▐▌ ", " ▐▌ ", " ▐▌ ", " ▐▌ "]),
    }
    bmps: dict[int, np.ndarray] = {}
    for cp, (profile, grid_rows) in sample_grids.items():
        bmp = expand_tiles(symbols_to_grid(grid_rows), "1x")
        assert validate_glyph_topology(bmp, profile=profile)["passed"], f"Sample U+{cp:04X} failed topology"
        bmps[cp] = bmp

    violations = validate_anti_confusables(
        bmps,
        [(0x0031, 0x0049), (0x0031, 0x006C), (0x0031, 0x007C), (0x0049, 0x006C), (0x0049, 0x007C), (0x006C, 0x007C)],
        min_hamming_px=4,
    )
    assert violations == []
