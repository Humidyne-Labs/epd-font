#!/usr/bin/env python3
"""
humid1_runtime.py (v3.0.0)
==========================
Pure-stdlib firmware runtime, hardware scheme validator, and license collector
for `epd-font` ESP-IDF / CMake integration.

Repository : https://github.com/Humidyne-Labs/epd-font
Author     : Humiditron (https://github.com/humiditron)
License    : MIT License

Zero third-party dependencies so firmware builds (`idf.py build`) execute in
< 0.15s using only the Python 3 standard library.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, NoReturn, Optional, Sequence

try:
    from epd_font_test_harness import (
        build_icon_sample_c_str,
        emit_epd_font_test_harness,
    )
except ImportError:
    from tools.fw.epd_font_test_harness import (
        build_icon_sample_c_str,
        emit_epd_font_test_harness,
    )

TOOL_VERSION = "4.0.0"
REPO_NAME = "epd-font"
PROJECT_TAGLINE = "Movable Sub-Cells (Sigma-14 Tile-Grammar) 1-bit bi-level EPD typography system for LVGL v9+ embedded displays"
PUBLIC_REPO_URL = "https://github.com/Humidyne-Labs/epd-font"
HUMIDITRON_URL = "https://github.com/humiditron"

# Exact single supported partition size per hardware specification: 3 MBytes = 3,145,728 bytes
SUPPORTED_PARTITION_BYTES = 3 * 1024 * 1024

_INTERRUPTED = False


def enforce_supported_platform() -> None:
    """Ensure execution runs on supported Windows or Linux hosts."""
    if sys.platform == "darwin":
        sys.stderr.write(
            "[!] Platform Error: Unsupported operating system detected.\n"
            f"    {REPO_NAME} v{TOOL_VERSION} supports Windows (primary) and Linux hosts only.\n"
        )
        sys.exit(2)


def _quiet_unraisable_hook(unraisable: Any) -> None:
    if getattr(unraisable, "exc_type", None) in (KeyboardInterrupt, SystemExit, BrokenPipeError):
        return
    sys.__unraisablehook__(unraisable)


def _sigint_handler(signum: int, frame: Any) -> None:
    """Cleanly handle Ctrl-C (SIGINT) without stack trace noise."""
    global _INTERRUPTED
    if _INTERRUPTED:
        return
    _INTERRUPTED = True
    raise KeyboardInterrupt()


def install_clean_signal_handlers() -> None:
    """Register clean Ctrl-C (SIGINT) and SIGTERM handlers."""
    enforce_supported_platform()
    try:
        sys.unraisablehook = _quiet_unraisable_hook
        signal.signal(signal.SIGINT, _sigint_handler)
        if hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, _sigint_handler)
    except Exception:
        pass


def fail_gracefully(message: str, hint: Optional[str] = None, exit_code: int = 1) -> NoReturn:
    """Print a structured diagnostic error message and exit cleanly."""
    sys.stderr.write(f"[!] Configuration / Argument Error: {message}\n")
    if hint:
        sys.stderr.write(f"    Guidance: {hint}\n")
    sys.stderr.flush()
    sys.exit(exit_code)


def require_valid_path(
    raw_path: Optional[str | Path],
    arg_name: str,
    must_exist: bool = True,
    expect_dir: Optional[bool] = None,
) -> Path:
    """Validate a required CLI or scheme path argument and fail gracefully if missing or invalid."""
    if raw_path is None or str(raw_path).strip() == "":
        fail_gracefully(
            f"Missing required path argument `{arg_name}`.",
            f"Pass `{arg_name} <path>` on the command line or specify it in your `.scheme.json` file.",
        )
    p = Path(str(raw_path)).expanduser().resolve()
    if must_exist and not p.exists():
        fail_gracefully(
            f"Path for `{arg_name}` does not exist: {p}",
            f"Verify that `{p}` exists and is readable before running the pipeline.",
        )
    if must_exist and expect_dir is True and not p.is_dir():
        fail_gracefully(
            f"Expected a directory for `{arg_name}`, but found a file: {p}",
            f"Pass a valid directory path to `{arg_name}`.",
        )
    if must_exist and expect_dir is False and not p.is_file():
        fail_gracefully(
            f"Expected a file for `{arg_name}`, but found a directory: {p}",
            f"Pass a valid file path to `{arg_name}`.",
        )
    return p


def parse_partition_size_string(val: Any, source_label: str) -> int:
    """
    Parse a partition size specification (e.g., `"3 MBytes"`, `"3MB"`, `3145728`) into exact bytes.
    Strictly rejects bit/megabit units or unsupported partition sizes (only 3 MBytes = 3,145,728 B).
    """
    if val is None:
        fail_gracefully(
            f"Missing required partition size attribute in {source_label}.",
            'Specify `"partition_bytes": 3145728` in hardware scheme JSON.',
        )
    if isinstance(val, (int, float)):
        b_val = int(val)
    else:
        s = str(val).strip()
        if not s:
            fail_gracefully(
                f"Empty partition size attribute in {source_label}.",
                'Specify `"partition_bytes": 3145728` (3 MBytes).',
            )
        m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]*)\s*$", s)
        if not m:
            fail_gracefully(
                f"Malformed partition size `{val}` in {source_label}.",
                'Use `"3 MBytes"`, `"3MB"`, or `3145728`.',
            )
        num = float(m.group(1))
        unit = m.group(2).lower()
        if unit in ("", "b", "byte", "bytes"):
            b_val = int(round(num))
        elif unit in ("kb", "kbyte", "kbytes", "kib"):
            b_val = int(round(num * 1024))
        elif unit in ("mb", "mbyte", "mbytes", "mib"):
            b_val = int(round(num * 1024 * 1024))
        elif "bit" in unit:
            fail_gracefully(
                f"Unsupported megabit/bit partition unit `{val}` in {source_label}.",
                "Only the single 3 MByte (3,145,728 bytes) partition size is supported per hardware spec.",
            )
        else:
            fail_gracefully(
                f"Unknown partition unit `{unit}` in `{val}` ({source_label}).",
                'Use `"3 MBytes"` or `3145728` bytes.',
            )

    if b_val != SUPPORTED_PARTITION_BYTES:
        fail_gracefully(
            f"Unsupported partition size `{b_val:,} bytes` in {source_label}.",
            f"Only the single 3 MByte ({SUPPORTED_PARTITION_BYTES:,} bytes) partition is supported.",
        )
    return b_val


@dataclass
class TargetHardwareSpec:
    hw_scheme_id: str
    hw_scheme_path: Optional[Path]
    chip_name: str
    soc_vendor: str
    partition_bytes: int
    panel: str
    width_px: int
    height_px: int
    dpi: float
    safe_margin_px: int
    usable_width_px: int
    color_depth_bpp: int
    lvgl_color_format: str

    @property
    def partition_label(self) -> str:
        return f"{self.partition_bytes // (1024 * 1024)} MBytes"


REQUIRED_HW_TOP_KEYS = {
    "schema_version",
    "hw_scheme_id",
    "description",
    "chip_name",
    "soc_vendor",
    "partition_bytes",
    "display",
}

REQUIRED_HW_DISPLAY_KEYS = {
    "panel",
    "width_px",
    "height_px",
    "dpi",
    "safe_margin_px",
    "color_depth_bpp",
    "lvgl_color_format",
}


def load_and_validate_hardware_scheme(
    hw_scheme_path: Optional[str | Path] = None,
    scheme_cfg: Optional[dict] = None,
    scheme_path: Optional[Path] = None,
    repo_root: Optional[Path] = None,
    hw_scheme_cli: Optional[str | Path] = None,
) -> TargetHardwareSpec:
    """Load and validate an embedded hardware scheme JSON (`esp32s3-N8R8-hw_scheme.json` or `generic_hw.json`)."""
    script_dir = Path(__file__).resolve().parent
    root = repo_root or script_dir.parent.parent
    s_name = scheme_path.name if scheme_path else "scheme.json"

    hw_ref: Optional[str | Path] = hw_scheme_cli or hw_scheme_path
    if not hw_ref and isinstance(scheme_cfg, dict):
        hw_ref = scheme_cfg.get("hardware_scheme")
    if not hw_ref:
        hw_ref = "esp32s3-N8R8-hw_scheme.json"

    cand_paths = [
        Path(str(hw_ref)).expanduser(),
        root / str(hw_ref),
        script_dir / str(hw_ref),
        script_dir.parent / str(hw_ref),
    ]
    if scheme_path:
        cand_paths.insert(1, scheme_path.parent / str(hw_ref))

    resolved_hw_path: Optional[Path] = None
    for cp in cand_paths:
        if cp.is_file():
            resolved_hw_path = cp.resolve()
            break

    if resolved_hw_path is None:
        fail_gracefully(
            f"Hardware scheme file `{hw_ref}` referenced by `{s_name}` does not exist.",
            "Ensure `esp32s3-N8R8-hw_scheme.json` or `generic_hw.json` exists in the repository root.",
        )

    try:
        hw_data = json.loads(resolved_hw_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail_gracefully(f"Failed to parse hardware scheme JSON `{resolved_hw_path}`: {exc}")

    hw_src = f"`{resolved_hw_path.name}`"
    if not isinstance(hw_data, dict):
        fail_gracefully(f"Hardware scheme {hw_src} must be a JSON object.")

    missing_hw = sorted(REQUIRED_HW_TOP_KEYS - set(hw_data.keys()))
    if missing_hw:
        fail_gracefully(
            f"Missing required hardware attribute(s) {missing_hw} in {hw_src}.",
            "Refer to `docs/HOW_TO_GUIDE.md` for the hardware scheme schema.",
        )

    unknown_hw = sorted(set(hw_data.keys()) - REQUIRED_HW_TOP_KEYS)
    if unknown_hw:
        fail_gracefully(
            f"Unknown or duplicate hardware attribute(s) {unknown_hw} in {hw_src}.",
            "Keep only singular hardware keys (`partition_bytes`, `chip_name`, `soc_vendor`, `display`).",
        )

    part_bytes = parse_partition_size_string(hw_data["partition_bytes"], hw_src)
    disp = hw_data.get("display")
    if not isinstance(disp, dict):
        fail_gracefully(f"`display` in {hw_src} must be a JSON object.")

    missing_disp = sorted(REQUIRED_HW_DISPLAY_KEYS - set(disp.keys()))
    if missing_disp:
        fail_gracefully(
            f"Missing required `display` attribute(s) {missing_disp} in {hw_src}.",
            "Specify `panel`, `width_px`, `height_px`, `dpi`, `safe_margin_px`, `color_depth_bpp`, and `lvgl_color_format`.",
        )

    unknown_disp = sorted(set(disp.keys()) - REQUIRED_HW_DISPLAY_KEYS)
    if unknown_disp:
        fail_gracefully(
            f"Unknown or redundant `display` attribute(s) {unknown_disp} in {hw_src}.",
            "Remove derived display keys (such as `usable_width_px` or `ppi`).",
        )

    width_px = int(disp["width_px"])
    height_px = int(disp["height_px"])
    dpi = float(disp["dpi"])
    safe_margin_px = int(disp["safe_margin_px"])
    color_depth_bpp = int(disp["color_depth_bpp"])
    usable_width_px = width_px - (2 * safe_margin_px)
    if width_px <= 0 or height_px <= 0 or usable_width_px <= 0 or dpi <= 0.0 or color_depth_bpp != 1:
        fail_gracefully(
            f"Invalid display geometry in {hw_src}: width={width_px}, height={height_px}, dpi={dpi}, bpp={color_depth_bpp}.",
            "Ensure positive pixel dimensions, `dpi > 0`, and `color_depth_bpp == 1`.",
        )

    return TargetHardwareSpec(
        hw_scheme_id=str(hw_data["hw_scheme_id"]).strip(),
        hw_scheme_path=resolved_hw_path,
        chip_name=str(hw_data["chip_name"]).strip(),
        soc_vendor=str(hw_data["soc_vendor"]).strip(),
        partition_bytes=part_bytes,
        panel=str(disp["panel"]).strip(),
        width_px=width_px,
        height_px=height_px,
        dpi=dpi,
        safe_margin_px=safe_margin_px,
        usable_width_px=usable_width_px,
        color_depth_bpp=color_depth_bpp,
        lvgl_color_format=str(disp["lvgl_color_format"]).strip(),
    )


def collect_all_licenses_recursive(
    search_roots: Sequence[Path],
    dest_license_dirs: Sequence[Path],
    repo_root: Optional[Path] = None,
) -> List[str]:
    """
    Collect upstream SPDX license files (`masters/licenses/*`) and the repository
    MIT `LICENSE` into every target distribution/build license directory.
    """
    for d in dest_license_dirs:
        d.mkdir(parents=True, exist_ok=True)

    copied_names: List[str] = []
    seen_targets: set[str] = set()

    if repo_root and (repo_root / "LICENSE").is_file():
        dst_name = "epd-font_MIT_LICENSE.txt"
        for d in dest_license_dirs:
            shutil.copy2(repo_root / "LICENSE", d / dst_name)
        copied_names.append(dst_name)
        seen_targets.add(dst_name.lower())

    for root in search_roots:
        if not root or not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d.lower() not in ("cache", "__pycache__")]
            dp = Path(dirpath)
            if "licenses" in dp.parts:
                for fn in sorted(filenames):
                    src_f = dp / fn
                    if src_f.is_file() and fn.lower() not in seen_targets:
                        for d in dest_license_dirs:
                            dst_f = d / fn
                            if src_f.resolve() != dst_f.resolve():
                                shutil.copy2(src_f, dst_f)
                        copied_names.append(fn)
                        seen_targets.add(fn.lower())
    return sorted(copied_names)


__all__ = [
    "HUMIDITRON_URL",
    "PROJECT_TAGLINE",
    "PUBLIC_REPO_URL",
    "REPO_NAME",
    "SUPPORTED_PARTITION_BYTES",
    "TOOL_VERSION",
    "TargetHardwareSpec",
    "build_icon_sample_c_str",
    "collect_all_licenses_recursive",
    "emit_epd_font_test_harness",
    "enforce_supported_platform",
    "fail_gracefully",
    "install_clean_signal_handlers",
    "load_and_validate_hardware_scheme",
    "parse_partition_size_string",
    "require_valid_path",
]
