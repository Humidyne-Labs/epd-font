"""Tests for Direct LVGL v9 Emitter, Hybrid Pipeline, Firmware Emitter, C Syntax, and Packager."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from runner.config import load_config
from runner.epd_audit import MatrixFitStats, StrikeGlyph
from runner.pack_dist import pack_distribution
from runner.pipeline import run_build
from tools.emit_lvgl import (
    EmittedGlyph,
    EmittedStrike,
    build_lvgl_cmaps,
    emit_lvgl_c_and_h,
    pack_1bpp_msb,
    strike_glyphs_to_emitted_strike,
)

LVGL_STUB_H = """
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define LVGL_VERSION_MAJOR 9
#define LVGL_VERSION_MINOR 6
#define LVGL_VERSION_PATCH 0
#define LV_VERSION_CHECK(x,y,z) (1)
#define LV_OPA_COVER 255
#define LV_EVENT_ALL 0
#define LV_ALIGN_TOP_LEFT 0
#define LV_ALIGN_TOP_RIGHT 1
#define LV_ALIGN_BOTTOM_LEFT 2
#define LV_ALIGN_BOTTOM_RIGHT 3
#define LV_ALIGN_LEFT_MID 4
#define LV_ALIGN_CENTER 5
#define LV_TEXT_ALIGN_LEFT 0
#define LV_TEXT_ALIGN_CENTER 1
#define LV_LABEL_LONG_WRAP 0
#define LV_LABEL_LONG_CLIP 1
#define LV_FONT_FMT_TXT_PLAIN 0
#define LV_FONT_FMT_TXT_CMAP_FORMAT0_TINY 0
#define LV_FONT_FMT_TXT_CMAP_FORMAT0_FULL 1
#define LV_FONT_FMT_TXT_CMAP_SPARSE_TINY 2
#define LV_FONT_FMT_TXT_CMAP_SPARSE_FULL 3
#define LV_FONT_SUBPX_NONE 0
#define LV_ATTRIBUTE_LARGE_CONST
#define LV_FONT_DECLARE(name) extern const lv_font_t name

typedef struct _lv_font_t lv_font_t;
typedef struct _lv_obj_t lv_obj_t;
typedef struct _lv_timer_t lv_timer_t;
typedef void (*lv_timer_cb_t)(lv_timer_t *);
typedef void (*lv_event_cb_t)(void *);
typedef struct { int32_t x; int32_t y; } lv_point_precise_t;
typedef uint32_t lv_color_t;

typedef struct {
    uint32_t bitmap_index;
    uint32_t adv_w;
    uint16_t box_w;
    uint16_t box_h;
    int16_t ofs_x;
    int16_t ofs_y;
} lv_font_fmt_txt_glyph_dsc_t;

typedef struct {
    uint32_t range_start;
    uint16_t range_length;
    uint16_t glyph_id_start;
    const uint16_t *unicode_list;
    const void *glyph_id_ofs_list;
    uint16_t list_length;
    uint8_t type;
} lv_font_fmt_txt_cmap_t;

typedef struct {
    uint32_t last_glyph_id;
    uint32_t last_letter;
} lv_font_fmt_txt_glyph_cache_t;

typedef struct {
    const uint8_t *glyph_bitmap;
    const lv_font_fmt_txt_glyph_dsc_t *glyph_dsc;
    const lv_font_fmt_txt_cmap_t *cmaps;
    const void *kern_dsc;
    uint16_t kern_scale;
    uint16_t cmap_num;
    uint16_t bpp;
    uint16_t kern_classes;
    uint16_t bitmap_format;
    lv_font_fmt_txt_glyph_cache_t *cache;
} lv_font_fmt_txt_dsc_t;

struct _lv_font_t {
    const void *get_glyph_dsc;
    const void *get_glyph_bitmap;
    const void *release_glyph;
    int32_t line_height;
    int32_t base_line;
    int32_t cap_height;
    int32_t x_height;
    uint8_t subpx;
    int8_t underline_position;
    int8_t underline_thickness;
    const void *dsc;
    const lv_font_t *fallback;
    uint8_t static_bitmap;
    void *user_data;
};

