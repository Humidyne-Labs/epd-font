"""Stage 4: 2-stage parametric Iosevka canary sweep with disk caching and Top-5 visual ranking."""

from __future__ import annotations

__all__ = [
    "SweepEntry",
    "evaluate_candidate",
    "render_top5_contact_sheet",
    "run_two_stage_sweep",
]

import csv
import shutil
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw, ImageFont

from epd_v5.align import align_donor_glyph
from epd_v5.bitmap_ops import blit_bitmap_rgb
from epd_v5.config import (
    CANARY_GLYPHS,
    DEFAULT_STYLES,
    IosevkaPlanSpec,
    ranges_for_chars,
)
from epd_v5.iosevka import StyleBundle, build_in_place, load_existing_bundle
from epd_v5.register import (
    calibrate_metric_lines,
    layout_line_positions,
    register_glyph,
)
from epd_v5.solver import SolveResult, solve_glyph
from epd_v5.topology import verify_bold_ink_ratio

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@dataclass(frozen=True, slots=True)
class SweepEntry:
    """Evaluated Iosevka candidate from the 2-stage canary sweep."""

    stage: str
    label: str
    plan: IosevkaPlanSpec
    param_hash: str
    ttf_dir: Path
    admitted: int
    total: int
    zero_cut_rate: float
    min_counter_area: int
    avg_phase_sharpness: float
    bold_ink_ratio: float
    bold_ratio_ok: bool
    score: float


BUNDLE_STYLE_COUNT = 3


def _build_or_load_cached(
    iosevka_repo: Path,
    cache_root: Path,
    plan: IosevkaPlanSpec,
    *,
    ranges: tuple[tuple[int, int], ...],
    j_cmd: int,
) -> StyleBundle:
    """Build subsetted Iosevka TTFs in-place or load from param_hash cache."""
    phash = plan.param_hash(ranges)
    cache_dir = cache_root / phash[:12]
    if cache_dir.is_dir() and len(list(cache_dir.glob("*.ttf"))) >= BUNDLE_STYLE_COUNT:
        return load_existing_bundle(cache_dir)

    bundle = build_in_place(iosevka_repo, plan, ranges=ranges, j_cmd=j_cmd)
    cache_dir.mkdir(parents=True, exist_ok=True)
    for src in (bundle.regular_ttf, bundle.bold_ttf, bundle.italic_ttf):
        shutil.copy2(src, cache_dir / src.name)
    return load_existing_bundle(cache_dir)


def evaluate_candidate(
    stage: str,
    label: str,
    plan: IosevkaPlanSpec,
    *,
    bundle: StyleBundle,
    size_px: int,
) -> SweepEntry:
    """Evaluate one Iosevka candidate across all 15 canary glyphs x 3 styles."""
    total = len(CANARY_GLYPHS) * len(DEFAULT_STYLES)
    admitted, zero_cuts = 0, 0
    min_areas: list[int] = []
    sharpnesses: list[float] = []
    reg_bmps, bold_bmps = [], []

    for spec in DEFAULT_STYLES:
        for ch in CANARY_GLYPHS:
            donor = align_donor_glyph(
                bundle.path_for(spec.name), ch, size_px, style=spec
            )
            res = solve_glyph(donor, spec)
            if res.admitted:
                admitted += 1
            if res.admitted and res.cuts_used == 0:
                zero_cuts += 1
            if res.min_counter_area_px is not None:
                min_areas.append(res.min_counter_area_px)
            sharpnesses.append(res.phase_sharpness)
            if spec.name == "Regular":
                reg_bmps.append(res.bitmap)
            elif spec.name == "Bold":
                bold_bmps.append(res.bitmap)

    ratio, ratio_ok = verify_bold_ink_ratio(reg_bmps, bold_bmps)
    min_area = min(min_areas) if min_areas else 0
    avg_sharp = sum(sharpnesses) / max(1, len(sharpnesses))
    z_rate = zero_cuts / float(total)

    if admitted == total and ratio_ok:
        counter_norm = min(1.0, min_area / 4.0)
        ratio_norm = max(0.0, 1.0 - abs(ratio - 1.28) / 0.20)
        score = (
            0.35 * counter_norm + 0.25 * ratio_norm + 0.20 * avg_sharp + 0.20 * z_rate
        )
    else:
        score = 0.25 * (admitted / float(total)) - (0.0 if ratio_ok else 0.10)

    return SweepEntry(
        stage=stage,
        label=label,
        plan=plan,
        param_hash=bundle.param_hash[:12],
        ttf_dir=bundle.regular_ttf.parent,
        admitted=admitted,
        total=total,
        zero_cut_rate=z_rate,
        min_counter_area=min_area,
        avg_phase_sharpness=avg_sharp,
        bold_ink_ratio=ratio,
        bold_ratio_ok=ratio_ok,
        score=score,
    )


