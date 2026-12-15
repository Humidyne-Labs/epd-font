"""Hybrid SDF + Dual-Bin CP-SAT Compilation & LVGL v9 Emission Pipeline (`epd-font` v4.1.0)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from tools.emit_lvgl import (
    EmittedStrike,
    emit_lvgl_c_and_h,
    export_metrics_csv,
    export_strike_vault,
    strike_glyphs_to_emitted_strike,
)
from tools.fw.epd_font_test_harness import emit_epd_font_test_harness
from tools.fw.humid1_fw_emit import generate_scheme_headers
from tools.fw.humid1_runtime import load_and_validate_hardware_scheme

from runner.binpack_engine import extract_strike_parallel, summarize_strike
from runner.config import TileProjectConfig

SAMPLE_PANGRAM = "0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 23.5°C 48%RH ±0.1Ω"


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

    for idx, g in enumerate(glyphs):
        row = idx // cols
        col = idx % cols
        cx = 8 + col * cell_w
        cy = header_h + row * cell_h
        is_fail = g.codepoint in failed_cps
        border = (220, 30, 30) if is_fail else (210, 210, 210)
        draw.rectangle([cx, cy, cx + cell_w - 2, cy + cell_h - 2], outline=border, width=2 if is_fail else 1)

        if g.box_w > 0 and g.box_h > 0:
            arr = np.asarray(g.bitmap, dtype=bool)
            bx = cx + cell_pad
            by = cy + cell_pad
            for r in range(g.box_h):
                for c in range(g.box_w):
                    if arr[r, c]:
                        px = bx + c * zoom
                        py = by + r * zoom
                        draw.rectangle([px, py, px + zoom - 1, py + zoom - 1], fill=(0, 0, 0))

        draw.text((cx + 3, cy + cell_h - label_h), f"{g.codepoint:04X}", fill=(180, 0, 0) if is_fail else (80, 80, 80))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def _resolve_strike_targets(
    cfg: TileProjectConfig,
    sizes: list[int] | None,
    styles: list[str] | None,
) -> list[tuple[int, str]]:
    """Build ordered list of (cap_px, style) targets to compile."""
    target_sizes = sizes or cfg.cap_heights_px
    targets: list[tuple[int, str]] = []
    if styles is None:
        default_styles = tuple(cfg.styles) if cfg.styles else ("normal", "bold", "italic")
        for sz in target_sizes:
            for st in default_styles:
                targets.append((sz, st))
    else:
        for sz in target_sizes:
            for st in styles:
                targets.append((sz, st))
    return targets


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def run_build(
    cfg: TileProjectConfig,
    sizes: list[int] | None = None,
    styles: list[str] | None = None,
    codepoints: list[int] | None = None,
    emit_proofs: bool = True,
    max_workers: int | None = None,
    out_root: Path | None = None,
) -> dict[str, Any]:
    """Execute the hybrid bin-pack pipeline and emit LVGL v9 C/H files, headers, test app, metrics, vault, and proofs."""
    repo_root = cfg.repo_root
    build_dir = (out_root or (repo_root / "build")).resolve()
    c_dir = build_dir / "c_arrays"
    metrics_dir = build_dir / "metrics"
    proofs_dir = build_dir / "proofs"
    for d in (c_dir, metrics_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    active_cps = codepoints if codepoints is not None else cfg.active_non_icon_codepoints()
    alias_map = cfg.alias_map()
    canonical_cps = sorted({cp for cp in active_cps if cp not in alias_map})
    canonical_chars = [chr(cp) for cp in canonical_cps]
    has_non_ascii = any(cp > 0x7F for cp in canonical_cps)

    targets = _resolve_strike_targets(cfg, sizes, styles)
    strikes: list[EmittedStrike] = []
    strike_reports: list[dict[str, Any]] = []
    fw_entries: list[dict[str, Any]] = []
    total_rodata_bytes = 0
    total_glyphs_audited = 0
    total_failures = 0

    for cap_px, style in targets:
        is_bold = style == "bold"
        is_italic = style == "italic"
        headroom_px = max(3, round(cap_px * 0.25)) if has_non_ascii else 0

        glyphs = extract_strike_parallel(
            repo_root,
            canonical_chars,
            cap_px=cap_px,
            bold=is_bold,
            italic=is_italic,
            headroom_px=headroom_px,
            max_workers=max_workers,
        )
        passed_cnt, non_space_cnt, fail_strs = summarize_strike(glyphs)
        failed_cps = {ord(ch) for ch, g in glyphs.items() if g.audit}
        total_glyphs_audited += non_space_cnt
        total_failures += len(fail_strs)

        sym = f"humid1_font_epd_sans_{style}_{cap_px}"
        emitted = strike_glyphs_to_emitted_strike(
            glyphs,
            symbol_name=sym,
            family="epd_sans",
            style=style,
            cap_px=cap_px,
            headroom_px=headroom_px,
            alias_map=alias_map,
        )
        rodata_bytes = emit_lvgl_c_and_h(emitted, c_dir / f"{sym}.c")
        export_metrics_csv(emitted, metrics_dir)
        total_rodata_bytes += rodata_bytes

        if emit_proofs:
            render_contact_sheet_png(emitted, failed_cps, proofs_dir / f"{sym}_4x.png")

        strikes.append(emitted)
        fw_entries.append(
            {
                "sym_name": sym,
                "family": emitted.family,
                "style": emitted.style,
                "size_px": emitted.size_px,
                "line_height": emitted.line_height,
                "glyph_count": len(emitted.glyphs),
                "rodata_bytes": rodata_bytes,
                "is_icon": False,
                "sample_c_str": "23.5\\xc2\\xb0C 48%RH \\xc2\\xb10.1 0O 1Il|",
            }
        )
        strike_reports.append(
            {
                "symbol": sym,
                "cap_px": cap_px,
                "style": style,
                "headroom_px": headroom_px,
                "canonical_glyphs": len(emitted.glyphs),
                "mapped_codepoints": len(emitted.codepoint_to_gid),
                "passed": passed_cnt,
                "audited": non_space_cnt,
                "failure_count": len(fail_strs),
                "failures": fail_strs,
                "rodata_bytes": rodata_bytes,
            }
        )

    # Emit umbrella firmware headers (humid1_fonts.h, h1os_fonts.h) and on-device LVGL v9 test app
    scheme_path = repo_root / "config" / "h1os_epd_v4.scheme.json"
    scheme_cfg = json.loads(scheme_path.read_text(encoding="utf-8")) if scheme_path.is_file() else {}
    hw_spec = load_and_validate_hardware_scheme(scheme_cfg=scheme_cfg, repo_root=repo_root)
    generate_scheme_headers(c_dir, [s.symbol_name for s in strikes], scheme_cfg)
    emit_epd_font_test_harness(c_dir, fw_entries, scheme_cfg=scheme_cfg, hw_spec=hw_spec)

    vault_path = export_strike_vault(strikes, build_dir / "dist" / "humid1_epd_vault.json.gz")
    icon_meta_path = cfg.write_unified_icon_names(out_path=build_dir / "metadata" / "unified_icon_names.json")

    partition_bytes = int(cfg.project.get("hardware", {}).get("partition_bytes", 3_145_728))
    report: dict[str, Any] = {
        "schema_version": cfg.version,
        "strikes_compiled": len(strikes),
        "total_glyphs_audited": total_glyphs_audited,
        "passed_glyphs": total_glyphs_audited - total_failures,
        "failure_count": total_failures,
        "total_rodata_bytes": total_rodata_bytes,
        "partition_bytes": partition_bytes,
        "flash_budget_ok": total_rodata_bytes <= partition_bytes,
        "vault_path": _rel_posix(vault_path, repo_root),
        "icon_metadata_path": _rel_posix(icon_meta_path, repo_root),
        "strikes": strike_reports,
    }
    (build_dir / "audit_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
