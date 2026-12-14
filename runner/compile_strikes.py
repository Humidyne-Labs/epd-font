"""Orchestrate Stage 2 & Stage 3 Strike Compilation directly from UFO 3 masters."""

from __future__ import annotations

import concurrent.futures
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pathops
import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.varLib.models import VariationModel, normalizeLocation

from runner.config import ProjectConfig
from runner.grid_snap import compute_pixel_vertical_metrics
from runner.hint_raster import CompiledStrike, RasterizedGlyph
from runner.preconditioner import ExplicitQuadToCubicPen
from runner.quantizer import (
    StyleProfile,
    extract_reference_invariants,
    precondition_glyph_stage1,
    solve_epd_glyph,
)
from runner.serializers import (
    export_afm,
    export_bdf,
    export_csv_metrics,
    export_lvgl_c_file,
    export_master_headers,
    export_strike_vault,
    render_text_bitmap,
    write_pbm_p1,
    write_pbm_p4,
)
from runner.ufo_utils import build_unicode_index

_SANS_AXES: dict[str, tuple[float, float, float]] = {
    "wght": (400.0, 400.0, 900.0),
    "wdth": (75.0, 100.0, 100.0),
    "opsz": (12.0, 14.0, 40.0),
    "XTRA": (468.0, 468.0, 560.0),
    "YOPQ": (55.0, 79.0, 130.0),
    "XOPQ": (60.0, 96.0, 175.0),
}

