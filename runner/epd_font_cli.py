#!/usr/bin/env python3
"""Stateless CLI entrypoint for the EPD Tile-Grammar Typography System (epd-font v4.0.0)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_VENV = (REPO_ROOT / ".venv").resolve()


def enforce_project_venv() -> None:
    """Ensure execution strictly inside the repo's Python 3.12 .venv."""
    if os.environ.get("EPD_FONT_SKIP_VENV_CHECK") == "1":
        return
    cur_prefix = Path(sys.prefix).resolve()
    venv_py = EXPECTED_VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if cur_prefix != EXPECTED_VENV:
        if not venv_py.is_file():
            sys.stderr.write(
                f"[!] Virtual environment not found at '{EXPECTED_VENV}'.\n"
                "    Run `scripts\\setup_venv.bat` (Windows) or `./scripts/setup_venv.sh` (Linux) first.\n"
            )
            raise SystemExit(2)
        env = os.environ.copy()
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        os.execve(str(venv_py), [str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]], env)
    if sys.version_info[:2] != (3, 12):
        sys.stderr.write(f"[!] Expected Python 3.12 in .venv, got {sys.version_info.major}.{sys.version_info.minor}.\n")
        raise SystemExit(2)


enforce_project_venv()

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import argparse
from collections.abc import Sequence

from runner.config import load_config


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="epd_font_cli",
        description="epd-font v4.0.0 — Movable Sub-Cells (SPEC-EPD-TILE-001 v2.0) EPD Typography Pipeline",
    )
    parser.add_argument("--check-env", action="store_true", help="Verify Python 3.12 .venv isolation and exit")
    parser.add_argument("--scales", type=str, default=None, help="Comma-separated scale subset (1x,1.5x,2x)")
    parser.add_argument("--modifiers", type=str, default=None, help="Comma-separated modifiers (sans,condensed,mono,terminus)")
    parser.add_argument("--styles", type=str, default=None, help="Comma-separated styles (normal,bold,italic,bold-italic)")
    parser.add_argument("--codepoints", type=str, default=None, help="Optional comma-separated hex/dec codepoints for targeted build")
    parser.add_argument("--max-solver-time", type=float, default=None, help="CP-SAT max solve time per glyph in seconds")
    parser.add_argument("--dist-mode", choices=["vault", "c_arrays", "both"], default="both", help="Distribution artifact mode for `pack`")
    parser.add_argument("--dist-out", type=str, default=None, help="Optional output directory for `pack`")
    parser.add_argument("--no-zip", action="store_true", help="Stage distribution directory without creating a .zip archive")
    parser.add_argument(
        "command",
        nargs="?",
        default="all",
        choices=["build", "audit", "proofs", "pack", "all"],
        help="Pipeline stage to execute",
    )
    args = parser.parse_args(argv)

    if args.check_env:
        import fontTools  # noqa: F401
        import ortools  # noqa: F401
        import PIL  # noqa: F401
        import scipy  # noqa: F401
        import skia  # noqa: F401
        import ufoLib2  # noqa: F401

        print(f"[+] Python: {sys.version.split()[0]} | sys.prefix: {sys.prefix}")
        print(f"[+] PYTHONNOUSERSITE={os.environ.get('PYTHONNOUSERSITE', '')}")
        print("[+] All core Tile-Grammar (OR-Tools/SciPy/Skia/UFO/Pillow) packages verified.")
        return 0

    cfg = load_config(REPO_ROOT)
    scales = [s.strip() for s in args.scales.split(",") if s.strip()] if args.scales else None
    modifiers = [m.strip() for m in args.modifiers.split(",") if m.strip()] if args.modifiers else None
    styles = [s.strip() for s in args.styles.split(",") if s.strip()] if args.styles else None
    codepoints = [int(c.strip(), 0) for c in args.codepoints.split(",") if c.strip()] if args.codepoints else None

    cmd = args.command
    if cmd in ("build", "audit", "proofs", "all"):
        from runner.pipeline import run_build

        report = run_build(
            cfg,
            scales=scales,
            modifiers=modifiers,
            styles=styles,
            codepoints=codepoints,
            emit_proofs=(cmd in ("proofs", "all")),
            max_solver_time=args.max_solver_time,
        )
        print(f"[+] Build/Audit: {report['passed_glyphs']}/{report['total_glyphs_audited']} passed, failures={report['failure_count']}")
        if cmd == "audit" and report["failure_count"] > 0:
            return 1

    if cmd in ("pack", "all"):
        from runner.pack_dist import pack_distribution

        out_p = Path(args.dist_out) if args.dist_out else None
        pack_distribution(cfg, mode=args.dist_mode, out_dir=out_p, create_zip=(not args.no_zip))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
