#!/usr/bin/env python3
"""Stateless CLI entrypoint for the EPD Bi-Level Typography System (epd-font v3.0.0)."""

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


def _parse_ppems(ppem_arg: str | None, default_ppems: list[int]) -> list[int]:
    if not ppem_arg:
        return default_ppems
    vals = [int(x.strip()) for x in ppem_arg.split(",") if x.strip()]
    for v in vals:
        if v not in default_ppems:
            raise SystemExit(f"[!] Unsupported PPEM {v}; allowed: {default_ppems}")
    return vals


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="epd_font_cli",
        description="epd-font v3.0.0 — UFO 3 + DesignSpace 5.1 Bi-Level EPD Typography Pipeline",
    )
    parser.add_argument("--check-env", action="store_true", help="Verify Python 3.12 .venv isolation and exit")
    parser.add_argument("--ppem", type=str, default=None, help="Comma-separated PPEM subset (e.g. 14,16,24)")
    parser.add_argument("--modifiers", type=str, default=None, help="Comma-separated modifiers (sans,mono,condensed)")
    parser.add_argument("--styles", type=str, default=None, help="Comma-separated styles (normal,italic,bold,bold-italic)")
    parser.add_argument("--pbm-per-glyph", action="store_true", help="Also emit individual glyph PBM P1/P4 debug files")
    parser.add_argument("--force", action="store_true", help="Force re-normalization/preconditioning")
    parser.add_argument("--save-snapped-ufo", action="store_true", help="Write intermediate snapped UFOs to build/snapped_ufo")
    parser.add_argument("--threshold-t", type=int, default=None, help="EPD dot-gain threshold T (default 128)")
    parser.add_argument("--max-solver-time", type=float, default=None, help="CP-SAT max time per glyph in seconds")
    parser.add_argument("--dist-mode", choices=["vault", "c_arrays", "both"], default="both", help="Distribution payload for `pack`")
    parser.add_argument("--dist-out", type=str, default=None, help="Optional output directory for `pack`")
    parser.add_argument("--no-zip", action="store_true", help="Stage distribution directory without creating a .zip archive")
    parser.add_argument("--report-id", type=str, default=None, help="Report/Spec ID for error-report or rem-report")
    parser.add_argument("--out-report", type=str, default=None, help="Optional output markdown path for report commands")
    parser.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4, help="Parallel worker count")
    parser.add_argument(
        "command",
        nargs="?",
        default="all",
        choices=[
            "normalize",
            "precondition",
            "designspaces",
            "build",
            "audit",
            "proofs",
            "pack",
            "error-report",
            "rem-report",
            "all",
        ],
        help="Pipeline stage to execute",
    )
    args = parser.parse_args(argv)

    if args.check_env:
        import fontTools  # noqa: F401
        import freetype  # noqa: F401
        import ortools  # noqa: F401
        import pathops  # noqa: F401
        import pyclipper  # noqa: F401
        import scipy  # noqa: F401
        import skia  # noqa: F401
        import ttfautohint  # noqa: F401
        import ufoLib2  # noqa: F401

        print(f"[+] Python: {sys.version.split()[0]} | sys.prefix: {sys.prefix}")
        print(f"[+] PYTHONNOUSERSITE={os.environ.get('PYTHONNOUSERSITE', '')}")
        print("[+] All core UFO/DesignSpace/PathOps/Skia/OR-Tools/SciPy/FreeType packages verified.")
        return 0

    cfg = load_config(REPO_ROOT)
    ppems = _parse_ppems(args.ppem, cfg.ppem_range)
    modifiers = [m.strip() for m in args.modifiers.split(",")] if args.modifiers else None
    styles = [s.strip() for s in args.styles.split(",")] if args.styles else None

    cmd = args.command
    if cmd in ("normalize", "all"):
        from runner.normalize import run_normalize

        run_normalize(cfg, force=args.force)

    if cmd in ("precondition", "all"):
        from runner.preconditioner import run_precondition

        run_precondition(cfg, force=args.force)

    if cmd in ("designspaces", "all"):
        from runner.designspace_gen import generate_all_designspaces

        generate_all_designspaces(cfg, ppems=ppems)

    if cmd in ("build", "all"):
        from runner.compile_strikes import run_build

        run_build(
            cfg,
            ppems=ppems,
            modifiers=modifiers,
            styles=styles,
            pbm_per_glyph=args.pbm_per_glyph,
            save_snapped_ufo=args.save_snapped_ufo,
            jobs=args.jobs,
            threshold_t=args.threshold_t,
            max_solver_time=args.max_solver_time,
        )

    if cmd in ("audit", "proofs", "all"):
        from runner.gates import run_audit_and_proofs

        passed = run_audit_and_proofs(
            cfg,
            ppems=ppems,
            modifiers=modifiers,
            styles=styles,
            emit_proofs=(cmd in ("proofs", "all")),
        )
        if not passed and cmd != "all":
            return 1

    if cmd == "pack":
        from runner.pack_dist import pack_distribution

        out_p = Path(args.dist_out) if args.dist_out else None
        pack_distribution(cfg, mode=args.dist_mode, out_dir=out_p, create_zip=(not args.no_zip))
        return 0

    if cmd == "error-report":
        from runner.reporting import generate_error_report

        out_p = Path(args.out_report) if args.out_report else None
        rep_id = args.report_id or "ERR-EPD-FONT-001"
        written = generate_error_report(cfg, out_path=out_p, report_id=rep_id)
        print(f"[+] Error Report written -> {written}")
        return 0

    if cmd == "rem-report":
        from runner.reporting import generate_remediation_report

        out_p = Path(args.out_report) if args.out_report else None
        spec_id = args.report_id or "SPEC-EPD-FONT-REM-008"
        written = generate_remediation_report(cfg, out_path=out_p, spec_id=spec_id)
        print(f"[+] Remediation Report written -> {written}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
