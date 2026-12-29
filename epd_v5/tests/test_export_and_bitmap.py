"""Unit tests for native BDF/OTF/TTF rasterization and LVGL v9.6+ C/H export."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from epd_v5.bitmap_source import (
    CompiledGlyph,
    CompiledStrike,
    IconRasterSpec,
    rasterize_icon_ttf,
    rasterize_terminus_bdf,
)
from epd_v5.export_lvgl import build_lvgl_cmaps, emit_lvgl_strike, pack_1bpp_msb
from epd_v5.pack import bundle_pack_licenses
from epd_v5.pack_config import load_icons_config, load_pack_config


def test_pack_1bpp_msb_continuous_bitstream() -> None:
    # 3x3 diagonal: 100 / 010 / 001 -> bits 10001000 1(0000000) -> 0x88, 0x80
    bmp = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.uint8)
    assert pack_1bpp_msb(bmp) == bytes([0x88, 0x80])


def test_build_lvgl_cmaps_format0_and_sparse() -> None:
    ascii_run = [(cp, idx + 1) for idx, cp in enumerate(range(32, 48))]
    pua = [(0xE038, 17), (0xF00C, 18)]
    cmaps = build_lvgl_cmaps(ascii_run + pua)
    assert cmaps[0].cmap_type == "LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY"
    assert cmaps[0].range_start == 32
    assert cmaps[0].range_length == 16
    assert cmaps[1].cmap_type == "LV_FONT_FMT_TXT_CMAP_SPARSE_TINY"
    assert cmaps[1].codes == (0xE038, 0xF00C)


def test_terminus_12b_bdf_and_icons_otf_rasterize() -> None:
    ter = rasterize_terminus_bdf(
        Path("masters/terminus/ter-u12b.bdf"),
        "h1os_font_terminus_bold_12",
        12,
        codepoints=[32, ord("A"), ord("0"), ord("g")],
    )
    assert ter.line_height == 12
    assert len(ter.glyphs) == 4
    g_a = next(g for g in ter.glyphs if g.codepoint == ord("A"))
    assert g_a.box_w > 0
    assert g_a.box_h > 0

    icons_cfg = load_icons_config(Path("config/icons_tier1.json"))
    for suite in icons_cfg.suites:
        st = rasterize_icon_ttf(
            Path(suite.font_path),
            IconRasterSpec(f"h1os_font_{suite.id}_16", suite.family, suite.style, 16),
            suite.glyphs[:5],
        )
        assert len(st.glyphs) == 5
        assert all(g.box_w <= 16 and g.box_h <= 16 for g in st.glyphs)


def test_emit_lvgl_strike_contract(tmp_path: Path) -> None:
    g_a = CompiledGlyph(
        codepoint=ord("A"),
        name="A",
        advance_px=8,
        box_w=4,
        box_h=4,
        ofs_x=0,
        ofs_y=0,
        bitmap=np.ones((4, 4), dtype=np.uint8),
    )
    g_v = CompiledGlyph(
        codepoint=ord("V"),
        name="V",
        advance_px=8,
        box_w=4,
        box_h=4,
        ofs_x=0,
        ofs_y=0,
        bitmap=np.ones((4, 4), dtype=np.uint8),
    )
    strike = CompiledStrike(
        symbol_name="h1os_font_test_14",
        family="test",
        style="normal",
        size_px=14,
        line_height=14,
        base_line=3,
        cap_height=11,
        x_height=8,
        glyphs=(g_a, g_v),
        kern_pairs=((ord("A"), ord("V"), -1),),
        fallback_symbol="h1os_font_icon_fa7_solid_14",
    )
    c_path, h_path, rodata = emit_lvgl_strike(
        strike, tmp_path / "src", tmp_path / "include"
    )
    c_text = c_path.read_text(encoding="utf-8")
    h_text = h_path.read_text(encoding="utf-8")
    assert "LV_FONT_DECLARE(h1os_font_test_14);" in h_text
    assert "LV_FONT_DECLARE(h1os_font_icon_fa7_solid_14);" in c_text
    assert ".fallback = &h1os_font_icon_fa7_solid_14," in c_text
    assert (
        "{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0},"
        in c_text
    )
    assert ".bitmap_format = LV_FONT_FMT_TXT_PLAIN," in c_text
    assert "kern_pair_glyph_ids" in c_text
    assert rodata > 0


def test_bundle_pack_licenses_copies_all_required(tmp_path: Path) -> None:
    pack_cfg = load_pack_config(Path("config/epd_font_v5.json"))
    icons_cfg = load_icons_config(Path("config/icons_tier1.json"))
    records, notice = bundle_pack_licenses(
        Path.cwd(), pack_cfg, icons_cfg, dist_dir=tmp_path
    )
    assert len(records) == 5
    assert notice.is_file()
    for rec in records:
        assert (tmp_path / rec["dist_file"]).is_file()
        assert len(rec["sha256"]) == 64