def render_top5_contact_sheet(
    top_entries: list[SweepEntry], size_px: int, out_dir: Path
) -> tuple[Path, Path]:
    """Render side-by-side 4x contact sheet of Top 5 sweep winners (registered + kerned)."""
    canary_strip = " ".join(CANARY_GLYPHS)
    label_font = ImageFont.load_default(size=11)
    space_adv = max(3, round(size_px * 0.38))

    pad_x, pad_y = 12, 12
    line_step = size_px + 8
    block_h = 20 + len(DEFAULT_STYLES) * line_step + 12
    total_w, total_h = 460, pad_y * 2 + 24 + len(top_entries) * block_h

    img = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    y = pad_y
    draw.text(
        (pad_x, y),
        f"epd_v5 Canary Sweep Top-{len(top_entries)} Visual Ranking ({size_px} px)",
        font=label_font,
        fill=(0, 0, 0),
    )
    y += 18
    draw.line([(pad_x, y), (total_w - pad_x, y)], fill=(0, 0, 0))
    y += 8

    for rank, entry in enumerate(top_entries, start=1):
        bundle = load_existing_bundle(entry.ttf_dir)
        hdr = (
            f"#{rank} [{entry.stage}] {entry.label} | score={entry.score:.3f} "
            f"{entry.admitted}/{entry.total} minCnt={entry.min_counter_area} ratio={entry.bold_ink_ratio:.2f}"
        )
        hdr_color = (0, 110, 0) if entry.admitted == entry.total else (190, 0, 0)
        draw.text((pad_x, y), hdr, font=label_font, fill=hdr_color)
        y += 18

        for spec in DEFAULT_STYLES:
            raw_solved: dict[str, SolveResult] = {
                ch: solve_glyph(
                    align_donor_glyph(
                        bundle.path_for(spec.name), ch, size_px, style=spec
                    ),
                    spec,
                )
                for ch in sorted(set(CANARY_GLYPHS) | {"H", "x", "p"})
            }
            metrics = calibrate_metric_lines(
                raw_solved["H"], raw_solved["x"], raw_solved["p"]
            )
            reg_map = {
                ch: register_glyph(res, metrics, spec) for ch, res in raw_solved.items()
            }
            placements, _ = layout_line_positions(
                canary_strip, reg_map, spec, space_adv=space_adv
            )

            draw.text(
                (pad_x, y + 1),
                f"{spec.name[:3]:<3}",
                font=label_font,
                fill=(90, 90, 90),
            )
            for g, x_pos in placements:
                blit_bitmap_rgb(
                    img,
                    g.bitmap,
                    x0=pad_x + 34 + x_pos,
                    y0=y + g.y_top,
                    ink=(0, 0, 0) if g.admitted else (210, 0, 0),
                )
            y += line_step
        y += 12

    out_dir.mkdir(parents=True, exist_ok=True)
    p1x, p4x = (
        out_dir / f"sweep_top5_{size_px:02d}px_1x.png",
        out_dir / f"sweep_top5_{size_px:02d}px_4x.png",
    )
    img.save(p1x, format="PNG")
    img.resize((img.width * 4, img.height * 4), resample=Image.Resampling.NEAREST).save(
        p4x, format="PNG"
    )
    return p1x, p4x


