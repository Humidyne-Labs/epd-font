"""H1OS v5.0.0 Custom Font Pack Builder (`python -m epd_v5 build-pack`)."""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from epd_v5.align import align_donor_glyph
from epd_v5.bitmap_source import (
    CompiledGlyph,
    CompiledStrike,
    rasterize_icon_ttf,
    rasterize_terminus_bdf,
)
from epd_v5.config import DEFAULT_STYLES, DEFAULT_TELEMETRY_RANGES, StyleSpec
from epd_v5.export_lvgl import emit_lvgl_strike, emit_pack_headers_and_cmake
from epd_v5.iosevka import StyleBundle, load_existing_bundle
from epd_v5.register import (
    calibrate_metric_lines,
    compute_silhouette_kern,
    register_glyph,
)
from epd_v5.sdf_direct import rasterize_hybrid_sdf_cpsat

STYLE_MAP: dict[str, StyleSpec] = {
    "normal": DEFAULT_STYLES[0],
    "regular": DEFAULT_STYLES[0],
    "bold": DEFAULT_STYLES[1],
    "italic": DEFAULT_STYLES[2],
}

# Curated kerning probe pairs evaluated via 1-bpp silhouette kerning
KERN_PROBE_PAIRS: tuple[tuple[str, str], ...] = (
    ("A", "V"), ("A", "W"), ("A", "T"), ("A", "Y"), ("A", "v"), ("A", "w"), ("A", "y"),
    ("F", "A"), ("F", "."), ("F", ","), ("L", "T"), ("L", "V"), ("L", "W"), ("L", "Y"),
    ("P", "A"), ("P", "."), ("P", ","), ("T", "A"), ("T", "a"), ("T", "e"), ("T", "o"),
    ("T", "r"), ("T", "u"), ("T", "w"), ("T", "y"), ("T", "."), ("T", ","),
    ("V", "A"), ("V", "a"), ("V", "e"), ("V", "o"), ("V", "."), ("V", ","),
    ("W", "A"), ("W", "a"), ("W", "e"), ("W", "o"), ("W", "."), ("W", ","),
    ("Y", "A"), ("Y", "a"), ("Y", "e"), ("Y", "o"), ("Y", "."), ("Y", ","),
    ("r", "."), ("r", ","), ("7", "."), ("7", ","), ("1", "1"), ("°", "C"), ("°", "F"),
)


def _expand_telemetry_codepoints() -> list[int]:
    cps: list[int] = []
    for lo, hi in DEFAULT_TELEMETRY_RANGES:
        cps.extend(range(lo, hi + 1))
    return sorted(set(cps))


