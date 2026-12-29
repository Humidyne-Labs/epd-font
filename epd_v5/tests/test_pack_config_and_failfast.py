"""Unit tests for strict boundary JSON config loading and fail-fast pack invariants."""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from epd_v5.bitmap_source import CompiledGlyph, CompiledStrike, rasterize_terminus_bdf
from epd_v5.config import IosevkaPlanSpec
from epd_v5.export_lvgl import emit_pack_headers_and_cmake
from epd_v5.iosevka import IosevkaBuildError, build_in_place
from epd_v5.pack_config import (
    ConfigError,
    load_hardware_config,
    load_icons_config,
    load_pack_config,
    resolve_repo_root,
)


def test_load_real_configs_and_resolve_repo_root() -> None:
    cfg_path = Path("config/epd_font_v5.json")
    root = resolve_repo_root(cfg_path)
    assert (root / "pyproject.toml").is_file()

    pack_cfg = load_pack_config(cfg_path)
    hw_cfg = load_hardware_config(root / pack_cfg.hardware_config)
    icons_cfg = load_icons_config(root / pack_cfg.icons_config)

    assert pack_cfg.pack_id == "h1os_epd_v5"
    assert hw_cfg.flash_budget_bytes > 0
    assert len(icons_cfg.suites) >= 2


def test_load_pack_config_rejects_missing_required_keys(tmp_path: Path) -> None:
    raw = json.loads(Path("config/epd_font_v5.json").read_text(encoding="utf-8"))
    del raw["spdx_license"]
    bad_path = tmp_path / "bad_pack.json"
    bad_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigError, match="spdx_license"):
        load_pack_config(bad_path)

    raw2 = json.loads(Path("config/epd_font_v5.json").read_text(encoding="utf-8"))
    del raw2["anisotropic_kx_8x"]["Bold"]
    bad_kx = tmp_path / "bad_kx.json"
    bad_kx.write_text(json.dumps(raw2), encoding="utf-8")

    with pytest.raises(ConfigError, match="Bold"):
        load_pack_config(bad_kx)


def test_load_icons_config_rejects_invalid_hex_codepoint(tmp_path: Path) -> None:
    raw = json.loads(Path("config/icons_tier1.json").read_text(encoding="utf-8"))
    raw["suites"][0]["glyphs"][0]["cp"] = "NOT_HEX"
    bad_path = tmp_path / "bad_icons.json"
    bad_path.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigError, match="invalid hex codepoint"):
        load_icons_config(bad_path)


def test_emit_pack_headers_fails_fast_on_unknown_semantic_role(tmp_path: Path) -> None:
    pack_cfg = load_pack_config(Path("config/epd_font_v5.json"))
    icons_cfg = load_icons_config(Path("config/icons_tier1.json"))
    bad_pack = replace(
        pack_cfg, semantic_roles={"H1OS_FONT_BROKEN": "h1os_font_does_not_exist_99"}
    )

    dummy_glyph = CompiledGlyph(
        codepoint=ord("A"),
        name="A",
        advance_px=6,
        box_w=2,
        box_h=2,
        ofs_x=0,
        ofs_y=0,
        bitmap=np.ones((2, 2), dtype=np.uint8),
    )
    dummy_strike = CompiledStrike(
        symbol_name="h1os_font_epd_sans_normal_14",
        family="epd_sans",
        style="normal",
        size_px=14,
        line_height=14,
        base_line=3,
        cap_height=11,
        x_height=8,
        glyphs=(dummy_glyph,),
    )
    with pytest.raises(ConfigError, match="H1OS_FONT_BROKEN"):
        emit_pack_headers_and_cmake(
            [dummy_strike], bad_pack, icons_cfg, dist_dir=tmp_path
        )


def test_rasterize_terminus_bdf_fails_fast_on_missing_codepoint() -> None:
    with pytest.raises(ValueError, match="U\\+E000"):
        rasterize_terminus_bdf(
            Path("masters/terminus/ter-u12b.bdf"),
            "h1os_font_terminus_bold_12",
            12,
            codepoints=[32, ord("A"), 0xE000],
        )


def test_iosevka_build_in_place_wraps_subprocess_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _fake_which(name: str) -> str:
        return f"/usr/bin/{name}"

    def _fake_run(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=kwargs["timeout"])

    monkeypatch.setattr("epd_v5.iosevka.shutil.which", _fake_which)
    monkeypatch.setattr("epd_v5.iosevka.subprocess.run", _fake_run)

    with pytest.raises(IosevkaBuildError, match=r"timed out after 5\.0s"):
        build_in_place(tmp_path, IosevkaPlanSpec(), timeout_s=5.0)
