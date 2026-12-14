"""Unit tests for v3 Strike Vault serialization, LVGL firmware emission, test harness, and distribution packaging."""

from __future__ import annotations

import gzip
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np

from runner.config import REPO_ROOT, load_config
from runner.hint_raster import CompiledStrike, RasterizedGlyph
from runner.pack_dist import EXCLUDED_EXTENSIONS, pack_distribution
from runner.serializers import export_lvgl_c_file, export_master_headers, export_strike_vault


def _make_synthetic_strikes(tmp_path: Path) -> list[CompiledStrike]:
    bmp_a = np.array(
        [
            [0, 1, 1, 0],
            [1, 0, 0, 1],
            [1, 1, 1, 1],
            [1, 0, 0, 1],
        ],
        dtype=np.uint8,
    )
    bmp_v = np.array(
        [
            [1, 0, 0, 1],
            [1, 0, 0, 1],
            [0, 1, 1, 0],
            [0, 1, 1, 0],
        ],
        dtype=np.uint8,
    )
    bmp_icon = np.array(
        [
            [1, 1, 1, 1],
            [1, 0, 0, 1],
            [1, 0, 0, 1],
            [1, 1, 1, 1],
        ],
        dtype=np.uint8,
    )

    text_strike = CompiledStrike(
        ppem=14,
        modifier="sans",
        style="normal",
        symbol_name="humid1_font_epd_sans_normal_14",
        ttf_path=tmp_path / "epd_14px.designspace",
        font_ascent=12,
        font_descent=4,
        line_height=16,
        base_line=4,
        glyphs=[
            RasterizedGlyph(ord("A"), 1, "A", 8 * 16, 8, 4, 4, 1, 0, bmp_a),
            RasterizedGlyph(ord("V"), 2, "V", 8 * 16, 8, 4, 4, 1, 0, bmp_v),
        ],
        kern_pairs=[(1, 2, ord("A"), ord("V"), -1)],
        fallback_symbol="humid1_icon_fa7_solid_14",
    )
    icon_strike = CompiledStrike(
        ppem=14,
        modifier="icon_fa7",
        style="solid",
        symbol_name="humid1_icon_fa7_solid_14",
        ttf_path=tmp_path / "icon_fa7_solid.ufo",
        font_ascent=12,
        font_descent=2,
        line_height=14,
        base_line=2,
        glyphs=[
            RasterizedGlyph(0xF001, 1, "uniF001", 12 * 16, 12, 4, 4, 1, 0, bmp_icon),
        ],
        kern_pairs=[],
        fallback_symbol=None,
    )
    return [text_strike, icon_strike]


def test_vault_kerning_and_master_headers_with_test_harness(tmp_path: Path) -> None:
    strikes = _make_synthetic_strikes(tmp_path)
    c_dir = tmp_path / "c_arrays"
    vault_path = tmp_path / "humid1_epd_vault.json.gz"

    for s in strikes:
        export_lvgl_c_file(s, c_dir / f"{s.symbol_name}.c")
    export_master_headers(strikes, c_dir)
    export_strike_vault(strikes, vault_path)

    # Verify Strike Vault preserves kerning pairs
    with gzip.open(vault_path, "rt", encoding="utf-8") as f:
        vault = json.load(f)
    assert vault["schema_version"] == "3.0.0"
    assert vault["strikes"]["humid1_font_epd_sans_normal_14"]["kern_pairs"] == [[1, 2, -1]]

    # Verify circular-include-safe headers & LVGL test API files
    assert (c_dir / "epd_fonts.h").is_file()
    assert (c_dir / "humid1_fonts.h").is_file()
    assert (c_dir / "h1os_fonts.h").is_file()
    assert (c_dir / "humid1_epd_font_test.h").is_file()
    assert (c_dir / "humid1_epd_font_test.c").is_file()

    epd_h = (c_dir / "epd_fonts.h").read_text(encoding="utf-8")
    assert "#if !defined(LV_CONF_INTERNAL_H)" in epd_h
    assert "EPD_FONT_EXTERN_DECLARE(humid1_font_epd_sans_normal_14);" in epd_h
    assert '#include "humid1_epd_font_test.h"' in epd_h

    test_c = (c_dir / "humid1_epd_font_test.c").read_text(encoding="utf-8")
    assert "humid1_epd_font_test_render_page" in test_c
    assert "&humid1_font_epd_sans_normal_14" in test_c


