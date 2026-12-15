"""Tests for Topology Gate (Profiles A/B/C), Homoglyph Aliases, and Anti-Confusable checks."""

from __future__ import annotations

import numpy as np
from runner.config import load_config
from tools.tile_compiler import validate_anti_confusables, validate_glyph_topology


def test_profile_a_rejects_1px_hairline_and_1x1_pinhole() -> None:
    # 1px vertical stem
    hairline = np.zeros((10, 8), dtype=bool)
    hairline[:, 2] = True
    res = validate_glyph_topology(hairline, profile="A")
    assert not res["passed"]
    assert any("HAIRLINE_LT_2PX" in f for f in res["failures"])

    # Solid 6x6 box with a 1x1 interior pinhole
    pinhole = np.ones((6, 6), dtype=bool)
    pinhole[2, 2] = False
    res_hole = validate_glyph_topology(pinhole, profile="A")
    assert not res_hole["passed"]
    assert any("COUNTER_LT_2X2" in f for f in res_hole["failures"])


def test_profile_a_passes_chamfered_o_with_2x2_counter() -> None:
    # 8x8 'O' with 2px walls, 1px outer chamfers, and 4x4 interior hole
    o_bmp = np.ones((8, 8), dtype=bool)
    o_bmp[0, 0] = o_bmp[0, 7] = o_bmp[7, 0] = o_bmp[7, 7] = False
    o_bmp[2:6, 2:6] = False
    res = validate_glyph_topology(o_bmp, profile="A", expected_fg=1, expected_holes=1)
    assert res["passed"], res["failures"]


def test_profile_b_and_c_rules() -> None:
    # Profile B allows 1px secondary crossbar and 1x1 counter when primary stem >= 2px
    e_bmp = np.zeros((8, 6), dtype=bool)
    e_bmp[:, 0:2] = True  # 2px primary left stem
    e_bmp[0:2, :] = True
    e_bmp[3, 2:5] = True  # 1px middle bar
    e_bmp[6:8, :] = True
    assert validate_glyph_topology(e_bmp, profile="B")["passed"]

    # Profile B forbids isolated 1x1 pixels
    e_bad = e_bmp.copy()
    e_bad[4, 5] = True
    res_bad = validate_glyph_topology(e_bad, profile="B")
    assert not res_bad["passed"]
    assert any("ISOLATED_1PX" in f for f in res_bad["failures"])

    # Profile C permits 6x6 micro-register and 2x2 period
    dot_bmp = np.ones((2, 2), dtype=bool)
    assert validate_glyph_topology(dot_bmp, profile="C")["passed"]


def test_homoglyph_aliases_and_anti_confusables() -> None:
    cfg = load_config()
    amap = cfg.alias_map()
    assert len(amap) == 20
    assert amap[0x0391] == 0x0041  # Greek Alpha -> Latin A
    assert amap[0x03A9] == 0x2126  # Omega -> Ohm

    # Confusable pair with < 4px Hamming distance must be flagged
    a = np.ones((10, 8), dtype=bool)
    b = a.copy()
    b[0, 0] = False  # Hamming = 1 < 4
    violations = validate_anti_confusables({0x0030: a, 0x004F: b}, [(0x0030, 0x004F)], min_hamming_px=4)
    assert len(violations) == 1
    assert violations[0]["hamming_px"] == 1
