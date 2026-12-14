"""Main v4.0.0 Tile-Grammar Compilation & Gatekeeping Pipeline (SPEC-EPD-TILE-001 v2.0)."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from tools.decision_agents import render_side_by_side_proof
from tools.emit_lvgl import (
    EmittedGlyph,
    EmittedStrike,
    emit_lvgl_c_and_h,
    export_metrics_csv,
    export_strike_vault,
)
from tools.fw.humid1_runtime import emit_epd_font_test_harness
from tools.tile_compiler import (
    derive_bold,
    derive_italic,
    expand_tiles,
    grid_to_symbols,
    solve_tile_glyph,
    symbols_to_grid,
    try_derive_condensed,
    validate_anti_confusables,
    validate_glyph_topology,
)

from runner.config import TileProjectConfig
from runner.reference import DonorRasterizer, assign_glyph_spec

SAMPLE_PANGRAM = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 23.5°C 48%RH ±0.1Ω"


@dataclass
class BaseSolvedGlyph:
    cp: int
    profile: str
    tile_grid: np.ndarray
    donor_bmp: np.ndarray
    expected_fg: int
    expected_holes: int
    ofs_y_1x: int
    advance_px_1x: int
    is_tabular: bool


def _scale_factor(scale_key: str) -> float:
    return {"1x": 1.0, "1.5x": 1.5, "2x": 2.0}[scale_key]


def _scale_int(val: int, scale_key: str) -> int:
    return round(val * _scale_factor(scale_key))


def render_contact_sheet_png(
    strike: EmittedStrike,
    failed_cps: set[int],
    out_path: Path,
    zoom: int = 4,
    cols: int = 16,
) -> Path:
    """Render a 4x RGB contact proof sheet with sample pangram header and red borders on failures."""
    glyphs = strike.glyphs
    max_w = max((g.box_w for g in glyphs), default=8)
    max_h = max((g.box_h for g in glyphs), default=10)
    cell_pad = 6
    label_h = 12
    cell_w = max(max_w * zoom + cell_pad * 2, 52)
    cell_h = max_h * zoom + cell_pad * 2 + label_h

    # Compute sample pangram strip width
    gid_map = {g.glyph_id: g for g in glyphs}
    sample_w_px = 0
    for ch in SAMPLE_PANGRAM:
        gid = strike.codepoint_to_gid.get(ord(ch))
        if gid is not None and gid in gid_map:
            sample_w_px += gid_map[gid].advance_px
        else:
            sample_w_px += max(4, strike.size_px // 2)

    rows_cnt = max(1, (len(glyphs) + cols - 1) // cols)
    header_h = 24 + (strike.line_height * zoom) + 12
    grid_w = cols * cell_w
    canvas_w = max(grid_w + 16, sample_w_px * zoom + 24)
    canvas_h = header_h + rows_cnt * cell_h + 16

    img = Image.new("RGB", (canvas_w, canvas_h), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    pass_cnt = len(glyphs) - len(failed_cps)
    header_txt = (
        f"{strike.symbol_name} | {strike.size_px}px (LH={strike.line_height}) | "
        f"{pass_cnt}/{len(glyphs)} PASS ({len(failed_cps)} FAIL)"
    )
    draw.text((8, 6), header_txt, fill=(0, 0, 0))

    # Draw 4x sample pangram strip
    pen_x = 12
    baseline_y = 26 + (strike.line_height - strike.base_line) * zoom
    for ch in SAMPLE_PANGRAM:
        gid = strike.codepoint_to_gid.get(ord(ch))
        if gid is None or gid not in gid_map:
            pen_x += max(4, strike.size_px // 2) * zoom
            continue
        g = gid_map[gid]
        if g.box_w > 0 and g.box_h > 0:
            arr = np.asarray(g.bitmap, dtype=bool)
            gx0 = pen_x + g.ofs_x * zoom
            gy0 = baseline_y - (g.ofs_y + g.box_h) * zoom
            for r in range(g.box_h):
                for c in range(g.box_w):
                    if arr[r, c]:
                        px = gx0 + c * zoom
                        py = gy0 + r * zoom
                        draw.rectangle([px, py, px + zoom - 1, py + zoom - 1], fill=(0, 0, 0))
        pen_x += g.advance_px * zoom

    # Draw 16-column glyph grid
    for idx, g in enumerate(glyphs):
        gr = idx // cols
        gc = idx % cols
        x0 = 8 + gc * cell_w
        y0 = header_h + gr * cell_h
        is_fail = g.codepoint in failed_cps
        border_col = (220, 40, 40) if is_fail else (210, 210, 210)
        draw.rectangle([x0, y0, x0 + cell_w - 2, y0 + cell_h - 2], outline=border_col, width=2 if is_fail else 1)

        if g.box_w > 0 and g.box_h > 0:
            arr = np.asarray(g.bitmap, dtype=bool)
            bx0 = x0 + (cell_w - g.box_w * zoom) // 2
            by0 = y0 + cell_pad + (max_h - g.box_h) * zoom
            for r in range(g.box_h):
                for c in range(g.box_w):
                    if arr[r, c]:
                        px = bx0 + c * zoom
                        py = by0 + r * zoom
                        draw.rectangle([px, py, px + zoom - 1, py + zoom - 1], fill=(0, 0, 0))

        lbl_col = (200, 20, 20) if is_fail else (90, 90, 90)
        draw.text((x0 + 4, y0 + cell_h - label_h - 1), f"U+{g.codepoint:04X}", fill=lbl_col)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def run_build(
    cfg: TileProjectConfig,
    scales: list[str] | None = None,
    modifiers: list[str] | None = None,
    styles: list[str] | None = None,
    codepoints: list[int] | None = None,
    emit_proofs: bool = False,
    max_solver_time: float | None = None,
) -> dict[str, Any]:
    """Compile Tile-Grammar strikes, run Topology & Anti-Confusable Gates, and emit artifacts."""
    target_scales = scales or cfg.scales
    target_modifiers = modifiers or cfg.modifiers
    target_styles = styles or cfg.styles

    cfg.write_unified_icon_names()

    proofs_dir = cfg.repo_root / "build" / "proofs"
    if emit_proofs and proofs_dir.exists():
        shutil.rmtree(proofs_dir)

    active_cps = sorted(codepoints) if codepoints is not None else cfg.active_non_icon_codepoints()
    alias_to_canon = cfg.alias_map()
    tabular_cps = cfg.tabular_codepoints()
    overrides = cfg.tile_overrides.get("overrides") or {}
    fg_weight = int(cfg.metrics.get("solver", {}).get("fg_weight", 3))
    bg_weight = int(cfg.metrics.get("solver", {}).get("bg_weight", 2))
    max_t = float(max_solver_time if max_solver_time is not None else cfg.metrics.get("solver", {}).get("max_time_seconds", 1.0))

    rasterizer = DonorRasterizer(cfg.repo_root)
    term_cps = cfg.terminus_codepoints()

    all_strikes: list[EmittedStrike] = []
    audit_failures: list[dict[str, Any]] = []
    total_glyphs = 0
    passed_glyphs = 0
    solved_cache: dict[str, dict[int, BaseSolvedGlyph]] = {}
    condensed_cache: dict[tuple[str, int], tuple[np.ndarray, str]] = {}

    for mod in target_modifiers:
        mod_cps = [cp for cp in active_cps if cp in term_cps] if mod == "terminus" else list(active_cps)
        canon_cps = sorted({alias_to_canon.get(cp, cp) for cp in mod_cps})
        donor_key = "sans" if mod in ("sans", "condensed") else mod

        if donor_key not in solved_cache:
            base_solved: dict[int, BaseSolvedGlyph] = {}
            for cp in canon_cps:
                spec = assign_glyph_spec(cp, tabular_cps=tabular_cps)
                donor_bmp, exp_fg, exp_holes = rasterizer.render_target_bitmap(
                    cp,
                    target_h=spec.hm * 2,
                    target_w=spec.wm * 2,
                    modifier=donor_key,
                    ofs_y_1x=spec.ofs_y_1x,
                    profile=spec.profile,
                )
                cp_hex = f"0x{cp:04X}"
                if cp_hex in overrides and "grid_rows" in overrides[cp_hex]:
                    grid = symbols_to_grid(overrides[cp_hex]["grid_rows"])
                    prof = str(overrides[cp_hex].get("profile", spec.profile))
                else:
                    prof = spec.profile
                    solved_grid = solve_tile_glyph(
                        donor_bmp,
                        hm=spec.hm,
                        wm=spec.wm,
                        profile=prof,
                        fg_weight=fg_weight,
                        bg_weight=bg_weight,
                        expected_holes=exp_holes if prof == "A" else None,
                        max_time_seconds=max_t,
                    )
                    if solved_grid is not None and prof == "A":
                        topo_a = validate_glyph_topology(expand_tiles(solved_grid, "1x"), profile="A")
                        if any("COUNTER_LT_2X2" in tag for tag in topo_a["failures"]):
                            retry_grid = solve_tile_glyph(
                                donor_bmp,
                                hm=spec.hm,
                                wm=spec.wm,
                                profile="A",
                                fg_weight=2,
                                bg_weight=3,
                                expected_holes=max(1, exp_holes),
                                max_time_seconds=max_t,
                            )
                            if retry_grid is not None and validate_glyph_topology(expand_tiles(retry_grid, "1x"), profile="A")["passed"]:
                                solved_grid = retry_grid
                    if solved_grid is None and prof == "A":
                        prof = "B"
                        solved_grid = solve_tile_glyph(
                            donor_bmp,
                            hm=spec.hm,
                            wm=spec.wm,
                            profile="B",
                            fg_weight=fg_weight,
                            bg_weight=bg_weight,
                            max_time_seconds=max_t,
                        )
                    grid = solved_grid if solved_grid is not None else np.zeros((spec.hm, spec.wm), dtype=np.int32)

                base_solved[cp] = BaseSolvedGlyph(
                    cp=cp,
                    profile=prof,
                    tile_grid=grid,
                    donor_bmp=donor_bmp,
                    expected_fg=exp_fg,
                    expected_holes=exp_holes,
                    ofs_y_1x=spec.ofs_y_1x,
                    advance_px_1x=spec.advance_px_1x,
                    is_tabular=spec.is_tabular,
                )
            solved_cache[donor_key] = base_solved
        else:
            base_solved = solved_cache[donor_key]

        for scale_key in target_scales:
            sc_cfg = cfg.metrics["scales"][scale_key]
            cap_h = int(sc_cfg["cap_height_px"])
            x_h = int(sc_cfg["x_height_px"])
            line_h = int(sc_cfg["line_height_latin1_px"])
            base_l = int(sc_cfg["base_line_latin1_px"])

            for style in target_styles:
                if mod == "terminus" and style not in ("normal", "bold"):
                    continue
                fam_prefix = "humid1_font_terminus" if mod == "terminus" else f"humid1_font_epd_{mod}"
                sym_name = f"{fam_prefix}_{style}_{cap_h}"

                emitted_glyphs: list[EmittedGlyph] = []
                canon_to_gid: dict[int, int] = {}
                canon_bmps_for_confusable: dict[int, np.ndarray] = {}
                strike_failed_cps: set[int] = set()

                for gid_idx, cp in enumerate(canon_cps, start=1):
                    base = base_solved[cp]
                    eff_profile = base.profile
                    if mod == "condensed":
                        ckey = (donor_key, cp)
                        if ckey not in condensed_cache:
                            c_grid = try_derive_condensed(base.tile_grid, min_cols=3, profile=base.profile)
                            if c_grid is not None:
                                condensed_cache[ckey] = (c_grid, base.profile)
                            else:
                                hm_c, wm_c = base.tile_grid.shape
                                new_wm = max(3, wm_c - 1)
                                c_donor, _, c_holes = rasterizer.render_target_bitmap(
                                    cp, target_h=hm_c * 2, target_w=new_wm * 2, modifier=donor_key, ofs_y_1x=base.ofs_y_1x, profile=base.profile
                                )
                                c_prof = base.profile
                                re_grid = solve_tile_glyph(
                                    c_donor, hm=hm_c, wm=new_wm, profile=c_prof, fg_weight=fg_weight, bg_weight=bg_weight,
                                    expected_holes=c_holes if c_prof == "A" else None, max_time_seconds=max_t
                                )
                                if re_grid is None and c_prof == "A":
                                    c_prof = "B"
                                    re_grid = solve_tile_glyph(
                                        c_donor, hm=hm_c, wm=new_wm, profile="B", fg_weight=fg_weight, bg_weight=bg_weight, max_time_seconds=max_t
                                    )
                                condensed_cache[ckey] = (re_grid if re_grid is not None else base.tile_grid, c_prof if re_grid is not None else base.profile)
                        grid, eff_profile = condensed_cache[ckey]
                    else:
                        grid = base.tile_grid

                    bmp = expand_tiles(grid, mode=scale_key)

                    if "bold" in style:
                        max_w = _scale_int(8, scale_key) if base.is_tabular else None
                        bmp = derive_bold(bmp, profile=eff_profile, max_width=max_w)
                    if "italic" in style:
                        bmp = derive_italic(bmp, profile=eff_profile)

                    box_h, box_w = bmp.shape
                    ofs_x = 1 if (base.is_tabular and "bold" not in style) else 0
                    ofs_y = _scale_int(base.ofs_y_1x, scale_key)
                    adv_px = _scale_int(base.advance_px_1x, scale_key) if base.is_tabular else (box_w + _scale_int(2, scale_key))

                    topo = validate_glyph_topology(bmp, profile=eff_profile)
                    total_glyphs += 1
                    if topo["passed"]:
                        passed_glyphs += 1
                    else:
                        strike_failed_cps.add(cp)
                        audit_failures.append(
                            {
                                "symbol": sym_name,
                                "codepoint": f"U+{cp:04X}",
                                "profile": eff_profile,
                                "failures": topo["failures"],
                                "tile_rows": grid_to_symbols(grid),
                            }
                        )
                        if emit_proofs and scale_key == "1x" and style == "normal" and mod == "sans":
                            render_side_by_side_proof(
                                base.donor_bmp,
                                bmp,
                                None,
                                proofs_dir / "failures" / f"{sym_name}_U+{cp:04X}.png",
                                zoom=4,
                            )

                    canon_to_gid[cp] = gid_idx
                    canon_bmps_for_confusable[cp] = bmp
                    emitted_glyphs.append(
                        EmittedGlyph(
                            codepoint=cp,
                            glyph_id=gid_idx,
                            name=f"U+{cp:04X}",
                            advance_px=adv_px,
                            box_w=box_w,
                            box_h=box_h,
                            ofs_x=ofs_x,
                            ofs_y=ofs_y,
                            bitmap=bmp,
                            profile=eff_profile,
                        )
                    )

                conf_violations = validate_anti_confusables(
                    canon_bmps_for_confusable,
                    cfg.anti_confusable_pairs(),
                    min_hamming_px=int(cfg.metrics.get("solver", {}).get("min_anti_confusable_hamming_px", 4)),
                )
                for cv in conf_violations:
                    audit_failures.append({"symbol": sym_name, "type": "ANTI_CONFUSABLE", **cv})

                cp_to_gid: dict[int, int] = {}
                for cp in mod_cps:
                    canon_cp = alias_to_canon.get(cp, cp)
                    if canon_cp in canon_to_gid:
                        cp_to_gid[cp] = canon_to_gid[canon_cp]

                strike = EmittedStrike(
                    symbol_name=sym_name,
                    family=fam_prefix,
                    style=style,
                    size_px=cap_h,
                    line_height=line_h,
                    base_line=base_l,
                    cap_height=cap_h,
                    x_height=x_h,
                    glyphs=emitted_glyphs,
                    codepoint_to_gid=cp_to_gid,
                )
                all_strikes.append(strike)

                emit_lvgl_c_and_h(strike, cfg.repo_root / "build" / "c_arrays" / f"{sym_name}.c")
                export_metrics_csv(strike, cfg.repo_root / "build" / "metrics")
                if emit_proofs:
                    render_contact_sheet_png(
                        strike,
                        strike_failed_cps,
                        proofs_dir / f"proof_sheet_{sym_name}.png",
                        zoom=4,
                    )

    if all_strikes:
        emit_epd_font_test_harness(
            cfg.repo_root / "build" / "c_arrays",
            [
                {
                    "sym_name": s.symbol_name,
                    "family": s.family,
                    "style": s.style,
                    "size_px": s.size_px,
                    "line_height": s.line_height,
                    "glyph_count": len(s.codepoint_to_gid),
                    "is_icon": "icon" in s.family,
                }
                for s in all_strikes
            ],
        )
        export_strike_vault(all_strikes, cfg.repo_root / "build" / "dist" / "humid1_epd_vault.json.gz")

    report = {
        "schema_version": "4.0.0",
        "spec_id": "SPEC-EPD-TILE-001",
        "strikes_compiled": len(all_strikes),
        "total_glyphs_audited": total_glyphs,
        "passed_glyphs": passed_glyphs,
        "failure_count": len(audit_failures),
    }
    build_dir = cfg.repo_root / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    (build_dir / "audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (build_dir / "audit_failures.json").write_text(json.dumps(audit_failures, indent=2), encoding="utf-8")
    return report
