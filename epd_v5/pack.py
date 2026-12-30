"""H1OS v5.0.0 Custom Font Pack Builder (`python -m epd_v5 build-pack`)."""

from __future__ import annotations

__all__ = [
    "KERN_PROBE_PAIRS",
    "STYLE_MAP",
    "FlashBudgetExceededError",
    "IosevkaStrikeSpec",
    "LicenseFileNotFoundError",
    "PackStrikeError",
    "PackStyleError",
    "build_v5_pack",
    "bundle_pack_licenses",
    "compile_iosevka_strike",
]

import hashlib
import json
import shutil
import time
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import numpy as np

from epd_v5.align import AlignOptions, align_donor_glyph
from epd_v5.bitmap_source import (
    CompiledGlyph,
    CompiledStrike,
    IconRasterSpec,
    rasterize_icon_ttf,
    rasterize_terminus_bdf,
)
from epd_v5.config import DEFAULT_STYLES, DEFAULT_TELEMETRY_RANGES, StyleSpec
from epd_v5.export_lvgl import (
    emit_lvgl_strike,
    emit_pack_headers_and_cmake,
    emit_strike_metrics_csv,
)
from epd_v5.iosevka import StyleBundle, load_existing_bundle
from epd_v5.pack_config import (
    IconsManifestConfig,
    PackConfig,
    load_hardware_config,
    load_icons_config,
    load_pack_config,
    resolve_repo_root,
)
from epd_v5.register import (
    RegisteredGlyph,
    calibrate_metric_lines,
    compute_silhouette_kern,
    register_glyph,
)
from epd_v5.sdf_direct import rasterize_hybrid_sdf_cpsat

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

FULL_KX_MAX_SIZE_PX = 14
HALF_KX_MAX_SIZE_PX = 16
SPACE_CODEPOINT = 32

STYLE_MAP: dict[str, StyleSpec] = {
    "normal": DEFAULT_STYLES[0],
    "regular": DEFAULT_STYLES[0],
    "bold": DEFAULT_STYLES[1],
    "italic": DEFAULT_STYLES[2],
}

# Curated kerning probe pairs evaluated via 1-bpp silhouette kerning
KERN_PROBE_PAIRS: tuple[tuple[str, str], ...] = (
    ("A", "V"),
    ("A", "W"),
    ("A", "T"),
    ("A", "Y"),
    ("A", "v"),
    ("A", "w"),
    ("A", "y"),
    ("F", "A"),
    ("F", "."),
    ("F", ","),
    ("L", "T"),
    ("L", "V"),
    ("L", "W"),
    ("L", "Y"),
    ("P", "A"),
    ("P", "."),
    ("P", ","),
    ("T", "A"),
    ("T", "a"),
    ("T", "e"),
    ("T", "o"),
    ("T", "r"),
    ("T", "u"),
    ("T", "w"),
    ("T", "y"),
    ("T", "."),
    ("T", ","),
    ("V", "A"),
    ("V", "a"),
    ("V", "e"),
    ("V", "o"),
    ("V", "."),
    ("V", ","),
    ("W", "A"),
    ("W", "a"),
    ("W", "e"),
    ("W", "o"),
    ("W", "."),
    ("W", ","),
    ("Y", "A"),
    ("Y", "a"),
    ("Y", "e"),
    ("Y", "o"),
    ("Y", "."),
    ("Y", ","),
    ("r", "."),
    ("r", ","),
    ("7", "."),
    ("7", ","),
    ("1", "1"),
    ("°", "C"),
    ("°", "F"),
)


class PackStyleError(KeyError):
    """Raised when a required style or registered glyph lookup fails during pack compilation."""

    @classmethod
    def missing_kx(cls, style_name: str) -> PackStyleError:
        """Build an error when anisotropic_kx_8x has no entry for a style."""
        return cls(f"Missing anisotropic_kx_8x entry for style {style_name!r}")

    @classmethod
    def missing_glyph(cls, codepoint: int, ch: str, symbol_name: str) -> PackStyleError:
        """Build an error when a required codepoint is missing from registered glyphs."""
        return cls(
            f"Registered glyph missing for U+{codepoint:04X} ({ch!r}) in {symbol_name}"
        )