_SANS_CORNERS: tuple[tuple[str, dict[str, float]], ...] = (
    ("Default", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("Bold", {"wght": 900.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("Cond", {"wght": 400.0, "wdth": 75.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("CondBold", {"wght": 900.0, "wdth": 75.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("Opsz12", {"wght": 400.0, "wdth": 100.0, "opsz": 12.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("Opsz40", {"wght": 400.0, "wdth": 100.0, "opsz": 40.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("XTRA560", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 560.0, "YOPQ": 79.0, "XOPQ": 96.0}),
    ("YOPQ55", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 55.0, "XOPQ": 96.0}),
    ("YOPQ130", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 130.0, "XOPQ": 96.0}),
    ("XOPQ60", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 60.0}),
    ("XOPQ175", {"wght": 400.0, "wdth": 100.0, "opsz": 14.0, "XTRA": 468.0, "YOPQ": 79.0, "XOPQ": 175.0}),
)

_MONO_AXES: dict[str, tuple[float, float, float]] = {
    "wght": (300.0, 300.0, 1000.0),
}

_MONO_CORNERS: tuple[tuple[str, dict[str, float]], ...] = (
    ("A", {"wght": 300.0}),
    ("B", {"wght": 800.0}),
    ("C", {"wght": 1000.0}),
)

_UFO_MASTER_CACHE: dict[tuple[str, str], tuple[list[ufoLib2.Font], VariationModel, dict[str, tuple[float, float, float]]]] = {}


def _symbol_key(modifier: str, style: str) -> str:
    prefix = "Symbols-Mono" if modifier == "mono" else "Symbols"
    s_map = {"normal": "Regular", "bold": "Bold", "italic": "Italic", "bold-italic": "BoldItalic"}
    return f"{prefix}-{s_map[style]}"


def _glyph_to_pathops(ufo: ufoLib2.Font, glyph_name: str) -> pathops.Path:
    rec_pen = DecomposingRecordingPen(ufo)
    ufo[glyph_name].draw(rec_pen)
    sk = pathops.Path()
    qu2cu = ExplicitQuadToCubicPen(sk.getPen(), max_err=0.5)
    rec_pen.replay(qu2cu)
    unioned = pathops.op(sk, pathops.Path(), pathops.PathOp.UNION)
    unioned.simplify(fix_winding=True)
    return unioned


def _trim_padded_bitmap(
    padded_bmp: np.ndarray,
    min_x_px: int,
    min_y_px: int,
    pad_px: int = 1,
) -> tuple[np.ndarray, int, int, int, int]:
    """Trim 1-px padded bitmap to tight active bounding box -> (bmp, box_w, box_h, ofs_x, ofs_y)."""
    ys, xs = np.nonzero(padded_bmp > 0)
    if ys.size == 0:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0, 0, 0
    r_min, r_max = int(np.min(ys)), int(np.max(ys))
    c_min, c_max = int(np.min(xs)), int(np.max(xs))
    tight = padded_bmp[r_min : r_max + 1, c_min : c_max + 1].astype(np.uint8)
    inner_h = padded_bmp.shape[0] - 2 * pad_px
    max_y_px = min_y_px + inner_h
    box_w = c_max - c_min + 1
    box_h = r_max - r_min + 1
    ofs_x = min_x_px + (c_min - pad_px)
    ofs_y = max_y_px - (r_max - pad_px + 1)
    return tight, box_w, box_h, ofs_x, ofs_y


def _expand_phase_compensated_kerning(
    ufo: ufoLib2.Font,
    glyph_by_name: dict[str, RasterizedGlyph],
    delta_x_by_name: dict[str, float],
    ppem: int,
    upm: int = 1000,
) -> list[tuple[int, int, int, int, int]]:
    """Expand UFO kerning.plist + groups.plist into phase-compensated LVGL kern pairs."""
    if not ufo.kerning:
        return []
    groups = ufo.groups
    pairs_map: dict[tuple[int, int], tuple[int, int, int, int, int]] = {}

    for (l_key, r_key), val_upm in ufo.kerning.items():
        if abs(float(val_upm)) < 1.0:
            continue
        l_names = groups.get(l_key, [l_key])
        r_names = groups.get(r_key, [r_key])
        for ln in l_names:
            lg = glyph_by_name.get(ln)
            if lg is None:
                continue
            dx1 = delta_x_by_name.get(ln, 0.0)
            for rn in r_names:
                rg = glyph_by_name.get(rn)
                if rg is None:
                    continue
                dx2 = delta_x_by_name.get(rn, 0.0)
                k_px = round(float(val_upm) * float(ppem) / float(upm) + dx2 - dx1)
                if k_px != 0:
                    pairs_map[(lg.glyph_id, rg.glyph_id)] = (
                        lg.glyph_id,
                        rg.glyph_id,
                        lg.codepoint,
                        rg.codepoint,
                        k_px,
                    )
    return sorted(pairs_map.values(), key=lambda x: (x[0], x[1]))


def _get_master_bundle(
    repo_root: Path,
    modifier: str,
    style: str,
) -> tuple[list[ufoLib2.Font], VariationModel, dict[str, tuple[float, float, float]]]:
    """Load and cache UFO masters and VariationModel per worker process."""
    is_mono = modifier == "mono"
    is_italic = "italic" in style
    family_key = "mono" if is_mono else "sans"
    slant_key = "Italic" if is_italic else "Upright"
    cache_key = (family_key, slant_key)
    cached = _UFO_MASTER_CACHE.get(cache_key)
    if cached is not None:
        return cached

    if is_mono:
        axes_def = _MONO_AXES
        corners = _MONO_CORNERS
        m_dir = repo_root / "masters" / "mono"
        ufos = [ufoLib2.Font.open(m_dir / f"EPDMono-{slant_key}-{tag}.ufo") for tag, _ in corners]
    else:
        axes_def = _SANS_AXES
        corners = _SANS_CORNERS
        m_dir = repo_root / "masters" / "sans"
        ufos = [ufoLib2.Font.open(m_dir / f"EPDSans-{slant_key}-{tag}.ufo") for tag, _ in corners]

    norm_locs = [normalizeLocation(loc, axes_def) for _, loc in corners]
    model = VariationModel(norm_locs, axisOrder=list(axes_def.keys()))
    bundle = (ufos, model, axes_def)
    _UFO_MASTER_CACHE[cache_key] = bundle
    return bundle


def _instantiate_ufo_from_masters(
    repo_root: Path,
    modifier: str,
    style: str,
    axes: dict[str, float],
    codepoints: list[int],
) -> ufoLib2.Font:
    """Interpolate a pure cubic UFO 3 instance directly from masters/{sans,mono}/*.ufo."""
    ufos, model, axes_def = _get_master_bundle(repo_root, modifier, style)
    default_ufo = ufos[0]
    raw_loc = {
        tag: float(axes.get(tag, default_val))
        for tag, (_mn, default_val, _mx) in axes_def.items()
    }
    norm_loc = normalizeLocation(raw_loc, axes_def)
    is_mono = modifier == "mono"
    ital_ang = -10.0 if ("italic" in style and not is_mono) else (-15.0 if "italic" in style else 0.0)

    inst = ufoLib2.Font()
    inst.info.familyName = f"EPD {modifier.capitalize()}"
    inst.info.styleName = style
    inst.info.unitsPerEm = 1000
    inst.info.ascender = 780
    inst.info.descender = -220
    inst.info.capHeight = 711
    inst.info.xHeight = 528
    inst.info.italicAngle = ital_ang
    inst.groups = {k: list(v) for k, v in default_ufo.groups.items()}
    inst.kerning = dict(default_ufo.kerning)

    default_idx = build_unicode_index(default_ufo)
    latin_cps = sorted({cp for cp in codepoints if cp <= 0x00FF and cp in default_idx})
    glyph_order: list[str] = []

    for cp in latin_cps:
        gname = default_idx[cp]
        g_def = default_ufo[gname]
        g_out = inst.newGlyph(gname)
        g_out.unicodes = [cp]
        if is_mono:
            g_out.width = 600
        else:
            widths = [float(u[gname].width or 0.0) for u in ufos]
            g_out.width = max(0, round(float(model.interpolateFromMasters(norm_loc, widths))))

        # Copy contour topology from default master and interpolate points in-place
        for c_idx, cnt_def in enumerate(g_def.contours):
            pts_out = []
            for p_idx, pt_def in enumerate(cnt_def.points):
                xs = [float(u[gname].contours[c_idx].points[p_idx].x) for u in ufos]
                ys = [float(u[gname].contours[c_idx].points[p_idx].y) for u in ufos]
                ix = float(model.interpolateFromMasters(norm_loc, xs))
                iy = float(model.interpolateFromMasters(norm_loc, ys))
                pts_out.append(
                    ufoLib2.objects.Point(
                        x=ix,
                        y=iy,
                        type=pt_def.type,
                        smooth=pt_def.smooth,
                        name=pt_def.name,
                    )
                )
            g_out.contours.append(ufoLib2.objects.Contour(points=pts_out))
        glyph_order.append(gname)

    inst.lib["public.glyphOrder"] = glyph_order
    return inst


def _build_single_strike_task(task: dict[str, Any]) -> CompiledStrike:
    repo_root = Path(task["repo_root"])
    ppem = int(task["ppem"])
    modifier = str(task["modifier"])
    style = str(task["style"])
    axes = dict(task["axes"])
    mono_adv_px = int(task["mono_adv_px"])
    codepoints = list(task["codepoints"])
    dpi = float(task["dpi"])
    specimens = dict(task["specimens"])
    pbm_per_glyph = bool(task["pbm_per_glyph"])
    threshold_t = int(task.get("threshold_t", 128))
    max_solver_time = float(task.get("max_solver_time", 30.0))
    phase_steps = int(task.get("phase_steps", 32))
    ref_ppem = int(task.get("ref_ppem", 64))
    ds_path = repo_root / "designspaces" / f"epd_{ppem}px.designspace"

    base_ufo = _instantiate_ufo_from_masters(
        repo_root=repo_root,
        modifier=modifier,
        style=style,
        axes=axes,
        codepoints=codepoints,
    )

    sym_path = repo_root / "masters" / "symbols" / f"{_symbol_key(modifier, style)}.ufo"
    sym_ufo = ufoLib2.Font.open(sym_path)

    base_idx = build_unicode_index(base_ufo)
    sym_idx = build_unicode_index(sym_ufo)

    if "italic" in style:
        profile = StyleProfile.ITALIC
    elif modifier == "mono":
        profile = StyleProfile.MONO
    else:
        profile = StyleProfile.UPRIGHT

    is_bold = "bold" in style
    x_height_px = max(4, round(ppem * 0.528))
    ascent_px, descent_px, _, _ = compute_pixel_vertical_metrics(ppem)
    line_height = ascent_px + descent_px
    base_line = descent_px

    glyphs: list[RasterizedGlyph] = []
    expected_holes: dict[int, int] = {}
    glyph_by_name: dict[str, RasterizedGlyph] = {}
    delta_x_by_name: dict[str, float] = {}
    glyph_audits: list[dict[str, Any]] = []

    gid = 1
    for cp in sorted(set(codepoints)):
        if cp <= 0x00FF and cp in base_idx:
            src_ufo, gname = base_ufo, base_idx[cp]
        elif cp in sym_idx:
            src_ufo, gname = sym_ufo, sym_idx[cp]
        elif cp in base_idx:
            src_ufo, gname = base_ufo, base_idx[cp]
        else:
            continue

        sk_path = _glyph_to_pathops(src_ufo, gname)
        adv_upm = float(src_ufo[gname].width or 0)
        adv_px = mono_adv_px if modifier == "mono" else max(0, round(adv_upm * float(ppem) / 1000.0))

        if sk_path.bounds is None:
            rg = RasterizedGlyph(
                codepoint=cp,
                glyph_id=gid,
                name=gname,
                adv_w_fp4=adv_px * 16,
                advance_px=adv_px,
                box_w=0,
                box_h=0,
                ofs_x=0,
                ofs_y=0,
                bitmap=np.zeros((0, 0), dtype=np.uint8),
            )
            glyphs.append(rg)
            glyph_by_name[gname] = rg
            expected_holes[cp] = 0
            gid += 1
            continue

        invariants = extract_reference_invariants(sk_path, upm=1000, ref_ppem=ref_ppem)
        expected_holes[cp] = invariants.num_counters

        field, is_msdf, dx_shift, min_x_px, min_y_px = precondition_glyph_stage1(
            sk_path,
            invariants=invariants,
            profile=profile,
            ppem=ppem,
            upm=1000,
            is_bold=is_bold,
            mono_adv_px=mono_adv_px if modifier == "mono" else None,
            phase_steps=phase_steps,
        )
        delta_x_by_name[gname] = dx_shift

        padded_bmp, g_audit = solve_epd_glyph(
            field,
            invariants=invariants,
            profile=profile,
            target_ppem=ppem,
            x_height_px=x_height_px,
            is_bold=is_bold,
            is_msdf=is_msdf,
            threshold_t=threshold_t,
            max_time_seconds=max_solver_time,
            delta_x_shift=dx_shift,
            glyph_name=gname,
        )
        glyph_audits.append(asdict(g_audit))

        tight_bmp, box_w, box_h, ofs_x, ofs_y = _trim_padded_bitmap(padded_bmp, min_x_px, min_y_px, pad_px=1)
        if box_h > 0:
            if ofs_y + box_h > ascent_px:
                ofs_y = ascent_px - box_h
            ofs_y = max(ofs_y, -descent_px)

        rg = RasterizedGlyph(
            codepoint=cp,
            glyph_id=gid,
            name=gname,
            adv_w_fp4=adv_px * 16,
            advance_px=adv_px,
            box_w=box_w,
            box_h=box_h,
            ofs_x=ofs_x,
            ofs_y=ofs_y,
            bitmap=tight_bmp,
        )
        glyphs.append(rg)
        glyph_by_name[gname] = rg
        gid += 1

    kern_pairs = _expand_phase_compensated_kerning(base_ufo, glyph_by_name, delta_x_by_name, ppem=ppem, upm=1000)

    sym_name = f"humid1_font_epd_{modifier}_{style}_{ppem}"
    strike = CompiledStrike(
        ppem=ppem,
        modifier=modifier,
        style=style,
        symbol_name=sym_name,
        ttf_path=ds_path,
        font_ascent=ascent_px,
        font_descent=descent_px,
        line_height=line_height,
        base_line=base_line,
        glyphs=glyphs,
        kern_pairs=kern_pairs,
        fallback_symbol=f"humid1_icon_fa7_solid_{ppem}",
        expected_holes=expected_holes,
    )

    export_bdf(strike, repo_root / "build" / "bdf" / f"{strike.symbol_name}.bdf", dpi=dpi)
    export_afm(strike, repo_root / "build" / "bdf" / f"{strike.symbol_name}.afm")
    export_lvgl_c_file(strike, repo_root / "build" / "c_arrays" / f"{strike.symbol_name}.c")
    export_csv_metrics(strike, repo_root / "build" / "metrics")

    meta_dir = repo_root / "build" / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / f"quantizer_audit_{sym_name}.json").write_text(
        json.dumps({"symbol": sym_name, "ppem": ppem, "glyphs": glyph_audits}, indent=2),
        encoding="utf-8",
    )

    pbm_dir = repo_root / "build" / "pbm" / f"{ppem}px" / f"{modifier}_{style}"
    for key, text in (("latin", specimens["latin"]), ("greek", specimens["greek"]), ("telemetry", specimens["telemetry"])):
        bmp = render_text_bitmap(strike, text)
        write_pbm_p1(bmp, pbm_dir / f"{key}_p1.pbm")
        write_pbm_p4(bmp, pbm_dir / f"{key}_p4.pbm")

    if pbm_per_glyph:
        g_dir = pbm_dir / "glyphs"
        for g in strike.glyphs:
            write_pbm_p1(g.bitmap, g_dir / f"U+{g.codepoint:04X}_p1.pbm")
            write_pbm_p4(g.bitmap, g_dir / f"U+{g.codepoint:04X}_p4.pbm")

    return strike


def run_build(
    cfg: ProjectConfig,
    ppems: list[int] | None = None,
    modifiers: list[str] | None = None,
    styles: list[str] | None = None,
    pbm_per_glyph: bool = False,
    save_snapped_ufo: bool = False,
    jobs: int = 4,
    threshold_t: int | None = None,
    max_solver_time: float | None = None,
) -> list[CompiledStrike]:
    """Compile, precondition, and quantize all requested strikes directly from UFO 3 masters."""
    _ = save_snapped_ufo
    target_ppems = ppems or cfg.ppem_range
    codepoints = cfg.mandatory_codepoints()
    q_cfg = cfg.project.get("quantizer", {})
    eff_t = int(threshold_t if threshold_t is not None else q_cfg.get("threshold_t", 128))
    eff_max_time = float(max_solver_time if max_solver_time is not None else min(float(q_cfg.get("max_time_seconds", 30.0)), 2.0))
    phase_steps = int(q_cfg.get("phase_steps", 32))
    ref_ppem = int(q_cfg.get("ref_ppem", 64))
    dpi = float(cfg.project.get("hardware", {}).get("dpi", 188.15))
    specimens = cfg.proofs["specimens"]

    tasks: list[dict[str, Any]] = []
    for p in target_ppems:
        sz_cfg = cfg.sizes[p]
        mono_adv = int(sz_cfg["mono_advance_px"])
        for inst_cfg in sz_cfg["instances"].values():
            mod = str(inst_cfg["modifier"])
            sty = str(inst_cfg["style"])
            if modifiers and mod not in modifiers:
                continue
            if styles and sty not in styles:
                continue
            tasks.append({
                "repo_root": str(cfg.repo_root),
                "ppem": p,
                "modifier": mod,
                "style": sty,
                "axes": dict(inst_cfg["axes"]),
                "mono_adv_px": mono_adv,
                "codepoints": codepoints,
                "dpi": dpi,
                "specimens": specimens,
                "pbm_per_glyph": pbm_per_glyph,
                "threshold_t": eff_t,
                "max_solver_time": eff_max_time,
                "phase_steps": phase_steps,
                "ref_ppem": ref_ppem,
            })

    print(f"[*] Quantizing {len(tasks)} strikes across {len(target_ppems)} PPEM(s) with {max(1, jobs)} worker(s)...")
    strikes: list[CompiledStrike] = []
    if jobs <= 1 or len(tasks) <= 2:
        strikes = [_build_single_strike_task(t) for t in tasks]
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as pool:
            strikes = list(pool.map(_build_single_strike_task, tasks))

    from runner.terminus_icons import build_icon_strikes, build_terminus_strikes

    if modifiers is None or "terminus" in modifiers:
        term_ppems = cfg.terminus_ppem_range if (ppems is None or ppems == cfg.ppem_range) else target_ppems
        strikes.extend(build_terminus_strikes(cfg, term_ppems))
    if modifiers is None or any(m.startswith("icon_") for m in modifiers):
        strikes.extend(build_icon_strikes(cfg, target_ppems))

    export_master_headers(strikes, cfg.repo_root / "build" / "c_arrays")
    export_strike_vault(strikes, cfg.repo_root / "build" / "dist" / "humid1_epd_vault.json.gz")
    print(f"[+] Built {len(strikes)} strikes -> build/{{bdf,pbm,c_arrays,metrics,dist}}")
    return strikes