def _write_sweep_artifacts(
    entries: list[SweepEntry], size_px: int, out_dir: Path
) -> tuple[Path, Path, Path]:
    """Write CSV leaderboard, winning TOML plan, and Top-5 visual contact sheet."""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"sweep_leaderboard_{size_px:02d}px.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "rank",
                "stage",
                "label",
                "param_hash",
                "admitted",
                "total",
                "zero_cut_rate",
                "min_counter_area",
                "avg_phase_sharpness",
                "bold_ink_ratio",
                "bold_ratio_ok",
                "score",
            ]
        )
        for idx, e in enumerate(entries, start=1):
            writer.writerow(
                [
                    idx,
                    e.stage,
                    e.label,
                    e.param_hash,
                    e.admitted,
                    e.total,
                    f"{e.zero_cut_rate:.3f}",
                    e.min_counter_area,
                    f"{e.avg_phase_sharpness:.4f}",
                    f"{e.bold_ink_ratio:.4f}",
                    e.bold_ratio_ok,
                    f"{e.score:.4f}",
                ]
            )

    winner_plan = replace(entries[0].plan, plan_name="EPDSansV5Winner")
    (out_dir / "winning_plan.toml").write_text(winner_plan.to_toml(), encoding="utf-8")
    p1x, p4x = render_top5_contact_sheet(entries[:5], size_px, out_dir)
    return csv_path, p1x, p4x


def _format_entry_row(label: str, entry: SweepEntry) -> str:
    return (
        f"  {label:<22} | {entry.admitted:2d}/{entry.total} | "
        f"minCnt={entry.min_counter_area} | ratio={entry.bold_ink_ratio:.3f} | "
        f"sharp={entry.avg_phase_sharpness:.3f} | score={entry.score:.3f}"
    )


def run_two_stage_sweep(
    iosevka_repo: Path,
    out_dir: Path,
    *,
    size_px: int = 12,
    j_cmd: int = 4,
    log: Callable[[str], None] | None = None,
) -> list[SweepEntry]:
    """Run Stage 1 macro-geometry grid (16 configs) + Stage 2 variant sweep (4 configs)."""
    emit = log if log is not None else (lambda _msg: None)
    canary_ranges = ranges_for_chars(CANARY_GLYPHS)
    cache_root = out_dir / "ttf_cache"
    entries: list[SweepEntry] = []

    emit(
        f"=== Stage 1: Macro-Geometry Sweep ({size_px} px, 16 configs, 15 canaries) ==="
    )
    for width in (620, 664):
        for reg_w in (440, 480):
            for bold_w in (800, 860):
                for x_h, cap_h in ((600, 810), (620, 830)):
                    label = f"w{width}_r{reg_w}_b{bold_w}_x{x_h}"
                    plan = IosevkaPlanSpec(
                        plan_name="EPDSansSweep",
                        width_shape=width,
                        regular_weight=reg_w,
                        bold_weight=bold_w,
                        x_height=x_h,
                        cap=cap_h,
                        ascender=cap_h,
                        leading=1140,
                    )
                    bundle = _build_or_load_cached(
                        iosevka_repo,
                        cache_root,
                        plan,
                        ranges=canary_ranges,
                        j_cmd=j_cmd,
                    )
                    entry = evaluate_candidate(
                        "S1", label, plan, bundle=bundle, size_px=size_px
                    )
                    entries.append(entry)
                    emit(_format_entry_row(label, entry))

    entries.sort(key=lambda e: e.score, reverse=True)
    best_macro = entries[0].plan
    emit(f"\n=== Stage 2: Variant Sweep on {entries[0].label} ===")

    variant_plans: list[tuple[str, IosevkaPlanSpec]] = [
        ("var_a_double", replace(best_macro, var_a="double-storey-serifless")),
        ("var_g_curved", replace(best_macro, var_g="single-storey-serifless")),
        (
            "var_w_straight",
            replace(best_macro, var_w="straight-vertical-sides-serifless"),
        ),
        ("var_zero_dotted", replace(best_macro, var_zero="oval-dotted")),
    ]
    for v_label, plan in variant_plans:
        bundle = _build_or_load_cached(
            iosevka_repo, cache_root, plan, ranges=canary_ranges, j_cmd=j_cmd
        )
        entry = evaluate_candidate(
            "S2", f"{entries[0].label}_{v_label}", plan, bundle=bundle, size_px=size_px
        )
        entries.append(entry)
        emit(_format_entry_row(v_label, entry))

    entries.sort(key=lambda e: e.score, reverse=True)
    csv_path, p1x, p4x = _write_sweep_artifacts(entries, size_px, out_dir)
    emit(f"\nSaved leaderboard: {csv_path}")
    emit(f"Saved Top-5 sheet: {p4x} (1x: {p1x})")
    return entries