class LicenseFileNotFoundError(FileNotFoundError):
    """Raised when a required third-party or project license file is missing."""

    def __init__(self, component: str, path: Path) -> None:
        """Initialize the error with the component label and missing license path."""
        super().__init__(f"Required license file missing for {component}: {path}")


class PackStrikeError(ValueError):
    """Raised when a configured strike entry has missing metadata or an unsupported source."""

    @classmethod
    def missing_field(cls, field: str, kind: str, symbol_name: str) -> PackStrikeError:
        """Build an error when a strike config entry omits a required field."""
        return cls(f"Missing {field} for {kind} strike {symbol_name!r}")

    @classmethod
    def unsupported_source(cls, source: str) -> PackStrikeError:
        """Build an error when a strike declares an unrecognized source type."""
        return cls(f"Unsupported strike source: {source!r}")


class FlashBudgetExceededError(RuntimeError):
    """Raised when compiled font pack .rodata exceeds the hardware flash budget."""

    def __init__(self, total_rodata: int, flash_budget: int, pct_budget: float) -> None:
        """Initialize the error with actual bytes, budget ceiling, and utilization percent."""
        super().__init__(
            f"Flash budget exceeded: {total_rodata} B > {flash_budget} B ({pct_budget:.2f}%)"
        )


@dataclass(frozen=True, slots=True)
class IosevkaStrikeSpec:
    """Identity and size metadata for one Iosevka strike compilation."""

    symbol_name: str
    family: str
    style_key: str
    size_px: int


def _expand_telemetry_codepoints() -> list[int]:
    cps: list[int] = []
    for lo, hi in DEFAULT_TELEMETRY_RANGES:
        cps.extend(range(lo, hi + 1))
    return sorted(set(cps))