def test_fw_emit_end_to_end_v3_vault(tmp_path: Path) -> None:
    strikes = _make_synthetic_strikes(tmp_path)
    vault_path = tmp_path / "humid1_epd_vault.json.gz"
    export_strike_vault(strikes, vault_path)

    out_dir = tmp_path / "fw_out"
    scheme_path = REPO_ROOT / "config" / "h1os_epd_v3.scheme.json"
    emit_script = REPO_ROOT / "tools" / "fw" / "humid1_fw_emit.py"

    res = subprocess.run(
        [
            sys.executable,
            str(emit_script),
            "--scheme",
            str(scheme_path),
            "--vault",
            str(vault_path),
            "--out-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"humid1_fw_emit.py failed:\n{res.stdout}\n{res.stderr}"
    assert (out_dir / "humid1_font_epd_sans_normal_14.c").is_file()
    assert (out_dir / "humid1_icon_fa7_solid_14.c").is_file()
    assert (out_dir / "humid1_fonts.h").is_file()
    assert (out_dir / "h1os_fonts.h").is_file()
    assert (out_dir / "humid1_epd_font_test.h").is_file()
    assert (out_dir / "humid1_epd_font_test.c").is_file()


def test_pack_distribution_excludes_debug_and_bdf(tmp_path: Path) -> None:
    # Stage minimal fake repo tree backed by real config/tools/licenses
    cfg = load_config(REPO_ROOT)
    strikes = _make_synthetic_strikes(tmp_path)

    build_dir = tmp_path / "build"
    c_dir = build_dir / "c_arrays"
    vault_path = build_dir / "dist" / "humid1_epd_vault.json.gz"
    for s in strikes:
        export_lvgl_c_file(s, c_dir / f"{s.symbol_name}.c")
    export_master_headers(strikes, c_dir)
    export_strike_vault(strikes, vault_path)

    # Plant forbidden debug/supplemental files inside c_arrays to verify strict exclusion
    (c_dir / "debug_check.pbm").write_text("P1\n1 1\n1\n", encoding="utf-8")
    (c_dir / "debug_check.bpm").write_text("debug", encoding="utf-8")
    (c_dir / "supplemental.bdf").write_text("STARTFONT 2.1\n", encoding="utf-8")
    (c_dir / "supplemental.afm").write_text("StartFontMetrics 4.1\n", encoding="utf-8")

    # Point a shallow copy of cfg at tmp_path with symlinks/copies for tools, config, masters/licenses, LICENSE, hw schemes
    for name in ("tools", "config", "LICENSE", "esp32s3-N8R8-hw_scheme.json", "generic_hw.json"):
        src = REPO_ROOT / name
        dst = tmp_path / name
        if src.is_dir():
            dst.symlink_to(src)
        else:
            dst.symlink_to(src)
    (tmp_path / "masters").mkdir()
    (tmp_path / "masters" / "licenses").symlink_to(REPO_ROOT / "masters" / "licenses")

    tmp_cfg = load_config(tmp_path)
    zip_path = pack_distribution(tmp_cfg, mode="both", out_dir=tmp_path / "dist_out", create_zip=True)
    assert zip_path.is_file()

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
    assert any(n.endswith("humid1_epd_vault.json.gz") for n in names)
    assert any(n.endswith("fonts/humid1_epd_font_test.c") for n in names)
    assert any(n.endswith("CMakeLists.txt") for n in names)
    assert any(n.endswith("cmake/epd_font_esp_idf.cmake") for n in names)
    assert any(n.endswith("licenses/epd-font_MIT_LICENSE.txt") for n in names)
    for n in names:
        assert Path(n).suffix.lower() not in EXCLUDED_EXTENSIONS, f"Forbidden file leaked into distro: {n}"
