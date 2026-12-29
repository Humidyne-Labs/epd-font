"""Proof sheet and true CP-SAT 200x200 EPD viewport renderer using post-solve registration & kerning."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from epd_v5.align import align_donor_glyph
from epd_v5.config import CANARY_GLYPHS, StyleSpec
from epd_v5.iosevka import StyleBundle
from epd_v5.register import (
    MetricLines,
    RegisteredGlyph,
    calibrate_metric_lines,
    layout_line_positions,
    register_glyph,
)
from epd_v5.sdf_direct import (
    rasterize_hybrid_sdf_cpsat,
    rasterize_raw8x_cpsat,
    rasterize_raw8x_threshold,
    rasterize_sdf_direct,
)
from epd_v5.solver import SolveResult, solve_glyph

EPD_W = 200
EPD_H = 200
EPD_MARGIN = 6

FULL_SHEET_LINES: tuple[str, ...] = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789  0O1lI  5S8BRg  WMWw  AV To LT",
    "!@#$%^&*()-_=+[]{}|;:'\",.<>/?",
    "23.4°C  48.2%RH  12.5µA  10.0kΩ  ±0.5Δ  ×÷≤≥∞•→",
)


def _blit_rgb(
    canvas: Image.Image, bmp: np.ndarray, x0: int, y0: int, ink: tuple[int, int, int]
) -> None:
    h, w = bmp.shape
    px = canvas.load()
    for r in range(h):
        for c in range(w):
            if bmp[r, c] and 0 <= x0 + c < canvas.width and 0 <= y0 + r < canvas.height:
                px[x0 + c, y0 + r] = ink


def _solve_and_register_set(
    bundle: StyleBundle,
    spec: StyleSpec,
    size_px: int,
    chars: set[str],
    *,
    mode: str = "cpsat",
) -> tuple[dict[str, RegisteredGlyph], MetricLines, dict[str, SolveResult]]:
    """Solve (or pure-SDF rasterize) all requested chars + H/x/p, then register on MetricLines."""
    all_chars = sorted(chars | {"H", "x", "p"})
    raw_solved: dict[str, SolveResult] = {}
    for ch in all_chars:
        use_grid_fit = mode not in ("raw8x", "raw8x_cpsat")
        kx = 0
        if mode == "hybrid_23":
            kx = 9 if spec.name == "Bold" else (7 if spec.name == "Italic" else 5)
        donor = align_donor_glyph(
            bundle.path_for(spec.name),
            ch,
            size_px,
            spec,
            grid_fit=use_grid_fit,
            horiz_dilate_8x=kx,
        )
        if mode == "sdf":
            raw_solved[ch] = rasterize_sdf_direct(donor, spec)
        elif mode in ("hybrid", "hybrid_23"):
            raw_solved[ch] = rasterize_hybrid_sdf_cpsat(donor, spec)
        elif mode == "raw8x":
            raw_solved[ch] = rasterize_raw8x_threshold(donor, spec)
        elif mode == "raw8x_cpsat":
            raw_solved[ch] = rasterize_raw8x_cpsat(donor, spec)
        else:
            raw_solved[ch] = solve_glyph(donor, spec)

    metrics = calibrate_metric_lines(raw_solved["H"], raw_solved["x"], raw_solved["p"])
    registered = {
        ch: register_glyph(res, metrics, spec) for ch, res in raw_solved.items()
    }
    return registered, metrics, raw_solved


def render_canary_sheet(
    results: dict[tuple[int, str], list[SolveResult]],
    sizes: list[int],
    styles: tuple[StyleSpec, ...],
    label_ttf: Path,
    out_1x: Path,
) -> None:
    """Render 1x and 4x nearest-neighbor canary comparison PNG (Raw vs epd_v5 CP-SAT)."""
    label_font = ImageFont.truetype(str(label_ttf), size=12)
    cell_w = 28
    label_col_w = 275
    pad_x = 10
    pad_y = 10
    total_w = pad_x * 2 + label_col_w + len(CANARY_GLYPHS) * cell_w

    total_h = pad_y + 24
    for size_px in sizes:
        row_h = max(size_px + 8, 22)
        total_h += 18 + len(styles) * (row_h * 2 + 6) + 10

    img = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    y = pad_y
    draw.text(
        (pad_x, y),
        "epd_v5 (Aligned + Unbiased CP-SAT + Aperture Guard): Raw (top) vs Solved (bottom)",
        font=label_font,
        fill=(0, 0, 0),
    )
    y += 18
    draw.line([(pad_x, y), (total_w - pad_x, y)], fill=(0, 0, 0))
    y += 6

    for size_px in sizes:
        row_h = max(size_px + 8, 22)
        draw.text((pad_x, y), f"=== {size_px} px ===", font=label_font, fill=(0, 0, 0))
        y += 18
        for style in styles:
            trials = results[(size_px, style.name)]
            admitted_cnt = sum(1 for t in trials if t.admitted)
            avg_ms = sum(t.solve_ms for t in trials) / len(trials)
            raw_lbl = f"{style.name:<7} RAW"
            sat_lbl = (
                f"{style.name:<7} V5({style.w_stem_min}x{style.h_bar_min}) "
                f"{admitted_cnt:2d}/{len(trials)} {avg_ms:4.0f}ms"
            )
            sat_color = (0, 120, 0) if admitted_cnt == len(trials) else (200, 0, 0)

            draw.text((pad_x, y + 2), raw_lbl, font=label_font, fill=(90, 90, 90))
            draw.text((pad_x, y + row_h + 2), sat_lbl, font=label_font, fill=sat_color)

            for idx, t in enumerate(trials):
                cx = pad_x + label_col_w + idx * cell_w
                _blit_rgb(img, t.raw_bmp, cx + 2, y + 2, ink=(0, 0, 0))
                ink = (0, 0, 0) if t.admitted else (210, 0, 0)
                _blit_rgb(img, t.bitmap, cx + 2, y + row_h + 2, ink=ink)

            y += row_h * 2 + 6
        y += 10

    out_1x.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_1x, format="PNG")
    out_4x = out_1x.with_name(out_1x.name.replace("_1x.png", "_4x.png"))
    img.resize((img.width * 4, img.height * 4), resample=Image.Resampling.NEAREST).save(
        out_4x, format="PNG"
    )


def render_epd_200x200(
    bundle: StyleBundle,
    styles: tuple[StyleSpec, ...],
    size_px: int,
    out_dir: Path,
    *,
    mode: str = "cpsat",
) -> tuple[Path, Path]:
    """Render true epd_v5 200x200 EPD mockup with post-solve registration & kerning."""
    style_by_name = {s.name: s for s in styles}
    rows: list[tuple[str, str]] = [
        (f"H1OS TELEMETRY {size_px}px", "Bold"),
        ("TEMP 23.4°C ±0.2°C", "Regular"),
        ("HUMID 48.2% Δ-0.4", "Regular"),
        ("LOAD 12.5µA 10kΩ", "Regular"),
        ("ID 0O1lI 8BRg5S", "Regular"),
        ("easmw WMWw 8BRg0", "Regular"),
        ("easmw WMWw 8BRg0", "Bold"),
        ("STATUS: nominal AV", "Italic"),
    ]

    chars_by_style: dict[str, set[str]] = {s.name: set() for s in styles}
    for text, sname in rows:
        chars_by_style[sname].update(ch for ch in text if ch != " ")

    reg_by_style: dict[str, dict[str, RegisteredGlyph]] = {}
    metrics_by_style: dict[str, MetricLines] = {}
    for s in styles:
        reg_map, m_lines, _ = _solve_and_register_set(
            bundle, s, size_px, chars_by_style[s.name], mode=mode
        )
        reg_by_style[s.name] = reg_map
        metrics_by_style[s.name] = m_lines

    img = Image.new("1", (EPD_W, EPD_H), 1)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, EPD_W - 1, EPD_H - 1], outline=0)

    px = img.load()
    space_adv = max(3, round(size_px * 0.38))
    max_line_h = max(m.line_height for m in metrics_by_style.values())
    line_step = max_line_h + 4
    y = EPD_MARGIN + 2

    for idx, (text, sname) in enumerate(rows):
        if y + max_line_h > EPD_H - EPD_MARGIN:
            break
        spec = style_by_name[sname]
        placements, _ = layout_line_positions(text, reg_by_style[sname], spec, space_adv)
        for g, x_pos in placements:
            for r in range(g.box_h):
                for c in range(g.box_w):
                    if g.bitmap[r, c]:
                        tx = EPD_MARGIN + x_pos + c
                        ty = y + g.y_top + r
                        if EPD_MARGIN <= tx < EPD_W - EPD_MARGIN and EPD_MARGIN <= ty < EPD_H - EPD_MARGIN:
                            px[tx, ty] = 0
        y += line_step
        if idx == 0:
            draw.line([(EPD_MARGIN, y - 2), (EPD_W - EPD_MARGIN, y - 2)], fill=0)
            y += 3

    out_dir.mkdir(parents=True, exist_ok=True)
    p1x = out_dir / f"epd_v5_200x200_{size_px:02d}px_1x.png"
    p3x = out_dir / f"epd_v5_200x200_{size_px:02d}px_3x.png"
    img.save(p1x, format="PNG")
    img.resize((EPD_W * 3, EPD_H * 3), resample=Image.Resampling.NEAREST).save(
        p3x, format="PNG"
    )
    return p1x, p3x


def render_full_charset_sheet(
    bundle: StyleBundle,
    styles: tuple[StyleSpec, ...],
    size_px: int,
    out_dir: Path,
    *,
    mode: str = "cpsat",
) -> tuple[Path, Path, dict[str, tuple[int, int]]]:
    """Render full printable ASCII + telemetry sheet using post-solve registration & kerning."""
    label_font = ImageFont.truetype(str(bundle.regular_ttf), size=12)
    space_adv = max(3, round(size_px * 0.38))
    unique_chars = {ch for line in FULL_SHEET_LINES for ch in line if ch != " "}

    reg_by_style: dict[str, dict[str, RegisteredGlyph]] = {}
    metrics_by_style: dict[str, MetricLines] = {}
    stats: dict[str, tuple[int, int]] = {}

    for spec in styles:
        reg_map, m_lines, raw_solved = _solve_and_register_set(
            bundle, spec, size_px, unique_chars, mode=mode
        )
        reg_by_style[spec.name] = reg_map
        metrics_by_style[spec.name] = m_lines
        ok_cnt = sum(1 for ch in unique_chars if raw_solved[ch].admitted)
        stats[spec.name] = (ok_cnt, len(unique_chars))

    pad_x = 12
    pad_y = 12
    max_line_h = max(m.line_height for m in metrics_by_style.values())
    line_step = max_line_h + 6

    mode_labels = {
        "sdf": "Pure SDF (Zero Solver)",
        "hybrid": "Hybrid SDF + Surgical CP-SAT Repair",
        "hybrid_23": "Hybrid 2px/3px Anisotropic SDF + Surgical CP-SAT",
        "raw8x": "Raw 8x Upscale + Threshold (Zero Solver)",
        "raw8x_cpsat": "Raw 8x Threshold + CP-SAT Repair",
        "cpsat": "Pixel-Direct CP-SAT",
    }
    mode_tag = mode_labels.get(mode, mode)
    title = f"epd_v5 Full Charset Sheet - {size_px} px ({mode_tag} + Registered + Kerned)"
    title_bbox = label_font.getbbox(title)
    max_line_w = max(360, title_bbox[2] - title_bbox[0] + 8)

    laid_out: dict[tuple[str, int], list[tuple[RegisteredGlyph, int]]] = {}
    for spec in styles:
        for l_idx, line in enumerate(FULL_SHEET_LINES):
            placements, width = layout_line_positions(
                line, reg_by_style[spec.name], spec, space_adv
            )
            laid_out[(spec.name, l_idx)] = placements
            max_line_w = max(max_line_w, width)

    total_w = pad_x * 2 + max_line_w + 16
    block_h = 18 + len(FULL_SHEET_LINES) * line_step + 14
    total_h = pad_y * 2 + 24 + len(styles) * block_h + 8

    img = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    y = pad_y
    draw.text((pad_x, y), title, font=label_font, fill=(0, 0, 0))
    y += 18
    draw.line([(pad_x, y), (total_w - pad_x, y)], fill=(0, 0, 0))
    y += 8

    for spec in styles:
        ok_cnt, tot_cnt = stats[spec.name]
        hdr_color = (0, 110, 0) if ok_cnt == tot_cnt else (180, 90, 0)
        draw.text(
            (pad_x, y),
            f"{spec.name} ({spec.w_stem_min}x{spec.h_bar_min} tv={spec.tv_penalty}) - {ok_cnt}/{tot_cnt} admitted",
            font=label_font,
            fill=hdr_color,
        )
        y += 18
        for l_idx in range(len(FULL_SHEET_LINES)):
            for g, x_pos in laid_out[(spec.name, l_idx)]:
                ink = (0, 0, 0) if g.admitted else (200, 0, 0)
                _blit_rgb(img, g.bitmap, pad_x + 4 + x_pos, y + g.y_top, ink=ink)
            y += line_step
        y += 14

    out_dir.mkdir(parents=True, exist_ok=True)
    p1x = out_dir / f"sheet_{size_px:02d}px_1x.png"
    p4x = out_dir / f"sheet_{size_px:02d}px_4x.png"
    img.save(p1x, format="PNG")
    img.resize((img.width * 4, img.height * 4), resample=Image.Resampling.NEAREST).save(
        p4x, format="PNG"
    )
    return p1x, p4x, stats
