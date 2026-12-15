#!/usr/bin/env python3
"""
Export Virgin Upstream TTFs to Clean, Linted .ufoz Masters.

Reads the 4 upstream TTFs from font_raw/:
  - RobotoFlex-VariableFont.ttf -> masters/sans/EPDSans-{Upright,Italic}-{Default,Bold}.ufoz
  - Recursive-VariableFont.ttf  -> masters/mono/EPDMono-{Upright,Italic}-{A,B,C}.ufoz
  - DejaVuSans.ttf + STIXTwoMath-Regular.ttf -> masters/symbols/Symbols-Regular.ufoz

Every exported .ufoz contains the active non-icon manifest codepoints (592 total),
is saved atomically to avoid Windows ZIP file-lock collisions, and is validated
with tools.pack_ufos.lint_ufo() for zero errors and zero warnings.
"""

from __future__ import annotations

import gc
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import ufoLib2
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOFileStructure
from fontTools.varLib.instancer import instantiateVariableFont

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runner.config import load_config
from runner.ufo_utils import build_unicode_index, extract_ttfont_to_ufo

from tools.pack_ufos import lint_ufo

FONT_RAW_DIR = REPO_ROOT / "font_raw"
MASTERS_DIR = REPO_ROOT / "masters"

REQUIRED_TTFS = (
    "RobotoFlex-VariableFont.ttf",
    "Recursive-VariableFont.ttf",
    "DejaVuSans.ttf",
    "STIXTwoMath-Regular.ttf",
)


@dataclass(frozen=True)
class VariableExportSpec:
    """Specification for instantiating and exporting one variable-font master."""

    source_ttf: str
    target_rel: str
    family_name: str
    style_name: str
    axis_limits: dict[str, float]
    italic_angle: float = 0.0
    is_mono: bool = False
    mono_width: int = 600


VARIABLE_SPECS: tuple[VariableExportSpec, ...] = (
    # EPDSans (RobotoFlex)
    VariableExportSpec(
        source_ttf="RobotoFlex-VariableFont.ttf",
        target_rel="sans/EPDSans-Upright-Default.ufoz",
        family_name="EPD Sans",
        style_name="Upright Default",
        axis_limits={"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "slnt": 0.0},
    ),
    VariableExportSpec(
        source_ttf="RobotoFlex-VariableFont.ttf",
        target_rel="sans/EPDSans-Upright-Bold.ufoz",
        family_name="EPD Sans",
        style_name="Upright Bold",
        axis_limits={"wght": 700.0, "wdth": 100.0, "opsz": 14.0, "slnt": 0.0},
    ),
    VariableExportSpec(
        source_ttf="RobotoFlex-VariableFont.ttf",
        target_rel="sans/EPDSans-Italic-Default.ufoz",
        family_name="EPD Sans",
        style_name="Italic Default",
        axis_limits={"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "slnt": -10.0},
        italic_angle=-10.0,
    ),
    VariableExportSpec(
        source_ttf="RobotoFlex-VariableFont.ttf",
        target_rel="sans/EPDSans-Italic-Bold.ufoz",
        family_name="EPD Sans",
        style_name="Italic Bold",
        axis_limits={"wght": 700.0, "wdth": 100.0, "opsz": 14.0, "slnt": -10.0},
        italic_angle=-10.0,
    ),
    # EPDMono (Recursive)
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Upright-A.ufoz",
        family_name="EPD Mono",
        style_name="Upright A",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 400.0, "slnt": 0.0, "CRSV": 0.0},
        is_mono=True,
    ),
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Upright-B.ufoz",
        family_name="EPD Mono",
        style_name="Upright B",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 600.0, "slnt": 0.0, "CRSV": 0.0},
        is_mono=True,
    ),
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Upright-C.ufoz",
        family_name="EPD Mono",
        style_name="Upright C",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 700.0, "slnt": 0.0, "CRSV": 0.0},
        is_mono=True,
    ),
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Italic-A.ufoz",
        family_name="EPD Mono",
        style_name="Italic A",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 400.0, "slnt": -12.0, "CRSV": 0.5},
        italic_angle=-12.0,
        is_mono=True,
    ),
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Italic-B.ufoz",
        family_name="EPD Mono",
        style_name="Italic B",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 600.0, "slnt": -12.0, "CRSV": 0.5},
        italic_angle=-12.0,
        is_mono=True,
    ),
    VariableExportSpec(
        source_ttf="Recursive-VariableFont.ttf",
        target_rel="mono/EPDMono-Italic-C.ufoz",
        family_name="EPD Mono",
        style_name="Italic C",
        axis_limits={"MONO": 1.0, "CASL": 0.0, "wght": 700.0, "slnt": -12.0, "CRSV": 0.5},
        italic_angle=-12.0,
        is_mono=True,
    ),
)


