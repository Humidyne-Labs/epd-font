"""Unit tests for the hybrid SDF + Dual-Bin CP-SAT engine and auditor."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import ufoLib2
from runner.binpack_engine import extract_strike_parallel
from runner.epd_audit import MatrixFitStats, StrikeGlyph, audit_recognition, connected_components

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_audit_recognition_respects_headroom_px() -> None:
    # 12 px cap + 3 px headroom + 3 px descender = 18 px height.
    # Ink sits cleanly inside [3..14] (y=3..14) and must NOT trigger BASE.
    bmp = np.zeros((18, 6), dtype=bool)
    bmp[3:15, 1:5] = True
    g = StrikeGlyph(
        char="A",
        cap_px=12,
        width=6,
        height=18,
        solve_mode="test",
        bmp=bmp,
        ink_boxes=[],
        counter_boxes=[],
        plugs_1px=[],
        fit=MatrixFitStats(1.0, 0.0, 0.0, 2.0, 0.0, 1.0),
        audit=[],
        headroom_px=3,
    )
    flags, _ = audit_recognition(g, [], {"A": bmp}, expected_fg=1)
    assert "BASE" not in flags

    # Putting a pixel into row 15 (below headroom_px + cap_px) MUST trigger BASE.
    bmp_spill = bmp.copy()
    bmp_spill[15, 2] = True
    g_spill = StrikeGlyph(
        char="A",
        cap_px=12,
        width=6,
        height=18,
        solve_mode="test",
        bmp=bmp_spill,
        ink_boxes=[],
        counter_boxes=[],
        plugs_1px=[],
        fit=MatrixFitStats(1.0, 0.0, 0.0, 2.0, 0.0, 1.0),
        audit=[],
        headroom_px=3,
    )
    flags_spill, _ = audit_recognition(g_spill, [], {"A": bmp}, expected_fg=1)
    assert "BASE" in flags_spill


def test_extract_strike_ufo_smoke() -> None:
    subset = ["A", "R", "5", "8", "i", "j"]
    ufo_12 = extract_strike_parallel(REPO_ROOT, subset, cap_px=12, max_workers=1)
    assert all(ufo_12[ch].audit == [] for ch in subset)

    # 8 at 12 px must remain horizontally symmetric after hot_plug_1px.
    bmp_8 = ufo_12["8"].bmp
    assert np.array_equal(bmp_8, np.fliplr(bmp_8))

    # R at 12 px must not have a dangling 1 px spur in its rightmost lit column.
    bmp_r = ufo_12["R"].bmp
    lit_cols = np.where(np.any(bmp_r, axis=0))[0]
    assert int(np.sum(bmp_r[:, int(lit_cols[-1])])) >= 2

    ufo_32 = extract_strike_parallel(REPO_ROOT, subset, cap_px=32, max_workers=1)
    assert all(ufo_32[ch].audit == [] for ch in subset)
    assert all(ufo_32[ch].bmp.shape[0] == 40 for ch in subset)


def test_accented_capitals_preserve_headroom_height() -> None:
    accents = ["À", "É", "Ö"]
    res = extract_strike_parallel(REPO_ROOT, accents, cap_px=12, headroom_px=3, max_workers=1)
    for ch in accents:
        bmp = res[ch].bmp
        ys = np.where(np.any(bmp, axis=1))[0]
        assert int(ys.min()) <= 2, f"{ch} accent missing from headroom rows 0..2"
        assert int(ys.max()) == 14, f"{ch} baseline drifted from row 14 (got {int(ys.max())})"
        assert int(ys.max() - ys.min() + 1) >= 13, f"{ch} squashed below 13 px total height"


def test_vertical_stems_have_no_notches() -> None:
    stems = ["F", "L", "k", "n", "r", "u"]
    res = extract_strike_parallel(REPO_ROOT, stems, cap_px=12, max_workers=1)
    for ch in stems:
        g = res[ch]
        assert g.audit == [], f"{ch} failed audit: {g.audit}"
        assert len(g.plugs_1px) == 0, f"{ch} has notched 1px stem pixels: {g.plugs_1px}"


def test_narrow_italic_cap_height() -> None:
    narrow_ital = ["I", "J", "l"]
    res = extract_strike_parallel(REPO_ROOT, narrow_ital, cap_px=12, italic=True, max_workers=1)
    for ch in narrow_ital:
        g = res[ch]
        assert g.audit == [], f"{ch} italic failed audit: {g.audit}"
        ys = np.where(np.any(g.bmp, axis=1))[0]
        assert int(ys.min()) == 0, f"{ch} italic top clipped at y={int(ys.min())}"


def test_exact_enclosed_hole_counts() -> None:
    expected = {
        "s": 0, "c": 0, "S": 0, "C": 0, "2": 0, "3": 0, "5": 0, "G": 0,
        "a": 1, "e": 1, "6": 1, "9": 1,
    }
    chars = list(expected.keys())
    for bold in (False, True):
        res = extract_strike_parallel(REPO_ROOT, chars, cap_px=12, bold=bold, max_workers=1)
        for ch, exp_holes in expected.items():
            g = res[ch]
            assert g.audit == [], f"{ch} (bold={bold}) failed audit: {g.audit}"
            _, bg_cnt = connected_components(np.pad(~g.bmp, 1, constant_values=True), connectivity=8)
            assert bg_cnt - 1 == exp_holes, f"{ch} (bold={bold}) expected {exp_holes} holes, got {bg_cnt - 1}"


def test_x_symmetry_and_j_headroom() -> None:
    res_x = extract_strike_parallel(REPO_ROOT, ["x"], cap_px=12, max_workers=1)
    gx = res_x["x"]
    assert gx.audit == [], f"x failed audit: {gx.audit}"
    assert np.array_equal(gx.bmp, np.fliplr(gx.bmp)), "x at 12 px must be horizontally symmetric"
    for b in gx.ink_boxes:
        assert np.all(gx.bmp[b.y : b.y + b.h, b.x : b.x + b.w]), f"InkBox {b} exceeds lit pixels of x"

    for hr in (0, 3):
        res_j = extract_strike_parallel(REPO_ROOT, ["j"], cap_px=12, headroom_px=hr, max_workers=1)
        gj = res_j["j"]
        assert gj.audit == [], f"j (headroom={hr}) failed audit: {gj.audit} (mode={gj.solve_mode})"
        assert connected_components(gj.bmp, connectivity=4)[1] == 2
        assert bool(np.any(gj.bmp[-2:, 0])), f"j (headroom={hr}) lost its bottom-left hook"


def test_phase2b_accents_profile_b_and_terminus_cap() -> None:
    term = ufoLib2.Font.open(REPO_ROOT / "masters" / "terminus" / "ter-u16n.ufoz")
    assert term.info.capHeight == 640

    accents = ["à", "á", "â", "ò", "ó"]
    for cap_px, hr in ((12, 3), (32, 8)):
        res = extract_strike_parallel(REPO_ROOT, accents, cap_px=cap_px, headroom_px=hr, max_workers=1)
        for ch in accents:
            assert "CONFUSE" not in res[ch].audit, f"{ch} @ {cap_px}px flagged {res[ch].audit} ({res[ch].confused_with})"

    micro = ["°", "²", "³"]
    res_m = extract_strike_parallel(REPO_ROOT, micro, cap_px=12, max_workers=1)
    for ch in micro:
        assert "HLN" not in res_m[ch].audit, f"{ch} @ 12px flagged HLN: {res_m[ch].audit}"
