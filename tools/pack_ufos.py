#!/usr/bin/env python3
"""
UFO 3 Linter & Portable .ufoz (ZIP) Converter.

Lints all UFO masters under masters/ (fontinfo metrics, duplicate unicodes,
dangling component references, non-finite point coordinates), converts each
.ufo directory into a single lossless .ufoz archive via ufoLib2
(UFOFileStructure.ZIP), verifies round-trip integrity before removing the
unpacked .ufo directory, and writes build/ufo_lint_report.json.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import ufoLib2
from fontTools.ufoLib import UFOFileStructure

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runner.ufo_utils import build_unicode_index


def _dir_stats(path: Path) -> tuple[int, int]:
    """Return (file_count, total_bytes) for a file or directory tree."""
    if path.is_file():
        return 1, path.stat().st_size
    files = [p for p in path.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def lint_ufo(ufo: ufoLib2.Font, rel_path: str) -> dict[str, Any]:
    """Run structural, metric, component, and coordinate lint checks on a UFO."""
    warnings: list[str] = []
    errors: list[str] = []

    info = ufo.info
    upm = info.unitsPerEm
    cap_h = info.capHeight
    asc = info.ascender
    desc = info.descender
    if upm is None or upm <= 0:
        errors.append(f"Invalid unitsPerEm={upm}")
    if cap_h is None or cap_h <= 0:
        warnings.append(f"Missing/non-positive capHeight={cap_h}")
    if asc is None:
        warnings.append("Missing ascender")
    if desc is None:
        warnings.append("Missing descender")

    cp_owners: dict[int, list[str]] = {}
    contour_glyphs = 0
    component_glyphs = 0
    empty_glyphs = 0
    dangling_components: list[str] = []
    non_finite_coords: list[str] = []

    for gname in ufo.keys():  # noqa: SIM118
        g = ufo[gname]
        for cp in g.unicodes:
            cp_owners.setdefault(cp, []).append(gname)

        has_c = bool(g.contours)
        has_comp = bool(g.components)
        if has_c:
            contour_glyphs += 1
        if has_comp:
            component_glyphs += 1
        if not has_c and not has_comp:
            empty_glyphs += 1

        has_non_finite = not math.isfinite(float(g.width))
        for comp in g.components:
            if comp.baseGlyph not in ufo:
                dangling_components.append(f"{gname}->{comp.baseGlyph}")
            if not all(math.isfinite(float(v)) for v in comp.transformation):
                has_non_finite = True

        for contour in g.contours:
            for pt in contour.points:
                if not (math.isfinite(pt.x) and math.isfinite(pt.y)):
                    has_non_finite = True
                    break
            if has_non_finite:
                break

        if has_non_finite:
            non_finite_coords.append(gname)

    dup_unicodes = {
        f"U+{cp:04X}": owners
        for cp, owners in sorted(cp_owners.items())
        if len(owners) > 1
    }
    if dup_unicodes:
        warnings.append(f"{len(dup_unicodes)} duplicate Unicode mappings")
    if dangling_components:
        errors.append(f"Dangling components: {dangling_components[:5]}")
    if non_finite_coords:
        errors.append(f"Non-finite coordinates in: {non_finite_coords[:5]}")

    return {
        "path": rel_path,
        "glyph_count": len(ufo),
        "unicode_count": len(cp_owners),
        "contour_glyphs": contour_glyphs,
        "component_glyphs": component_glyphs,
        "empty_glyphs": empty_glyphs,
        "duplicate_unicodes": dup_unicodes,
        "dangling_components": dangling_components,
        "non_finite_coords": non_finite_coords,
        "warnings": warnings,
        "errors": errors,
    }


def _geometry_totals(font: ufoLib2.Font) -> tuple[int, int]:
    contours = 0
    points = 0
    for gname in font.keys():  # noqa: SIM118
        g = font[gname]
        contours += len(g.contours)
        points += sum(len(c.points) for c in g.contours)
    return contours, points


def main() -> None:
    parser = argparse.ArgumentParser(description="Lint UFO 3 masters and pack .ufo into .ufoz archives.")
    parser.add_argument(
        "--delete-ufo",
        action="store_true",
        help="Delete source .ufo directories after strict round-trip verification.",
    )
    args = parser.parse_args()

    t0 = time.perf_counter()
    masters_dir = REPO_ROOT / "masters"
    if not masters_dir.is_dir():
        raise FileNotFoundError(f"masters/ directory not found at {masters_dir}")

    ufo_dirs = sorted(p for p in masters_dir.rglob("*.ufo") if p.is_dir())
    ufoz_files = sorted(p for p in masters_dir.rglob("*.ufoz") if p.is_file())

    report_entries: list[dict[str, Any]] = []
    total_files_before = 0
    total_bytes_before = 0
    total_files_after = 0
    total_bytes_after = 0
    converted_count = 0
    error_fonts: list[str] = []
    warning_fonts: list[str] = []

    for ufo_dir in ufo_dirs:
        rel = str(ufo_dir.relative_to(REPO_ROOT)).replace("\\", "/")
        f_before, b_before = _dir_stats(ufo_dir)
        total_files_before += f_before
        total_bytes_before += b_before

        ufo = ufoLib2.Font.open(ufo_dir)
        lint_res = lint_ufo(ufo, rel)
        lint_res["files_before"] = f_before
        lint_res["bytes_before"] = b_before

        if lint_res["errors"]:
            error_fonts.append(f"{rel}: {lint_res['errors']}")
            total_files_after += f_before
            total_bytes_after += b_before
            report_entries.append(lint_res)
            continue

        if lint_res["warnings"]:
            warning_fonts.append(f"{rel}: {lint_res['warnings']}")

        ufoz_path = ufo_dir.with_suffix(".ufoz")
        ufo.save(
            ufoz_path,
            formatVersion=3,
            structure=UFOFileStructure.ZIP,
            overwrite=True,
            validate=True,
        )

        # Strict round-trip verification before optionally deleting unpacked .ufo directory
        reopened = ufoLib2.Font.open(ufoz_path)
        if (
            len(reopened) != len(ufo)
            or build_unicode_index(reopened) != build_unicode_index(ufo)
            or _geometry_totals(reopened) != _geometry_totals(ufo)
            or dict(reopened.kerning) != dict(ufo.kerning)
            or (reopened.features.text or "") != (ufo.features.text or "")
        ):
            raise RuntimeError(f"Round-trip verification failed for {ufoz_path}")

        if args.delete_ufo:
            shutil.rmtree(ufo_dir)
        f_after, b_after = _dir_stats(ufoz_path)
        if not args.delete_ufo:
            f_after += f_before
            b_after += b_before
        total_files_after += f_after
        total_bytes_after += b_after
        lint_res["ufoz_path"] = str(ufoz_path.relative_to(REPO_ROOT)).replace("\\", "/")
        lint_res["files_after"] = f_after
        lint_res["bytes_after"] = b_after
        converted_count += 1
        report_entries.append(lint_res)

    # Lint any already-packed .ufoz files not paired with a .ufo dir
    packed_stems = {d.with_suffix(".ufoz") for d in ufo_dirs}
    for ufoz_file in ufoz_files:
        if ufoz_file in packed_stems:
            continue
        rel = str(ufoz_file.relative_to(REPO_ROOT)).replace("\\", "/")
        f_cnt, b_cnt = _dir_stats(ufoz_file)
        total_files_before += f_cnt
        total_bytes_before += b_cnt
        total_files_after += f_cnt
        total_bytes_after += b_cnt
        ufo = ufoLib2.Font.open(ufoz_file)
        lint_res = lint_ufo(ufo, rel)
        lint_res["ufoz_path"] = rel
        lint_res["files_before"] = f_cnt
        lint_res["bytes_before"] = b_cnt
        lint_res["files_after"] = f_cnt
        lint_res["bytes_after"] = b_cnt
        if lint_res["errors"]:
            error_fonts.append(f"{rel}: {lint_res['errors']}")
        if lint_res["warnings"]:
            warning_fonts.append(f"{rel}: {lint_res['warnings']}")
        report_entries.append(lint_res)

    out_report = REPO_ROOT / "build" / "ufo_lint_report.json"
    out_report.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "total_fonts_checked": len(report_entries),
        "converted_to_ufoz": converted_count,
        "files_before": total_files_before,
        "files_after": total_files_after,
        "mb_before": round(total_bytes_before / (1024 * 1024), 2),
        "mb_after": round(total_bytes_after / (1024 * 1024), 2),
        "error_count": len(error_fonts),
        "warning_count": len(warning_fonts),
    }
    with out_report.open("w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "fonts": report_entries}, fh, indent=2)

    print(f"UFO Lint & .ufoz Conversion finished in {summary['elapsed_sec']:.2f}s")
    print(
        f"  Fonts: {summary['total_fonts_checked']} checked, {converted_count} converted to .ufoz"
    )
    print(
        f"  Files: {total_files_before:,} -> {total_files_after:,} | Size: {summary['mb_before']} MB -> {summary['mb_after']} MB"
    )
    print(f"  Errors: {len(error_fonts)} | Warnings: {len(warning_fonts)}")
    for w in warning_fonts[:10]:
        print("  WARN:", w)
    if error_fonts:
        for e in error_fonts:
            print("  ERR :", e)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