def _anisotropic_kx_for_size(style_name: str, size_px: int, base_kx: dict[str, int]) -> int:
    """Apply 8x 1D horizontal dilation at 14-16 px to guarantee 2px Normal / 3px Bold stems."""
    if size_px <= 14:
        return int(base_kx.get(style_name, 0))
    if size_px <= 16:
        return max(0, int(base_kx.get(style_name, 0)) // 2)
    return 0


def compile_iosevka_strike(
    bundle: StyleBundle,
    symbol_name: str,
    family: str,
    style_key: str,
    size_px: int,
    codepoints: list[int],
    base_kx: dict[str, int],
) -> tuple[CompiledStrike, int, int]:
    """Compile one EPDSans strike via Hybrid 2px/3px Anisotropic SDF + Surgical CP-SAT."""
    spec = STYLE_MAP[style_key.lower()]
    kx = _anisotropic_kx_for_size(spec.name, size_px, base_kx)
    ttf_path = bundle.path_for(spec.name)

    chars = [chr(cp) for cp in codepoints if cp != 32]
    all_chars = sorted(set(chars) | {"H", "x", "p"})

    raw_solved = {}
    for ch in all_chars:
        donor = align_donor_glyph(ttf_path, ch, size_px, spec, horiz_dilate_8x=kx)
        raw_solved[ch] = rasterize_hybrid_sdf_cpsat(donor, spec)

    metrics = calibrate_metric_lines(raw_solved["H"], raw_solved["x"], raw_solved["p"])
    registered = {ch: register_glyph(res, metrics, spec) for ch, res in raw_solved.items()}

    admitted = sum(1 for ch in chars if raw_solved[ch].admitted)
    total = len(chars)

    space_adv = max(3, round(size_px * 0.38))
    base_line = max(0, metrics.y_desc_bot - metrics.y_baseline)
    cap_height = max(1, metrics.y_baseline - metrics.y_cap_top + 1)
    x_height = max(1, metrics.y_baseline - metrics.y_x_top + 1)

    compiled_glyphs: list[CompiledGlyph] = [
        CompiledGlyph(
            codepoint=32,
            name="space",
            advance_px=space_adv,
            box_w=0,
            box_h=0,
            ofs_x=0,
            ofs_y=0,
            bitmap=np.zeros((0, 0), dtype=np.uint8),
        )
    ]

    for cp in sorted(set(codepoints)):
        if cp == 32:
            continue
        ch = chr(cp)
        rg = registered.get(ch)
        if rg is None:
            continue
        # LVGL ofs_y = pixels from baseline UP to bottom of glyph box
        ofs_y = metrics.y_baseline - (rg.y_top + rg.box_h - 1)
        compiled_glyphs.append(
            CompiledGlyph(
                codepoint=cp,
                name=f"U+{cp:04X}",
                advance_px=rg.advance_px,
                box_w=rg.box_w,
                box_h=rg.box_h,
                ofs_x=0,
                ofs_y=ofs_y,
                bitmap=rg.bitmap,
            )
        )

    # Compute 1-bpp silhouette kerning pairs
    kern_pairs: list[tuple[int, int, int]] = []
    for l_ch, r_ch in KERN_PROBE_PAIRS:
        lg = registered.get(l_ch)
        rg = registered.get(r_ch)
        if lg is None or rg is None:
            continue
        k_px = compute_silhouette_kern(lg, rg, spec.target_gap_px)
        if k_px != 0:
            kern_pairs.append((ord(l_ch), ord(r_ch), k_px))

    strike = CompiledStrike(
        symbol_name=symbol_name,
        family=family,
        style=style_key,
        size_px=size_px,
        line_height=metrics.line_height,
        base_line=base_line,
        cap_height=cap_height,
        x_height=x_height,
        glyphs=tuple(compiled_glyphs),
        kern_pairs=tuple(kern_pairs),
        is_icon=False,
    )
    return strike, admitted, total


def bundle_pack_licenses(
    repo_root: Path,
    pack_cfg: dict[str, Any],
    icons_cfg: dict[str, Any],
    dist_dir: Path,
) -> tuple[list[dict[str, str]], Path]:
    """Validate and copy all active font & project licenses into dist/licenses/ + NOTICE.txt."""
    lic_dir = dist_dir / "licenses"
    lic_dir.mkdir(parents=True, exist_ok=True)

    required: list[tuple[str, str, str]] = []
    proj_lic = str(pack_cfg.get("project_license_file", "LICENSE"))
    required.append(("epd-font (project)", "MIT", proj_lic))

    iosevka_cfg = pack_cfg.get("iosevka_master", {})
    if "license_file" in iosevka_cfg:
        required.append(
            (
                f"EPDSans ({iosevka_cfg.get('plan_name', 'Iosevka')})",
                str(iosevka_cfg.get("spdx_license", "OFL-1.1")),
                str(iosevka_cfg["license_file"]),
            )
        )

    for item in pack_cfg.get("strikes", []):
        if "license_file" in item:
            required.append(
                (
                    f"{item['family']} ({item['style']})",
                    str(item.get("spdx_license", "OFL-1.1")),
                    str(item["license_file"]),
                )
            )

    for suite in icons_cfg.get("suites", []):
        if "license_file" in suite:
            required.append(
                (
                    str(suite["id"]),
                    str(suite.get("spdx_license", "UNKNOWN")),
                    str(suite["license_file"]),
                )
            )

    seen_src: set[str] = set()
    records: list[dict[str, str]] = []
    notice_lines = [
        f"THIRD-PARTY FONT & ICON LICENSES — {pack_cfg.get('pack_id', 'h1os_epd_v5')}",
        f"SPDX-License-Identifier: {pack_cfg.get('spdx_license', 'MIT')}",
        "=" * 76,
        "",
    ]
    for component, spdx, rel_path in required:
        src = repo_root / rel_path
        if not src.is_file():
            raise FileNotFoundError(f"Required license file missing for {component}: {src}")
        dst_name = "LICENSE-epd-font.txt" if src.name == "LICENSE" else src.name
        dst = lic_dir / dst_name
        if rel_path not in seen_src:
            shutil.copy2(src, dst)
            seen_src.add(rel_path)
        sha256 = hashlib.sha256(src.read_bytes()).hexdigest()
        records.append(
            {
                "component": component,
                "spdx": spdx,
                "source_file": rel_path,
                "dist_file": f"licenses/{dst_name}",
                "sha256": sha256,
            }
        )
        notice_lines.append(f"- {component:<28} | {spdx:<10} | licenses/{dst_name} (sha256:{sha256[:12]})")

    notice_lines.append("")
    notice_path = dist_dir / "NOTICE.txt"
    notice_path.write_text("\n".join(notice_lines), encoding="utf-8")
    return records, notice_path


def build_v5_pack(
    config_path: Path,
    ttf_dir: Path,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Build the complete H1OS v5.0.0 LVGL font pack from config/epd_font_v5.json."""
    t0 = time.perf_counter()
    repo_root = Path.cwd()
    pack_cfg = json.loads(config_path.read_text(encoding="utf-8"))
    hw_cfg = json.loads((repo_root / pack_cfg["hardware_config"]).read_text(encoding="utf-8"))
    icons_cfg = json.loads((repo_root / pack_cfg["icons_config"]).read_text(encoding="utf-8"))

    dist_dir = out_dir or (repo_root / pack_cfg["output"]["dist_dir"])
    src_dir = dist_dir / "src"
    inc_dir = dist_dir / "include"

    prefix = str(pack_cfg["output"]["symbol_prefix"])
    base_kx = dict(pack_cfg.get("anisotropic_kx_8x", {}))
    flash_budget = int(hw_cfg["flash_budget_bytes"])

    bundle = load_existing_bundle(ttf_dir)
    telemetry_cps = _expand_telemetry_codepoints()
    icon_suites = {s["id"]: s for s in icons_cfg.get("suites", [])}

    strikes: list[CompiledStrike] = []
    manifest_entries: list[dict[str, Any]] = []
    compiled_items: list[tuple[CompiledStrike, int, int]] = []

    for item in pack_cfg["strikes"]:
        src_kind = str(item["source"])
        family = str(item["family"])
        style = str(item["style"])
        for size_px in item["sizes"]:
            sym = f"{prefix}{family}_{style}_{int(size_px)}"
            if src_kind == "iosevka":
                strike, adm, tot = compile_iosevka_strike(
                    bundle, sym, family, style, int(size_px), telemetry_cps, base_kx
                )
            elif src_kind == "bdf":
                bdf_path = repo_root / str(item["bdf_path"])
                strike = rasterize_terminus_bdf(bdf_path, sym, int(size_px), telemetry_cps)
                adm, tot = len(strike.glyphs), len(strike.glyphs)
            elif src_kind == "icons":
                suite = icon_suites[str(item["suite_id"])]
                font_path = repo_root / str(suite["font_path"])
                strike = rasterize_icon_ttf(
                    font_path, sym, family, style, int(size_px), list(suite["glyphs"])
                )
                adm, tot = len(strike.glyphs), len(suite["glyphs"])
            else:
                raise ValueError(f"Unsupported strike source: {src_kind!r}")
            compiled_items.append((strike, adm, tot))

    # Wire native LVGL .fallback chains: Text -> FA7 Solid (nearest size) -> Lucide Regular (nearest size)
    fa7_by_size = {
        s.size_px: s.symbol_name
        for s, _, _ in compiled_items
        if s.family == "icon_fa7"
    }
    lucide_by_size = {
        s.size_px: s.symbol_name
        for s, _, _ in compiled_items
        if s.family == "icon_lucide"
    }

    def _nearest_sym(size_map: dict[int, str], target_px: int) -> str | None:
        if not size_map:
            return None
        nearest = min(size_map.keys(), key=lambda s: (abs(s - target_px), s))
        return size_map[nearest]

    total_rodata = 0
    for strike, adm, tot in compiled_items:
        fb_sym: str | None = None
        if not strike.is_icon:
            fb_sym = _nearest_sym(fa7_by_size, strike.size_px) or _nearest_sym(
                lucide_by_size, strike.size_px
            )
        elif strike.family == "icon_fa7":
            fb_sym = _nearest_sym(lucide_by_size, strike.size_px)
        if fb_sym and fb_sym != strike.symbol_name:
            strike = replace(strike, fallback_symbol=fb_sym)

        _, _, rodata_bytes = emit_lvgl_strike(strike, src_dir, inc_dir)
        total_rodata += rodata_bytes
        strikes.append(strike)
        entry = {
            "symbol": strike.symbol_name,
            "family": strike.family,
            "style": strike.style,
            "size_px": strike.size_px,
            "glyphs": len(strike.glyphs),
            "admitted": adm,
            "total": tot,
            "kern_pairs": len(strike.kern_pairs),
            "line_height": strike.line_height,
            "base_line": strike.base_line,
            "fallback": strike.fallback_symbol,
            "rodata_bytes": rodata_bytes,
        }
        manifest_entries.append(entry)
        fb_tag = f"-> {strike.fallback_symbol}" if strike.fallback_symbol else ""
        print(
            f"  {strike.symbol_name:<36} | {adm:3d}/{tot:<3d} | {len(strike.glyphs):3d} glyphs | "
            f"kern={len(strike.kern_pairs):2d} | {rodata_bytes:6d} B {fb_tag}",
            flush=True,
        )

    primary_h, compat_h, cmake_path = emit_pack_headers_and_cmake(
        strikes, pack_cfg, icons_cfg, dist_dir
    )
    license_records, notice_path = bundle_pack_licenses(repo_root, pack_cfg, icons_cfg, dist_dir)

    elapsed_s = time.perf_counter() - t0
    pct_budget = (total_rodata / float(flash_budget)) * 100.0
    manifest = {
        "schema_version": "5.0.0",
        "pack_id": pack_cfg["pack_id"],
        "spdx_license": pack_cfg.get("spdx_license", "MIT"),
        "hw_id": hw_cfg["hw_id"],
        "flash_budget_bytes": flash_budget,
        "total_rodata_bytes": total_rodata,
        "flash_utilization_pct": round(pct_budget, 2),
        "within_budget": total_rodata <= flash_budget,
        "build_seconds": round(elapsed_s, 2),
        "headers": [primary_h.name, compat_h.name],
        "cmake": cmake_path.name,
        "notice": notice_path.name,
        "licenses": license_records,
        "strikes": manifest_entries,
    }
    (dist_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if total_rodata > flash_budget:
        raise RuntimeError(
            f"Flash budget exceeded: {total_rodata} B > {flash_budget} B ({pct_budget:.2f}%)"
        )
    return manifest
