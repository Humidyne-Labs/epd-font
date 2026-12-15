"""Tests for Direct LVGL v9 Emitter, Hybrid Pipeline, Agent Tools, and Packager."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from runner.config import load_config
from runner.epd_audit import MatrixFitStats, StrikeGlyph
from runner.pack_dist import pack_distribution
from runner.pipeline import run_build
from tools.agent.tools.epd_typography import search_icons
from tools.emit_lvgl import (
    EmittedGlyph,
    EmittedStrike,
    build_lvgl_cmaps,
    emit_lvgl_c_and_h,
    pack_1bpp_msb,
    strike_glyphs_to_emitted_strike,
)


def test_pack_1bpp_msb_continuous_bitstream() -> None:
    # 3x3 = 9 bits -> 2 bytes, no per-row padding
    bmp = np.array([[1, 0, 1], [0, 1, 0], [1, 1, 1]], dtype=bool)
    packed = pack_1bpp_msb(bmp)
    # bits: 10101011 10000000 -> 0xAB, 0x80
    assert packed == bytes([0xAB, 0x80])


def test_lvgl_emitter_cmaps_and_homoglyph_sharing(tmp_path: Path) -> None:
    bmp = np.ones((10, 8), dtype=bool)
    g1 = EmittedGlyph(codepoint=0x0041, glyph_id=1, name="A", advance_px=10, box_w=8, box_h=10, ofs_x=0, ofs_y=0, bitmap=bmp)
    g2 = EmittedGlyph(codepoint=0x102B3, glyph_id=2, name="home", advance_px=10, box_w=8, box_h=10, ofs_x=0, ofs_y=0, bitmap=bmp)
    cp_to_gid = {0x0041: 1, 0x0391: 1, 0x102B3: 2}

    cmaps = build_lvgl_cmaps(cp_to_gid)
    assert len(cmaps) == 2
    assert cmaps[0]["type"] == "LV_FONT_FMT_TXT_CMAP_SPARSE_FULL"
    assert cmaps[0]["gid_offsets"] == [0, 0]
    assert cmaps[1]["range_start"] == 0x102B3

    strike = EmittedStrike(
        symbol_name="humid1_font_test_10",
        family="humid1_font_test",
        style="normal",
        size_px=10,
        line_height=16,
        base_line=2,
        cap_height=10,
        x_height=8,
        glyphs=[g1, g2],
        codepoint_to_gid=cp_to_gid,
    )
    c_path = tmp_path / "humid1_font_test_10.c"
    rom_bytes = emit_lvgl_c_and_h(strike, c_path)
    assert rom_bytes > 0
    c_txt = c_path.read_text(encoding="utf-8")
    assert "{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0}" in c_txt
    assert ".adv_w = 160," in c_txt  # 10 * 16 FP4
    assert "LV_FONT_FMT_TXT_CMAP_SPARSE_FULL" in c_txt
    assert (tmp_path / "humid1_font_test_10.h").is_file()


def test_strike_glyphs_to_emitted_strike_coordinates_and_aliases() -> None:
    fit = MatrixFitStats(sx=1.0, tx=0.0, ty=0.0, t_native_px=2.0, delta_px=0.0, crispness=1.0)
    # 12px cap + 3px headroom + 3px descender = 18px total height (baseline at row 15)
    cap_px, headroom_px, total_h = 12, 3, 18

    bmp_space = np.zeros((total_h, 4), dtype=bool)
    bmp_h = np.zeros((total_h, 8), dtype=bool)
    bmp_h[3:15, 1:7] = True  # baseline-sitting 'H' (r0=3, r1=14, c0=1, c1=6)

    bmp_g = np.zeros((total_h, 8), dtype=bool)
    bmp_g[6:18, 0:7] = True  # descender 'g' (r0=6, r1=17 -> ofs_y = 15 - 18 = -3)

    bmp_e_acute = np.zeros((total_h, 8), dtype=bool)
    bmp_e_acute[0:15, 0:7] = True  # accented 'É' reaching headroom row 0

    bmp_dash = np.zeros((total_h, 6), dtype=bool)
    bmp_dash[9:11, 1:5] = True  # floating '-' (r1=10 -> ofs_y = 15 - 11 = +4)

    glyphs = {
        " ": StrikeGlyph(" ", cap_px, 4, total_h, "space", bmp_space, [], [], [], fit, [], advance_px=4, headroom_px=headroom_px),
        "-": StrikeGlyph("-", cap_px, 6, total_h, "cpsat", bmp_dash, [], [], [], fit, [], advance_px=6, headroom_px=headroom_px),
        "H": StrikeGlyph("H", cap_px, 8, total_h, "cpsat", bmp_h, [], [], [], fit, [], advance_px=8, ofs_x=-1, headroom_px=headroom_px),
        "g": StrikeGlyph("g", cap_px, 8, total_h, "cpsat", bmp_g, [], [], [], fit, [], advance_px=8, headroom_px=headroom_px),
        "É": StrikeGlyph("É", cap_px, 8, total_h, "cpsat", bmp_e_acute, [], [], [], fit, [], advance_px=8, headroom_px=headroom_px),
    }

    emitted = strike_glyphs_to_emitted_strike(
        glyphs,
        symbol_name="humid1_font_epd_sans_normal_12",
        family="epd_sans",
        style="normal",
        cap_px=cap_px,
        headroom_px=headroom_px,
        gap_px=2,
        alias_map={0x0397: 0x0048},  # Greek Eta -> Latin H
    )
    by_cp = {g.codepoint: g for g in emitted.glyphs}

    assert emitted.line_height == 18
    assert emitted.base_line == 3
    assert by_cp[0x0020].box_w == 0 and by_cp[0x0020].adv_w_fp4 == 4 * 16
    assert by_cp[ord("H")].box_w == 6 and by_cp[ord("H")].box_h == 12
    assert by_cp[ord("H")].ofs_x == 0 and by_cp[ord("H")].ofs_y == 0
    assert by_cp[ord("H")].adv_w_fp4 == (8 + 2) * 16
    assert by_cp[ord("g")].ofs_y == -3
    assert by_cp[ord("É")].box_h == 15 and by_cp[ord("É")].ofs_y == 0
    assert by_cp[ord("-")].ofs_y == 4
    assert emitted.codepoint_to_gid[0x0397] == emitted.codepoint_to_gid[0x0048]


def test_icon_search_and_config_sanity() -> None:
    res = search_icons("battery", vendor="icon_fa7", limit=5)
    assert len(res["matches"]) >= 1

    cfg = load_config()
    assert len(cfg.active_non_icon_codepoints()) == 592
    assert len(cfg.alias_map()) == 20
    assert cfg.project["project"]["cap_heights_px"] == [12, 16, 20, 24, 32, 40]


def test_hybrid_pipeline_end_to_end_and_pack(tmp_path: Path) -> None:
    cfg = load_config()
    report = run_build(
        cfg,
        sizes=[12, 32],
        styles=["normal"],
        codepoints=[0x0020, 0x0030, 0x0041, 0x0391, 0x004F, 0x0067, 0x00C9],
        emit_proofs=False,
    )
    assert report["strikes_compiled"] == 2
    assert report["flash_budget_ok"] is True
    assert report["total_rodata_bytes"] < 3_145_728

    c_12 = (cfg.repo_root / "build" / "c_arrays" / "humid1_font_epd_sans_normal_12.c").read_text(encoding="utf-8")
    assert "{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0}" in c_12
    assert "const lv_font_t humid1_font_epd_sans_normal_12 =" in c_12

    dist_dir = pack_distribution(cfg, mode="both", out_dir=tmp_path / "distro", create_zip=False)
    assert (dist_dir / "MANIFEST.json").is_file()
    assert (dist_dir / "humid1_epd_vault.json.gz").is_file()
    assert (dist_dir / "fonts" / "humid1_font_epd_sans_normal_12.c").is_file()
    assert (dist_dir / "fonts" / "humid1_font_epd_sans_normal_32.h").is_file()
