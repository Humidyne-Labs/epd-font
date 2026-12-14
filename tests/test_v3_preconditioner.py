"""Unit and integration tests for SPEC-EPD-FONT-PRE-001 (runner/preconditioner.py)."""

from __future__ import annotations

import ufoLib2
from runner.preconditioner import (
    MasterMetricsSpec,
    WeightClassification,
    apply_clamped_vector_offset,
    classify_weight_forensics,
    decompose_and_normalize_glyph,
    map_vertical_zones,
    measure_stem_metrics_edt,
    normalize_slant_angle,
    sanitize_metrics_and_kerning,
    verify_contour_winding,
)


def _make_rect_ufo(width: int = 600, stem_w: int = 88) -> ufoLib2.Font:
    ufo = ufoLib2.Font()
    ufo.info.unitsPerEm = 1000
    ufo.info.ascender = 780
    ufo.info.descender = -220
    ufo.info.capHeight = 711
    ufo.info.xHeight = 528

    g = ufo.newGlyph("I")
    g.unicodes = [ord("I")]
    g.width = width
    pen = g.getPen()
    x0 = 200
    pen.moveTo((x0, 0))
    pen.lineTo((x0 + stem_w, 0))
    pen.lineTo((x0 + stem_w, 711))
    pen.lineTo((x0, 711))
    pen.closePath()

    # Add a hollow 'O' with a counter
    go = ufo.newGlyph("O")
    go.unicodes = [ord("O")]
    go.width = width
    po = go.getPen()
    po.moveTo((100, 0))
    po.lineTo((500, 0))
    po.lineTo((500, 711))
    po.lineTo((100, 711))
    po.closePath()
    po.moveTo((188, 88))
    po.lineTo((188, 623))
    po.lineTo((412, 623))
    po.lineTo((412, 88))
    po.closePath()
    return ufo


def test_p0_decompose_and_winding() -> None:
    ufo = _make_rect_ufo()
    sk = decompose_and_normalize_glyph(ufo, "O", scale_factor=1.0)
    valid, quads = verify_contour_winding(sk)
    assert valid is True
    assert quads == 0
    assert sk.bounds is not None


def test_p1_baseline_locked_vertical_zone_mapping() -> None:
    ufo = _make_rect_ufo()
    spec = MasterMetricsSpec(x_height=528.0, cap_height=711.0)
    sk = decompose_and_normalize_glyph(ufo, "I", scale_factor=1.0)
    # Donor had xHeight=480, capHeight=680 -> should warp capHeight to 711 while keeping y=0 locked
    warped = map_vertical_zones(sk, src_x_height=480.0, src_cap_height=680.0, spec=spec, glyph_name="I")
    b = warped.bounds
    assert b is not None
    assert abs(b[1] - 0.0) <= 0.01
    assert b[3] > 711.0


def test_p2_baseline_pivoted_slant_normalization() -> None:
    ufo = _make_rect_ufo()
    sk = decompose_and_normalize_glyph(ufo, "I", scale_factor=1.0)
    sheared = normalize_slant_angle(sk, src_italic_angle_deg=0.0, target_italic_angle_deg=-10.0)
    b_orig = sk.bounds
    b_sh = sheared.bounds
    assert b_orig is not None and b_sh is not None
    # Bottom (y=0) stays locked; top shifts right
    assert abs(b_sh[1] - b_orig[1]) <= 0.01
    assert b_sh[2] > b_orig[2] + 100.0


def test_p3_edt_metrology_forensics_and_clamped_offset() -> None:
    spec = MasterMetricsSpec()
    ufo = _make_rect_ufo(stem_w=88)
    sk = decompose_and_normalize_glyph(ufo, "I", scale_factor=1.0)
    stem_upm, vert_upm, horiz_upm, bloat, c_ink, c_hole, _ = measure_stem_metrics_edt(sk, spec)
    assert 75.0 <= stem_upm <= 100.0
    assert c_ink == 1
    assert c_hole == 0

    cls, _flags = classify_weight_forensics(sk, stem_upm, vert_upm, horiz_upm, bloat, False, spec)
    assert cls == WeightClassification.TRUE_REGULAR

    # Test clamped offset preserves counter on 'O'
    sk_o = decompose_and_normalize_glyph(ufo, "O", scale_factor=1.0)
    m_o = measure_stem_metrics_edt(sk_o, spec)
    assert m_o[5] == 1  # 1 counter hole
    sk_off, applied = apply_clamped_vector_offset(sk_o, delta_upm=15.0, spec=spec, horiz_upm=m_o[2], min_counter_r_upm=m_o[6])
    assert applied == 15.0
    m_off = measure_stem_metrics_edt(sk_off, spec)
    assert m_off[5] == 1


def test_p4_mono_advance_and_kerning_hygiene() -> None:
    spec = MasterMetricsSpec(mono_advance_upm=600)
    ufo = _make_rect_ufo(width=550)
    ufo.groups["public.kern1.A"] = ["I", "MISSING_GLYPH"]
    ufo.kerning[("I", "O")] = -20
    ufo.kerning[("I", "MISSING_GLYPH")] = -15
    sanitize_metrics_and_kerning(ufo, is_mono=True, spec=spec)
    assert ufo["I"].width == 600
    assert ("I", "O") in ufo.kerning
    assert ("I", "MISSING_GLYPH") not in ufo.kerning
    assert ufo.groups["public.kern1.A"] == ["I"]