def _anisotropic_kx_for_size(
    style_name: str, size_px: int, base_kx: dict[str, int]
) -> int:
    """Apply 8x 1D horizontal dilation at 14-16 px to guarantee 2px Normal / 3px Bold stems."""
    if style_name not in base_kx:
        raise PackStyleError.missing_kx(style_name)
    if size_px <= FULL_KX_MAX_SIZE_PX:
        return base_kx[style_name]
    if size_px <= HALF_KX_MAX_SIZE_PX:
        return max(0, base_kx[style_name] // 2)
    return 0


def _compute_strike_kerns(
    registered: dict[str, RegisteredGlyph], target_gap_px: int
) -> tuple[tuple[int, int, int], ...]:
    kern_pairs: list[tuple[int, int, int]] = []
    for l_ch, r_ch in KERN_PROBE_PAIRS:
        left_glyph = registered.get(l_ch)
        right_glyph = registered.get(r_ch)
        if left_glyph is None or right_glyph is None:
            continue
        k_px = compute_silhouette_kern(left_glyph, right_glyph, target_gap_px)
        if k_px != 0:
            kern_pairs.append((ord(l_ch), ord(r_ch), k_px))
    return tuple(kern_pairs)


def compile_iosevka_strike(
    bundle: StyleBundle,
    strike_spec: IosevkaStrikeSpec,
    codepoints: list[int],
    *,
    base_kx: dict[str, int],
) -> tuple[CompiledStrike, int, int]:
    """Compile one EPDSans strike via Hybrid 2px/3px Anisotropic SDF + Surgical CP-SAT."""
    spec = STYLE_MAP[strike_spec.style_key.lower()]
    kx = _anisotropic_kx_for_size(spec.name, strike_spec.size_px, base_kx)
    ttf_path = bundle.path_for(spec.name)
    align_opts = AlignOptions(horiz_dilate_8x=kx)

    chars = [chr(cp) for cp in codepoints if cp != SPACE_CODEPOINT]
    all_chars = sorted(set(chars) | {"H", "x", "p"})
    raw_solved = {
        ch: rasterize_hybrid_sdf_cpsat(
            align_donor_glyph(
                ttf_path, ch, strike_spec.size_px, style=spec, options=align_opts
            ),
            spec,
        )
        for ch in all_chars
    }
    metrics = calibrate_metric_lines(raw_solved["H"], raw_solved["x"], raw_solved["p"])
    registered = {
        ch: register_glyph(res, metrics, spec) for ch, res in raw_solved.items()
    }

    compiled_glyphs: list[CompiledGlyph] = [
        CompiledGlyph(
            codepoint=SPACE_CODEPOINT,
            name="space",
            advance_px=max(3, round(strike_spec.size_px * 0.38)),
            box_w=0,
            box_h=0,
            ofs_x=0,
            ofs_y=0,
            bitmap=np.zeros((0, 0), dtype=np.uint8),
        )
    ]
    for cp in sorted(set(codepoints)):
        if cp == SPACE_CODEPOINT:
            continue
        ch = chr(cp)
        if ch not in registered:
            raise PackStyleError.missing_glyph(cp, ch, strike_spec.symbol_name)
        rg = registered[ch]
        compiled_glyphs.append(
            CompiledGlyph(
                codepoint=cp,
                name=f"U+{cp:04X}",
                advance_px=rg.advance_px,
                box_w=rg.box_w,
                box_h=rg.box_h,
                ofs_x=0,
                ofs_y=metrics.y_baseline - (rg.y_top + rg.box_h - 1),
                bitmap=rg.bitmap,
            )
        )

    # Compute exact zero-clipping LVGL line_height and base_line from rasterized glyph bounds
    ink_glyphs = [g for g in compiled_glyphs if g.box_h > 0]
    exact_base_line = max(
        max(0, metrics.y_desc_bot - metrics.y_baseline),
        max((-g.ofs_y for g in ink_glyphs), default=0),
    )
    exact_ascent = max(
        metrics.y_baseline - metrics.y_cap_top + 1,
        max((g.ofs_y + g.box_h for g in ink_glyphs), default=1),
    )

    strike = CompiledStrike(
        symbol_name=strike_spec.symbol_name,
        family=strike_spec.family,
        style=strike_spec.style_key,
        size_px=strike_spec.size_px,
        line_height=exact_ascent + exact_base_line,
        base_line=exact_base_line,
        cap_height=max(1, metrics.y_baseline - metrics.y_cap_top + 1),
        x_height=max(1, metrics.y_baseline - metrics.y_x_top + 1),
        glyphs=tuple(compiled_glyphs),
        kern_pairs=_compute_strike_kerns(registered, spec.target_gap_px),
        is_icon=False,
    )
    return strike, sum(1 for ch in chars if raw_solved[ch].admitted), len(chars)


def _collect_required_licenses(
    pack_cfg: PackConfig, icons_cfg: IconsManifestConfig
) -> list[tuple[str, str, str]]:
    required: list[tuple[str, str, str]] = [
        ("epd-font (project)", "MIT", pack_cfg.project_license_file),
        (
            f"EPDSans ({pack_cfg.iosevka_master.plan_name})",
            pack_cfg.iosevka_master.spdx_license,
            pack_cfg.iosevka_master.license_file,
        ),
    ]
    required.extend(
        (f"{item.family} ({item.style})", item.spdx_license, item.license_file)
        for item in pack_cfg.strikes
        if item.license_file is not None and item.spdx_license is not None
    )
    required.extend(
        (suite.id, suite.spdx_license, suite.license_file) for suite in icons_cfg.suites
    )
    return required


def bundle_pack_licenses(
    repo_root: Path,
    pack_cfg: PackConfig,
    icons_cfg: IconsManifestConfig,
    *,
    dist_dir: Path,
) -> tuple[list[dict[str, str]], Path]:
    """Validate and copy all active font & project licenses into dist/licenses/ + NOTICE.txt."""
    lic_dir = dist_dir / "licenses"
    lic_dir.mkdir(parents=True, exist_ok=True)

    seen_src: set[str] = set()
    records: list[dict[str, str]] = []
    notice_lines = [
        f"THIRD-PARTY FONT & ICON LICENSES — {pack_cfg.pack_id}",
        f"SPDX-License-Identifier: {pack_cfg.spdx_license}",
        "=" * 76,
        "",
    ]
    for component, spdx, rel_path in _collect_required_licenses(pack_cfg, icons_cfg):
        src = repo_root / rel_path
        if not src.is_file():
            raise LicenseFileNotFoundError(component, src)
        dst_name = "LICENSE-epd-font.txt" if src.name == "LICENSE" else src.name
        if rel_path not in seen_src:
            shutil.copy2(src, lic_dir / dst_name)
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
        notice_lines.append(
            f"- {component:<28} | {spdx:<10} | licenses/{dst_name} (sha256:{sha256[:12]})"
        )

    notice_lines.append("")
    notice_path = dist_dir / "NOTICE.txt"
    notice_path.write_text("\n".join(notice_lines), encoding="utf-8")
    return records, notice_path


def _compile_configured_strikes(
    pack_cfg: PackConfig,
    icons_cfg: IconsManifestConfig,
    bundle: StyleBundle,
    *,
    telemetry_cps: list[int],
    root: Path,
) -> list[tuple[CompiledStrike, int, int]]:
    compiled_items: list[tuple[CompiledStrike, int, int]] = []
    prefix = pack_cfg.output.symbol_prefix
    for item in pack_cfg.strikes:
        for size_px in item.sizes:
            sym = f"{prefix}{item.family}_{item.style}_{size_px}"
            if item.source == "iosevka":
                strike, adm, tot = compile_iosevka_strike(
                    bundle,
                    IosevkaStrikeSpec(sym, item.family, item.style, size_px),
                    telemetry_cps,
                    base_kx=pack_cfg.anisotropic_kx_8x,
                )
            elif item.source == "bdf":
                if item.bdf_path is None:
                    raise PackStrikeError.missing_field("bdf_path", "BDF", sym)
                strike = rasterize_terminus_bdf(
                    root / item.bdf_path, sym, size_px, codepoints=telemetry_cps
                )
                adm, tot = len(strike.glyphs), len(strike.glyphs)
            elif item.source == "icons":
                if item.suite_id is None:
                    raise PackStrikeError.missing_field("suite_id", "icons", sym)
                suite = icons_cfg.suite_by_id(item.suite_id)
                strike = rasterize_icon_ttf(
                    root / suite.font_path,
                    IconRasterSpec(sym, item.family, item.style, size_px),
                    suite.glyphs,
                )
                adm, tot = len(strike.glyphs), len(suite.glyphs)
            else:
                raise PackStrikeError.unsupported_source(item.source)
            compiled_items.append((strike, adm, tot))
    return compiled_items


def _wire_fallback_chains(
    compiled_items: list[tuple[CompiledStrike, int, int]],
) -> list[tuple[CompiledStrike, int, int]]:
    """Wire LVGL .fallback chains: Text -> FA7 Solid (nearest size) -> Lucide Regular (nearest size)."""
    fa7_by_size = {
        s.size_px: s.symbol_name for s, _, _ in compiled_items if s.family == "icon_fa7"
    }
    lucide_by_size = {
        s.size_px: s.symbol_name
        for s, _, _ in compiled_items
        if s.family == "icon_lucide"
    }

    def _nearest(size_map: dict[int, str], target_px: int) -> str | None:
        if not size_map:
            return None
        return size_map[min(size_map.keys(), key=lambda s: (abs(s - target_px), s))]

    wired: list[tuple[CompiledStrike, int, int]] = []
    for strike, adm, tot in compiled_items:
        fb_sym: str | None = None
        if not strike.is_icon:
            fb_sym = _nearest(fa7_by_size, strike.size_px) or _nearest(
                lucide_by_size, strike.size_px
            )
        elif strike.family == "icon_fa7":
            fb_sym = _nearest(lucide_by_size, strike.size_px)
        if fb_sym and fb_sym != strike.symbol_name:
            strike = replace(strike, fallback_symbol=fb_sym)
        wired.append((strike, adm, tot))
    return wired


def _emit_all_strikes(
    wired_items: list[tuple[CompiledStrike, int, int]],
    src_dir: Path,
    inc_dir: Path,
    *,
    on_strike_emitted: Callable[[dict[str, Any]], None] | None,
) -> tuple[list[CompiledStrike], list[dict[str, Any]], int]:
    strikes: list[CompiledStrike] = []
    manifest_entries: list[dict[str, Any]] = []
    total_rodata = 0
    metrics_dir = src_dir.parent / "metrics"
    for strike, adm, tot in wired_items:
        _, _, rodata_bytes = emit_lvgl_strike(strike, src_dir, inc_dir)
        emit_strike_metrics_csv(strike, metrics_dir)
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
        if on_strike_emitted is not None:
            on_strike_emitted(entry)
    return strikes, manifest_entries, total_rodata


def build_v5_pack(
    config_path: Path,
    ttf_dir: Path,
    out_dir: Path | None = None,
    *,
    repo_root: Path | None = None,
    on_strike_emitted: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Build the complete H1OS v5.0.0 LVGL font pack from config/epd_font_v5.json."""
    t0 = time.perf_counter()
    root = (
        repo_root.resolve() if repo_root is not None else resolve_repo_root(config_path)
    )
    pack_cfg = load_pack_config(config_path)
    hw_cfg = load_hardware_config(root / pack_cfg.hardware_config)
    icons_cfg = load_icons_config(root / pack_cfg.icons_config)

    dist_dir = out_dir or (root / pack_cfg.output.dist_dir)
    flash_budget = hw_cfg.flash_budget_bytes

    bundle = load_existing_bundle(ttf_dir)
    compiled_items = _compile_configured_strikes(
        pack_cfg,
        icons_cfg,
        bundle,
        telemetry_cps=_expand_telemetry_codepoints(),
        root=root,
    )
    wired_items = _wire_fallback_chains(compiled_items)
    strikes, manifest_entries, total_rodata = _emit_all_strikes(
        wired_items,
        dist_dir / "src",
        dist_dir / "include",
        on_strike_emitted=on_strike_emitted,
    )

    primary_h, compat_h, cmake_path = emit_pack_headers_and_cmake(
        strikes, pack_cfg, icons_cfg, dist_dir=dist_dir
    )
    license_records, notice_path = bundle_pack_licenses(
        root, pack_cfg, icons_cfg, dist_dir=dist_dir
    )

    pct_budget = (total_rodata / float(flash_budget)) * 100.0
    manifest = {
        "schema_version": pack_cfg.schema_version,
        "pack_id": pack_cfg.pack_id,
        "spdx_license": pack_cfg.spdx_license,
        "hw_id": hw_cfg.hw_id,
        "flash_budget_bytes": flash_budget,
        "total_rodata_bytes": total_rodata,
        "flash_utilization_pct": round(pct_budget, 2),
        "within_budget": total_rodata <= flash_budget,
        "build_seconds": round(time.perf_counter() - t0, 2),
        "headers": [primary_h.name, compat_h.name],
        "cmake": cmake_path.name,
        "notice": notice_path.name,
        "licenses": license_records,
        "strikes": manifest_entries,
    }
    (dist_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    if total_rodata > flash_budget:
        raise FlashBudgetExceededError(total_rodata, flash_budget, pct_budget)
    return manifest