static inline void lv_font_get_glyph_dsc_fmt_txt(void) {}
static inline void lv_font_get_bitmap_fmt_txt(void) {}
static inline lv_obj_t *lv_screen_active(void) { return NULL; }
static inline void lv_obj_clean(lv_obj_t *o) { (void)o; }
static inline lv_color_t lv_color_white(void) { return 0xFFFFFF; }
static inline lv_color_t lv_color_black(void) { return 0x000000; }
static inline void lv_obj_set_style_bg_color(lv_obj_t *o, lv_color_t c, int s) { (void)o; (void)c; (void)s; }
static inline void lv_obj_set_style_bg_opa(lv_obj_t *o, int a, int s) { (void)o; (void)a; (void)s; }
static inline void lv_obj_remove_event_cb(lv_obj_t *o, lv_event_cb_t cb) { (void)o; (void)cb; }
static inline void lv_obj_add_event_cb(lv_obj_t *o, lv_event_cb_t cb, int e, void *u) { (void)o; (void)cb; (void)e; (void)u; }
static inline lv_obj_t *lv_label_create(lv_obj_t *p) { (void)p; return NULL; }
static inline void lv_label_set_text(lv_obj_t *o, const char *t) { (void)o; (void)t; }
static inline void lv_label_set_long_mode(lv_obj_t *o, int m) { (void)o; (void)m; }
static inline void lv_obj_set_width(lv_obj_t *o, int w) { (void)o; (void)w; }
static inline void lv_obj_set_style_text_font(lv_obj_t *o, const lv_font_t *f, int s) { (void)o; (void)f; (void)s; }
static inline void lv_obj_set_style_text_color(lv_obj_t *o, lv_color_t c, int s) { (void)o; (void)c; (void)s; }
static inline void lv_obj_set_style_text_align(lv_obj_t *o, int a, int s) { (void)o; (void)a; (void)s; }
static inline void lv_obj_align(lv_obj_t *o, int a, int x, int y) { (void)o; (void)a; (void)x; (void)y; }
static inline void lv_obj_set_pos(lv_obj_t *o, int x, int y) { (void)o; (void)x; (void)y; }
static inline lv_obj_t *lv_line_create(lv_obj_t *p) { (void)p; return NULL; }
static inline void lv_line_set_points(lv_obj_t *o, const lv_point_precise_t *pts, uint32_t n) { (void)o; (void)pts; (void)n; }
static inline void lv_obj_set_style_line_width(lv_obj_t *o, int w, int s) { (void)o; (void)w; (void)s; }
static inline void lv_obj_set_style_line_color(lv_obj_t *o, lv_color_t c, int s) { (void)o; (void)c; (void)s; }
static inline lv_timer_t *lv_timer_create(lv_timer_cb_t cb, uint32_t period, void *u) { (void)cb; (void)period; (void)u; return NULL; }
static inline void lv_timer_delete(lv_timer_t *t) { (void)t; }
"""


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
    cap_px, headroom_px, total_h = 12, 3, 18

    bmp_space = np.zeros((total_h, 4), dtype=bool)
    bmp_h = np.zeros((total_h, 8), dtype=bool)
    bmp_h[3:15, 1:7] = True

    bmp_g = np.zeros((total_h, 8), dtype=bool)
    bmp_g[6:18, 0:7] = True

    bmp_e_acute = np.zeros((total_h, 8), dtype=bool)
    bmp_e_acute[0:15, 0:7] = True

    bmp_dash = np.zeros((total_h, 6), dtype=bool)
    bmp_dash[9:11, 1:5] = True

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
        alias_map={0x0397: 0x0048},
    )
    by_cp = {g.codepoint: g for g in emitted.glyphs}

    assert emitted.line_height == 18
    assert emitted.base_line == 3
    assert by_cp[0x0020].box_w == 0 and by_cp[0x0020].adv_w_fp4 == 4 * 16
    assert by_cp[ord("H")].box_w == 6 and by_cp[ord("H")].box_h == 12
    assert by_cp[ord("H")].ofs_x == 0 and by_cp[ord("H")].ofs_y == 0
    assert by_cp[ord("H")].adv_w_fp4 == (6 + 2) * 16
    assert by_cp[ord("g")].ofs_y == -3
    assert by_cp[ord("É")].box_h == 15 and by_cp[ord("É")].ofs_y == 0
    assert by_cp[ord("-")].ofs_y == 4
    assert emitted.codepoint_to_gid[0x0397] == emitted.codepoint_to_gid[0x0048]


def test_config_sanity() -> None:
    cfg = load_config()
    assert cfg.version == "4.1.0"
    assert len(cfg.active_non_icon_codepoints()) == 235
    assert len(cfg.alias_map()) == 23
    assert cfg.cap_heights_px == [12, 16, 20, 24, 32, 40]
    assert (cfg.repo_root / "config" / "h1os_epd_v4.scheme.json").is_file()


def test_hybrid_pipeline_end_to_end_fw_emit_and_pack(tmp_path: Path) -> None:
    cfg = load_config()
    build_tmp = tmp_path / "build"
    report = run_build(
        cfg,
        sizes=[12, 32],
        styles=["normal"],
        codepoints=[0x0020, 0x0030, 0x0041, 0x0391, 0x004F, 0x0067, 0x006C, 0x007C, 0x0070, 0x03C1],
        emit_proofs=False,
        out_root=build_tmp,
    )
    assert report["strikes_compiled"] == 2
    assert report["failure_count"] == 0
    assert report["flash_budget_ok"] is True
    assert report["total_rodata_bytes"] < 3_145_728

    c_dir = build_tmp / "c_arrays"
    c_12 = (c_dir / "humid1_font_epd_sans_normal_12.c").read_text(encoding="utf-8")
    assert "{.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0}" in c_12
    assert "const lv_font_t humid1_font_epd_sans_normal_12 =" in c_12
    assert (c_dir / "humid1_fonts.h").is_file()
    assert (c_dir / "h1os_fonts.h").is_file()
    assert (c_dir / "humid1_epd_font_test.h").is_file()
    assert (c_dir / "humid1_epd_font_test.c").is_file()

    dist_dir = pack_distribution(
        cfg,
        mode="both",
        out_dir=tmp_path / "distro",
        create_zip=False,
        build_root=build_tmp,
    )
    assert (dist_dir / "MANIFEST.json").is_file()
    assert (dist_dir / "humid1_epd_vault.json.gz").is_file()
    assert (dist_dir / "schemes" / "h1os_epd_v4.scheme.json").is_file()
    assert (dist_dir / "fonts" / "humid1_fonts.h").is_file()
    assert (dist_dir / "fonts" / "h1os_fonts.h").is_file()
    assert (dist_dir / "fonts" / "humid1_epd_font_test.c").is_file()
    assert (dist_dir / "metrics" / "char_widths_humid1_font_epd_sans_normal_12.csv").is_file()

    # Verify zero-dependency firmware vault emitter works end-to-end on the packed distro
    fw_out = tmp_path / "fw_generated"
    res = subprocess.run(
        [
            sys.executable,
            str(dist_dir / "tools" / "humid1_fw_emit.py"),
            "--scheme",
            str(dist_dir / "schemes" / "h1os_epd_v4.scheme.json"),
            "--vault",
            str(dist_dir / "humid1_epd_vault.json.gz"),
            "--out-dir",
            str(fw_out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"humid1_fw_emit failed:\n{res.stdout}\n{res.stderr}"
    assert (fw_out / "humid1_fonts.h").is_file()
    assert (fw_out / "h1os_fonts.h").is_file()
    assert (fw_out / "humid1_epd_font_test.c").is_file()

    # Syntax-check generated C sources against minimal LVGL v9 stub if gcc is available
    gcc = shutil.which("gcc")
    if gcc:
        stub_dir = tmp_path / "lvgl_stub"
        stub_dir.mkdir(parents=True, exist_ok=True)
        (stub_dir / "lvgl.h").write_text(LVGL_STUB_H, encoding="utf-8")
        proof_dir = dist_dir / "examples" / "lvgl_font_proof_app"
        assert (proof_dir / "epd_font_proof_app.c").is_file()
        assert (proof_dir / "epd_font_proof_app.h").is_file()
        c_files = sorted((dist_dir / "fonts").glob("*.c")) + [
            proof_dir / "epd_font_proof_app.c",
            proof_dir / "main_example.c",
        ]
        for c_file in c_files:
            cc = subprocess.run(
                [gcc, "-fsyntax-only", "-std=c11", f"-I{stub_dir}", f"-I{dist_dir / 'fonts'}", f"-I{proof_dir}", str(c_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert cc.returncode == 0, f"C syntax error in {c_file.name}:\n{cc.stderr}"
