"""CLI entry point for epd_v5: `python -m epd_v5 build-font | proof | sheets | sweep`."""

from __future__ import annotations

__all__ = [
    "cmd_proof",
    "cmd_sheets",
    "main",
    "parse_args",
]

import argparse
from pathlib import Path

from epd_v5.align import align_donor_glyph
from epd_v5.config import CANARY_GLYPHS, DEFAULT_STYLES, IosevkaPlanSpec, RenderMode
from epd_v5.iosevka import build_in_place, load_existing_bundle
from epd_v5.pack import build_v5_pack
from epd_v5.render import (
    render_canary_sheet,
    render_epd_200x200,
    render_full_charset_sheet,
)
from epd_v5.solver import SolveResult, solve_glyph
from epd_v5.sweep import run_two_stage_sweep
from epd_v5.topology import verify_bold_ink_ratio


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the epd_v5 pipeline CLI."""
    parser = argparse.ArgumentParser(
        prog="epd_v5", description="epd_v5 Pixel-Direct font pipeline."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser(
        "build-font", help="Build subsetted Iosevka V5 TTFs in-place."
    )
    p_build.add_argument("--iosevka-repo", type=Path, required=True)
    p_build.add_argument("--j-cmd", type=int, default=4)

    p_proof = sub.add_parser(
        "proof", help="Run Phase 0 canary benchmark and 200x200 EPD proof."
    )
    p_proof.add_argument("--ttf-dir", type=Path, required=True)
    p_proof.add_argument("--out-dir", type=Path, required=True)
    p_proof.add_argument("--sizes", type=int, nargs="+", default=[12, 13, 14])
    p_proof.add_argument("--epd-size", type=int, default=12)

    p_sheets = sub.add_parser(
        "sheets", help="Render full printable ASCII + telemetry sheets."
    )
    p_sheets.add_argument("--ttf-dir", type=Path, required=True)
    p_sheets.add_argument("--out-dir", type=Path, required=True)
    p_sheets.add_argument("--sizes", type=int, nargs="+", default=[12, 14, 16])
    p_sheets.add_argument(
        "--mode",
        choices=("cpsat", "sdf", "hybrid", "hybrid_23", "raw8x", "raw8x_cpsat"),
        default="cpsat",
    )

    p_sweep = sub.add_parser("sweep", help="Run 2-stage Iosevka canary sweep.")
    p_sweep.add_argument("--iosevka-repo", type=Path, required=True)
    p_sweep.add_argument("--out-dir", type=Path, required=True)
    p_sweep.add_argument("--size", type=int, default=12)
    p_sweep.add_argument("--j-cmd", type=int, default=4)

    p_pack = sub.add_parser("build-pack", help="Build full H1OS v5.0.0 LVGL font pack.")
    p_pack.add_argument("--config", type=Path, default=Path("config/epd_font_v5.json"))
    p_pack.add_argument("--ttf-dir", type=Path, required=True)
    p_pack.add_argument("--out-dir", type=Path, default=None)
    return parser.parse_args()


def cmd_proof(ttf_dir: Path, out_dir: Path, sizes: list[int], *, epd_size: int) -> None:
    """Run the Phase 0 canary benchmark and render 200x200 EPD proof sheets."""
    bundle = load_existing_bundle(ttf_dir)
    results: dict[tuple[int, str], list[SolveResult]] = {}
    floors: dict[str, int | None] = {s.name: None for s in DEFAULT_STYLES}

    print(
        f"epd_v5 proof | bundle={ttf_dir} | sizes={sizes} | canaries={len(CANARY_GLYPHS)}"
    )
    print("-" * 88)

    for size_px in sizes:
        reg_bmps = []
        bold_bmps = []
        for style in DEFAULT_STYLES:
            trials: list[SolveResult] = []
            for ch in CANARY_GLYPHS:
                donor = align_donor_glyph(
                    bundle.path_for(style.name), ch, size_px, style=style
                )
                trials.append(solve_glyph(donor, style))
            results[(size_px, style.name)] = trials
            admitted = sum(1 for t in trials if t.admitted)
            cuts = sum(t.cuts_used for t in trials)
            ms = sum(t.solve_ms for t in trials)
            fails = [f"{t.ch}({t.status})" for t in trials if not t.admitted]
            if admitted == len(CANARY_GLYPHS) and floors[style.name] is None:
                floors[style.name] = size_px
            if style.name == "Regular":
                reg_bmps = [t.bitmap for t in trials]
            elif style.name == "Bold":
                bold_bmps = [t.bitmap for t in trials]
            fail_str = ", ".join(fails) if fails else "ALL ADMITTED"
            print(
                f"{size_px:2d}px | {style.name:<7} ({style.w_stem_min}x{style.h_bar_min} tv={style.tv_penalty:3d}) | "
                f"{admitted:2d}/{len(CANARY_GLYPHS)} | cuts={cuts:2d} | {ms:6.1f}ms | {fail_str}",
                flush=True,
            )
        ratio, ok = verify_bold_ink_ratio(reg_bmps, bold_bmps)
        tag = "OK" if ok else "OUT_OF_RANGE"
        print(f"     | Bold/Regular ink ratio = {ratio:.3f} ({tag})", flush=True)

    print("-" * 88)
    print(f"Empirical Canary Floors: {floors}")
    if all(v is not None for v in floors.values()):
        h_family = max(v for v in floors.values() if v is not None)
        print(f"Unified H_min_family   : {h_family} px")

    out_1x = out_dir / "epd_v5_canary_1x.png"
    render_canary_sheet(
        results, sizes, DEFAULT_STYLES, label_ttf=bundle.regular_ttf, out_1x=out_1x
    )
    print(f"Saved canary sheets: {out_1x} and _4x.png")

    if epd_size > 0:
        p1x, p3x = render_epd_200x200(bundle, DEFAULT_STYLES, epd_size, out_dir=out_dir)
        print(f"Saved 200x200 EPD mockups: {p1x} and {p3x}")


def cmd_sheets(
    ttf_dir: Path, out_dir: Path, sizes: list[int], *, mode: RenderMode = "cpsat"
) -> None:
    """Render full printable ASCII and telemetry proof sheets for each requested size."""
    bundle = load_existing_bundle(ttf_dir)
    for size_px in sizes:
        _, p4x, stats = render_full_charset_sheet(
            bundle, DEFAULT_STYLES, size_px, out_dir=out_dir, mode=mode
        )
        _, epd3x = render_epd_200x200(
            bundle, DEFAULT_STYLES, size_px, out_dir=out_dir, mode=mode
        )
        summary = " | ".join(f"{k}={v[0]}/{v[1]}" for k, v in stats.items())
        print(
            f"{size_px:2d}px [{mode}] | {summary} | {p4x.name} & {epd3x.name}",
            flush=True,
        )


def main() -> None:
    """Dispatch the selected epd_v5 CLI subcommand."""
    args = parse_args()
    if args.command == "build-font":
        plan = IosevkaPlanSpec()
        bundle = build_in_place(args.iosevka_repo, plan, j_cmd=args.j_cmd)
        print(
            f"Built {plan.plan_name} (param_hash={bundle.param_hash[:12]}): {bundle.regular_ttf.parent}"
        )
    elif args.command == "proof":
        cmd_proof(args.ttf_dir, args.out_dir, args.sizes, epd_size=args.epd_size)
    elif args.command == "sheets":
        cmd_sheets(args.ttf_dir, args.out_dir, args.sizes, mode=args.mode)
    elif args.command == "sweep":
        run_two_stage_sweep(
            args.iosevka_repo,
            args.out_dir,
            size_px=args.size,
            j_cmd=args.j_cmd,
            log=lambda msg: print(msg, flush=True),
        )
    elif args.command == "build-pack":
        manifest = build_v5_pack(
            args.config,
            args.ttf_dir,
            out_dir=args.out_dir,
            on_strike_emitted=lambda entry: print(
                f"  {entry['symbol']:<36} | {entry['admitted']:3d}/{entry['total']:<3d} | "
                f"{entry['glyphs']:3d} glyphs | kern={entry['kern_pairs']:2d} | "
                f"{entry['rodata_bytes']:6d} B {('-> ' + entry['fallback']) if entry['fallback'] else ''}",
                flush=True,
            ),
        )
        print(
            f"Built {manifest['pack_id']}: {len(manifest['strikes'])} strikes | "
            f"{manifest['total_rodata_bytes']:,} / {manifest['flash_budget_bytes']:,} B "
            f"({manifest['flash_utilization_pct']}%) in {manifest['build_seconds']}s"
        )


if __name__ == "__main__":
    main()
