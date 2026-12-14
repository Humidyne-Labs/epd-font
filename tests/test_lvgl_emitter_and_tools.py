"""Tests for Direct LVGL v9 Emitter, Decision Agents, Agent Tools, and Packager."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from runner.config import load_config
from runner.pack_dist import pack_distribution
from runner.pipeline import run_build
from tools.agent.tools.epd_typography import measure_string_budget, search_icons
from tools.decision_agents import (
    RepairProposal,
    ZeroTrustGatekeeper,
    build_tile_patch_gbnf,
    build_tile_patch_json_schema,
    render_side_by_side_proof,
)
from tools.emit_lvgl import (
    EmittedGlyph,
    EmittedStrike,
    build_lvgl_cmaps,
    emit_lvgl_c_and_h,
    pack_1bpp_msb,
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
    cp_to_gid = {0x0041: 1, 0x0391: 1, 0x102B3: 2}  # 0x0391 aliases 0x0041 -> GID 1; 0x102B3 > 0xFFFF from 0x0041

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


def test_zero_trust_gatekeeper_and_schemas(tmp_path: Path) -> None:
    schema = build_tile_patch_json_schema(5, 4)
    assert schema["properties"]["grid_rows"]["minItems"] == 5
    gbnf = build_tile_patch_gbnf(5, 4)
    assert "tile ::=" in gbnf

    proof_png = render_side_by_side_proof(np.ones((10, 8), dtype=bool), np.ones((10, 8), dtype=bool), None, tmp_path / "proof.png", zoom=4)
    assert proof_png.is_file()

    gk = ZeroTrustGatekeeper(
        overrides_path=tmp_path / "tile_overrides.yaml",
        review_queue_path=tmp_path / "review_queue.yaml",
        max_attempts=3,
    )

    # Bad proposal (illegal char) followed by valid Profile A 5x4 'O' tile grid
    res_ok = gk.evaluate_patch_candidates(
        codepoint=0x004F,
        profile="A",
        proposals=[
            RepairProposal(action="propose_tile_patch", grid_rows=["XXXX", "XXXX", "XXXX", "XXXX", "XXXX"], reason="bad"),
            RepairProposal(action="propose_tile_patch", grid_rows=["▟██▙", "█  █", "█  █", "█  █", "▜██▛"], reason="valid_o"),
        ],
    )
    assert res_ok["accepted"] is True
    assert res_ok["attempts"] == 2
    assert (tmp_path / "tile_overrides.yaml").is_file()

    # 3 failing attempts escalate to review_queue.yaml
    res_fail = gk.evaluate_patch_candidates(
        codepoint=0x2295,
        profile="A",
        proposals=[
            RepairProposal(action="propose_tile_patch", grid_rows=["▌   ", "▌   ", "▌   ", "▌   ", "▌   "], reason="hairline1"),
            RepairProposal(action="propose_tile_patch", grid_rows=["▌   ", "▌   ", "▌   ", "▌   ", "▌   "], reason="hairline2"),
            RepairProposal(action="propose_tile_patch", grid_rows=["▌   ", "▌   ", "▌   ", "▌   ", "▌   "], reason="hairline3"),
        ],
    )
    assert res_fail["accepted"] is False
    assert res_fail["escalated"] is True
    assert "0x2295" in (tmp_path / "review_queue.yaml").read_text(encoding="utf-8")


def test_icon_search_and_end_to_end_subset_pipeline(tmp_path: Path) -> None:
    res = search_icons("battery", vendor="icon_fa7", limit=5)
    assert len(res["matches"]) >= 1

    cfg = load_config()
    report = run_build(
        cfg,
        scales=["1x"],
        modifiers=["sans"],
        styles=["normal"],
        codepoints=[0x0041, 0x0391, 0x0030, 0x004F],
        emit_proofs=False,
    )
    assert report["strikes_compiled"] == 1
    assert report["failure_count"] == 0

    budget = measure_string_budget("humid1_font_epd_sans_normal_10", "AΑ0O")
    assert budget["text_width_px"] > 0

    dist_dir = pack_distribution(cfg, mode="both", out_dir=tmp_path / "distro", create_zip=False)
    assert (dist_dir / "MANIFEST.json").is_file()
    assert (dist_dir / "humid1_epd_vault.json.gz").is_file()
    assert (dist_dir / "fonts" / "humid1_font_epd_sans_normal_10.c").is_file()
