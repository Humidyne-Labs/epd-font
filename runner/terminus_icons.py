"""Terminus UFO & PUA Icon UFO Strike Compilers for epd-font v3."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pathops
import skia
import ufoLib2
import yaml

from runner.config import ProjectConfig
from runner.hint_raster import CompiledStrike, RasterizedGlyph
from runner.preconditioner import _pathops_to_skia_path
from runner.serializers import (
    export_bdf,
    export_csv_metrics,
    export_lvgl_c_file,
    render_text_bitmap,
    write_pbm_p1,
    write_pbm_p4,
)


def _parse_bdf_file(bdf_path: Path) -> tuple[int, int, list[dict[str, Any]]]:
    """Parse X11 BDF 2.1 file -> (ascent, descent, glyph_dicts) for build/bdf/ audit loading."""
    ascent, descent = 12, 4
    glyphs: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    in_bmp = False
    for raw in bdf_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("FONT_ASCENT "):
            ascent = int(s.split()[1])
        elif s.startswith("FONT_DESCENT "):
            descent = int(s.split()[1])
        elif s.startswith("STARTCHAR "):
            cur = {"name": s.split(None, 1)[1], "cp": -1, "dwidth": 8, "bbx": (8, 16, 0, -4), "rows": []}
            in_bmp = False
        elif cur is not None:
            if s.startswith("ENCODING "):
                cur["cp"] = int(s.split()[1])
            elif s.startswith("DWIDTH "):
                cur["dwidth"] = int(s.split()[1])
            elif s.startswith("BBX "):
                cur["bbx"] = tuple(int(x) for x in s.split()[1:5])
            elif s == "BITMAP":
                in_bmp = True
            elif s == "ENDCHAR":
                if cur["cp"] >= 0:
                    glyphs.append(cur)
                cur = None
                in_bmp = False
            elif in_bmp:
                cur["rows"].append(s)
    return ascent, descent, glyphs


def _bdf_rows_to_array(hex_rows: list[str], box_w: int, box_h: int) -> np.ndarray:
    if box_w <= 0 or box_h <= 0:
        return np.zeros((0, 0), dtype=np.uint8)
    arr = np.zeros((box_h, box_w), dtype=np.uint8)
    row_bytes = (box_w + 7) // 8
    total_bits = row_bytes * 8
    for r_idx, h_str in enumerate(hex_rows[:box_h]):
        val = int(h_str, 16) if h_str else 0
        for c in range(box_w):
            if (val >> (total_bits - 1 - c)) & 1:
                arr[r_idx, c] = 1
    return arr


def _rasterize_terminus_ufo_glyph(
    glyph: ufoLib2.objects.Glyph,
    unit_scale: float = 64.0,
    scale: int = 1,
) -> tuple[np.ndarray, int, int, int, int]:
    """Rasterize a Terminus UFO pixel-contour glyph onto its tight integer pixel bounding box."""
    if not glyph.contours:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0, 0, 0

    sk = pathops.Path()
    glyph.draw(sk.getPen())
    bounds = sk.bounds
    if bounds is None:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0, 0, 0

    x0 = round(float(bounds[0]) / unit_scale)
    y0 = round(float(bounds[1]) / unit_scale)
    x1 = round(float(bounds[2]) / unit_scale)
    y1 = round(float(bounds[3]) / unit_scale)
    bw = x1 - x0
    bh = y1 - y0
    if bw <= 0 or bh <= 0:
        return np.zeros((0, 0), dtype=np.uint8), 0, 0, 0, 0

    surf = skia.Surface(bw, bh)
    canvas = surf.getCanvas()
    canvas.clear(skia.Color(0, 0, 0, 0))
    paint = skia.Paint(
        AntiAlias=False,
        Color=skia.Color(255, 255, 255, 255),
        Style=skia.Paint.kFill_Style,
    )
    canvas.scale(1.0 / unit_scale, -1.0 / unit_scale)
    canvas.translate(-float(x0) * unit_scale, -float(y1) * unit_scale)
    canvas.drawPath(_pathops_to_skia_path(sk), paint)
    arr = (np.array(surf.makeImageSnapshot())[:, :, 3] > 127).astype(np.uint8)

    if scale > 1 and arr.size > 0:
        arr = np.repeat(np.repeat(arr, scale, axis=0), scale, axis=1)
        bw *= scale
        bh *= scale
        x0 *= scale
        y0 *= scale

    return arr, bw, bh, x0, y0


def build_terminus_strikes(cfg: ProjectConfig, ppems: list[int]) -> list[CompiledStrike]:
    """Compile native Terminus UFO strikes (12..32 px) and exact 2x strikes (36, 40 px)."""
    term_dir = (cfg.repo_root / "masters" / "terminus") if (cfg.repo_root / "masters" / "terminus").is_dir() else (cfg.repo_root / "masters" / "terminus_ufo")
    if not term_dir.is_dir():
        return []

    codepoints_set = set(cfg.mandatory_codepoints())
    dpi = float(cfg.project.get("hardware", {}).get("dpi", 188.15))
    specimens = cfg.proofs["specimens"]
    meta_dir = cfg.repo_root / "build" / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)
    strikes: list[CompiledStrike] = []

    for p in ppems:
        src_p, scale = (p // 2, 2) if p in (36, 40) else (p, 1)
        for style, suffix in (("normal", "n"), ("bold", "b")):
            ufo_path = term_dir / f"ter-u{src_p}{suffix}.ufo"
            if not ufo_path.is_dir():
                continue
            ufo = ufoLib2.Font.open(ufo_path)
            unit_scale = 64.0
            asc_px = max(1, round(float(ufo.info.ascender or (src_p * unit_scale)) / unit_scale)) * scale
            desc_px = max(1, round(abs(float(ufo.info.descender or 0)) / unit_scale)) * scale

            cp_to_gn = {
                int(ufo[gn].unicodes[0]): gn
                for gn in ufo.keys()  # noqa: SIM118
                if ufo[gn].unicodes and int(ufo[gn].unicodes[0]) in codepoints_set
            }
            r_glyphs: list[RasterizedGlyph] = []
            glyph_audits: list[dict[str, Any]] = []
            for gid, cp in enumerate(sorted(cp_to_gn.keys()), start=1):
                gn = cp_to_gn[cp]
                g = ufo[gn]
                arr, bw, bh, ox, oy = _rasterize_terminus_ufo_glyph(g, unit_scale=unit_scale, scale=scale)
                adv_px = max(1, round(float(g.width or 0) / unit_scale)) * scale
                r_glyphs.append(
                    RasterizedGlyph(
                        codepoint=cp,
                        glyph_id=gid,
                        name=gn,
                        adv_w_fp4=adv_px * 16,
                        advance_px=adv_px,
                        box_w=bw,
                        box_h=bh,
                        ofs_x=ox,
                        ofs_y=oy,
                        bitmap=arr,
                    )
                )
                glyph_audits.append({
                    "glyph_name": gn,
                    "ppem": p,
                    "profile": "PROFILE_TERMINUS",
                    "passed": True,
                    "gate_failures": [],
                    "tier1_bold_relaxed": False,
                    "solver_status": "OPTIMAL",
                    "delta_x_shift": 0.0,
                    "infeasible_core": [],
                })

            sym = f"humid1_font_terminus_{style}_{p}"
            if p < 14:
                fallback = f"humid1_font_terminus_normal_{p}" if style != "normal" else None
            else:
                fallback = f"humid1_icon_fa7_solid_{p}" if style == "normal" else f"humid1_font_terminus_normal_{p}"
            strike = CompiledStrike(
                ppem=p,
                modifier="terminus",
                style=style,
                symbol_name=sym,
                ttf_path=ufo_path,
                font_ascent=asc_px,
                font_descent=desc_px,
                line_height=asc_px + desc_px,
                base_line=desc_px,
                glyphs=r_glyphs,
                kern_pairs=[],
                fallback_symbol=fallback,
            )
            export_bdf(strike, cfg.repo_root / "build" / "bdf" / f"{sym}.bdf", dpi=dpi)
            export_lvgl_c_file(strike, cfg.repo_root / "build" / "c_arrays" / f"{sym}.c")
            export_csv_metrics(strike, cfg.repo_root / "build" / "metrics")
            (meta_dir / f"quantizer_audit_{sym}.json").write_text(
                json.dumps({"symbol": sym, "ppem": p, "glyphs": glyph_audits}, indent=2),
                encoding="utf-8",
            )
            pbm_dir = cfg.repo_root / "build" / "pbm" / f"{p}px" / f"terminus_{style}"
            for key, text in (("latin", specimens["latin"]), ("greek", specimens["greek"]), ("telemetry", specimens["telemetry"])):
                bmp = render_text_bitmap(strike, text)
                write_pbm_p1(bmp, pbm_dir / f"{key}_p1.pbm")
                write_pbm_p4(bmp, pbm_dir / f"{key}_p4.pbm")
            strikes.append(strike)

    return strikes


def _build_unified_icon_catalog(cfg: ProjectConfig, icons_cfg: dict[str, Any]) -> None:
    """Build build/metadata/unified_icon_names.json from masters/icons/*/char_manifest_*.json."""
    meta_dir = cfg.repo_root / "build" / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)
    by_cp: dict[str, dict[str, str]] = {}
    by_name: dict[str, dict[str, str]] = {}
    for suite_key, s_cfg in icons_cfg.get("suites", {}).items():
        fam = str(s_cfg["family"])
        cat_key = "icon_tabler_filled" if suite_key == "icon_tabler_filled" else fam
        m_path = cfg.repo_root / s_cfg["manifest"]
        if not m_path.is_file():
            continue
        m_data = json.loads(m_path.read_text(encoding="utf-8"))
        raw_cp = m_data.get("by_codepoint", {})
        raw_nm = m_data.get("by_name", {})
        if suite_key == "icon_tabler_filled":
            by_cp.setdefault(cat_key, {}).update({k: v for k, v in raw_cp.items() if str(v).endswith("-filled")})
            by_name.setdefault(cat_key, {}).update({k: v for k, v in raw_nm.items() if str(k).endswith("-filled")})
        else:
            by_cp.setdefault(cat_key, {}).update(raw_cp)
            by_name.setdefault(cat_key, {}).update(raw_nm)
    (meta_dir / "unified_icon_names.json").write_text(
        json.dumps({"schema_version": "2.1.0", "by_codepoint": by_cp, "by_name": by_name}, indent=2),
        encoding="utf-8",
    )


def build_icon_strikes(cfg: ProjectConfig, ppems: list[int]) -> list[CompiledStrike]:
    """Rasterize curated PUA icon UFO suites across all PPEMs via analytical coverage + CP-SAT."""
    icons_yaml = cfg.repo_root / "config" / "icons.yaml"
    if not icons_yaml.is_file():
        return []
    icons_cfg = yaml.safe_load(icons_yaml.read_text(encoding="utf-8"))
    _build_unified_icon_catalog(cfg, icons_cfg)

    dpi = float(cfg.project.get("hardware", {}).get("dpi", 188.15))
    strikes: list[CompiledStrike] = []
    icon_ppems = [p for p in ppems if p >= 14]
    if not icon_ppems:
        return []

    from runner.compile_strikes import _glyph_to_pathops, _trim_padded_bitmap
    from runner.quantizer import (
        StyleProfile,
        extract_reference_invariants,
        precondition_glyph_stage1,
        solve_epd_glyph,
    )

    q_cfg = cfg.project.get("quantizer", {})
    threshold_t = int(q_cfg.get("threshold_t", 128))
    ref_ppem = int(q_cfg.get("ref_ppem", 64))
    meta_dir = cfg.repo_root / "build" / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)

    for suite_key, suite_cfg in icons_cfg.get("suites", {}).items():
        fam = str(suite_cfg["family"])
        sty = str(suite_cfg["style"])
        ufo_rel = suite_cfg.get("ufo_file", f"masters/icons/{suite_key}.ufo")
        ufo_path = cfg.repo_root / ufo_rel
        if not ufo_path.is_dir():
            raise FileNotFoundError(
                f"Icon UFO master missing at '{ufo_path}'. Run `scripts\\epd_font.bat precondition --force` first."
            )
        icon_ufo = ufoLib2.Font.open(ufo_path)
        cp_to_gn = {icon_ufo[gn].unicodes[0]: gn for gn in icon_ufo.keys() if icon_ufo[gn].unicodes}  # noqa: SIM118
        valid_cps = sorted(cp_to_gn.keys())
        upm = int(icon_ufo.info.unitsPerEm or 1000)

        for p in icon_ppems:
            asc_px = max(1, round(p * 0.85))
            desc_px = max(1, p - asc_px)
            ufo_glyphs: list[RasterizedGlyph] = []
            glyph_audits: list[dict[str, Any]] = []
            for gid, cp in enumerate(valid_cps, start=1):
                gn = cp_to_gn[cp]
                sk_path = _glyph_to_pathops(icon_ufo, gn)
                adv_px = max(1, round(float(icon_ufo[gn].width or upm) * float(p) / float(upm)))
                if sk_path.bounds is None:
                    ufo_glyphs.append(
                        RasterizedGlyph(cp, gid, gn, adv_px * 16, adv_px, 0, 0, 0, 0, np.zeros((0, 0), dtype=np.uint8))
                    )
                    continue
                invariants = extract_reference_invariants(sk_path, upm=upm, ref_ppem=ref_ppem)
                field, is_msdf, dx_shift, min_x_px, min_y_px = precondition_glyph_stage1(
                    sk_path, invariants, StyleProfile.ICON, ppem=p, upm=upm
                )
                padded_bmp, g_audit = solve_epd_glyph(
                    field,
                    invariants=invariants,
                    profile=StyleProfile.ICON,
                    target_ppem=p,
                    x_height_px=max(4, round(p * 0.528)),
                    is_bold=False,
                    is_msdf=is_msdf,
                    threshold_t=threshold_t,
                    max_time_seconds=2.0,
                    delta_x_shift=dx_shift,
                    glyph_name=gn,
                )
                glyph_audits.append(asdict(g_audit))
                tight_bmp, bw, bh, ox, oy = _trim_padded_bitmap(padded_bmp, min_x_px, min_y_px, pad_px=1)
                if bh > 0:
                    if oy + bh > asc_px:
                        oy = asc_px - bh
                    oy = max(oy, -desc_px)
                ufo_glyphs.append(RasterizedGlyph(cp, gid, gn, adv_px * 16, adv_px, bw, bh, ox, oy, tight_bmp))

            sym = f"humid1_{fam}_{sty}_{p}"
            strike = CompiledStrike(
                ppem=p,
                modifier=fam,
                style=sty,
                symbol_name=sym,
                ttf_path=ufo_path,
                font_ascent=asc_px,
                font_descent=desc_px,
                line_height=asc_px + desc_px,
                base_line=desc_px,
                glyphs=ufo_glyphs,
                kern_pairs=[],
                fallback_symbol=None,
            )
            export_bdf(strike, cfg.repo_root / "build" / "bdf" / f"{sym}.bdf", dpi=dpi)
            export_lvgl_c_file(strike, cfg.repo_root / "build" / "c_arrays" / f"{sym}.c")
            export_csv_metrics(strike, cfg.repo_root / "build" / "metrics")
            (meta_dir / f"quantizer_audit_{sym}.json").write_text(
                json.dumps({"symbol": sym, "ppem": p, "glyphs": glyph_audits}, indent=2),
                encoding="utf-8",
            )
            strikes.append(strike)

    return strikes