def _verify_required_ttfs() -> None:
    """Ensure all required upstream TTF files exist before starting export."""
    missing = [name for name in REQUIRED_TTFS if not (FONT_RAW_DIR / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing virgin TTF source(s) in {FONT_RAW_DIR}: {', '.join(missing)}"
        )


def _save_ufoz_atomic(ufo: ufoLib2.Font, target: Path) -> None:
    """Save a UFO as .ufoz via a temporary file to prevent Windows ZIP locks."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_suffix(".tmp.ufoz")
    if tmp_path.exists():
        tmp_path.unlink()
    ufo.save(str(tmp_path), structure=UFOFileStructure.ZIP, overwrite=True)
    del ufo
    gc.collect()
    os.replace(tmp_path, target)


def _export_variable_master(spec: VariableExportSpec, active_cps: list[int]) -> Path:
    """Instantiate a variable TTF at axis_limits and export to .ufoz."""
    src_path = FONT_RAW_DIR / spec.source_ttf
    tt_vf = TTFont(str(src_path))
    try:
        tt_inst = instantiateVariableFont(tt_vf, spec.axis_limits)
    finally:
        tt_vf.close()

    try:
        ufo = extract_ttfont_to_ufo(
            tt_inst,
            family_name=spec.family_name,
            style_name=spec.style_name,
            codepoints=active_cps,
            target_upm=1000,
            italic_angle=spec.italic_angle,
            is_mono=spec.is_mono,
            mono_width=spec.mono_width,
        )
    finally:
        tt_inst.close()

    target = MASTERS_DIR / spec.target_rel
    _save_ufoz_atomic(ufo, target)
    return target


def _export_symbols_master(active_cps: list[int]) -> Path:
    """Export DejaVuSans + STIXTwoMath fallback codepoints into Symbols-Regular.ufoz."""
    dejavu_tt = TTFont(str(FONT_RAW_DIR / "DejaVuSans.ttf"))
    try:
        sym_ufo = extract_ttfont_to_ufo(
            dejavu_tt,
            family_name="Symbols",
            style_name="Regular",
            codepoints=active_cps,
            target_upm=1000,
        )
    finally:
        dejavu_tt.close()

    existing_cps = set(build_unicode_index(sym_ufo).keys())
    missing_cps = sorted(set(active_cps) - existing_cps)

    if missing_cps:
        stix_tt = TTFont(str(FONT_RAW_DIR / "STIXTwoMath-Regular.ttf"))
        try:
            stix_ufo = extract_ttfont_to_ufo(
                stix_tt,
                family_name="Symbols",
                style_name="Regular",
                codepoints=missing_cps,
                target_upm=1000,
            )
        finally:
            stix_tt.close()

        glyph_order = list(sym_ufo.lib.get("public.glyphOrder", []))
        for gname in stix_ufo.keys():  # noqa: SIM118
            if gname == ".notdef" or gname in sym_ufo:
                continue
            src_g = stix_ufo[gname]
            dst_g = sym_ufo.newGlyph(gname)
            dst_g.width = src_g.width
            dst_g.unicodes = list(src_g.unicodes)
            rec = RecordingPen()
            src_g.draw(rec)
            rec.replay(dst_g.getPen())
            glyph_order.append(gname)
        sym_ufo.lib["public.glyphOrder"] = glyph_order

    covered = set(build_unicode_index(sym_ufo).keys()) & set(active_cps)
    if len(covered) != len(set(active_cps)):
        still_missing = sorted(set(active_cps) - covered)
        raise RuntimeError(
            f"Symbols-Regular.ufoz incomplete: {len(covered)}/{len(set(active_cps))}, "
            f"missing={[hex(cp) for cp in still_missing[:10]]}"
        )

    target = MASTERS_DIR / "symbols" / "Symbols-Regular.ufoz"
    _save_ufoz_atomic(sym_ufo, target)
    return target


def main() -> None:
    t0 = time.perf_counter()
    _verify_required_ttfs()
    cfg = load_config()
    active_cps = sorted(set(cfg.active_non_icon_codepoints()))
    active_set = set(active_cps)

    exported_paths: list[Path] = []
    for spec in VARIABLE_SPECS:
        exported_paths.append(_export_variable_master(spec, active_cps))
    exported_paths.append(_export_symbols_master(active_cps))

    print(
        f"Exported {len(exported_paths)} virgin .ufoz masters in {time.perf_counter() - t0:.2f}s"
    )
    print(f"{'Master':<46} {'Glyphs':>6} {'Manifest':>10} {'KB':>8} {'Lint':>10}")
    print("-" * 86)

    failures: list[str] = []
    for path in exported_paths:
        rel = str(path.relative_to(REPO_ROOT)).replace("\\", "/")
        ufo = ufoLib2.Font.open(path)
        try:
            lint_res = lint_ufo(ufo, rel)
            cov = len(set(build_unicode_index(ufo).keys()) & active_set)
            g_count = len(ufo)
        finally:
            if hasattr(ufo, "close"):
                ufo.close()
        size_kb = path.stat().st_size / 1024.0
        err_cnt = len(lint_res["errors"])
        warn_cnt = len(lint_res["warnings"])
        status = "OK" if err_cnt == 0 and warn_cnt == 0 else f"E={err_cnt},W={warn_cnt}"
        print(f"{rel:<46} {g_count:>6} {cov:>5}/{len(active_set):<4} {size_kb:>7.1f} {status:>10}")
        if err_cnt > 0 or warn_cnt > 0:
            failures.append(f"{rel}: errors={lint_res['errors']}, warnings={lint_res['warnings']}")

    if failures:
        print("\nLint failures detected:")
        for item in failures:
            print(" ", item)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
