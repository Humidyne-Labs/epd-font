"""Stage A: In-place Iosevka parametric build driver and TTF bundle loader."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from epd_v5.config import DEFAULT_TELEMETRY_RANGES, IosevkaPlanSpec


@dataclass(frozen=True)
class StyleBundle:
    """Resolved 3-style unhinted TTF bundle (BoldItalic discarded per SPEC-EPD-FONT-001)."""

    regular_ttf: Path
    bold_ttf: Path
    italic_ttf: Path
    param_hash: str

    def path_for(self, style_name: str) -> Path:
        mapping = {
            "Regular": self.regular_ttf,
            "Bold": self.bold_ttf,
            "Italic": self.italic_ttf,
        }
        if style_name not in mapping:
            raise KeyError(f"Unknown style {style_name!r}; expected Regular, Bold, or Italic")
        return mapping[style_name]


def _find_style_ttf(ttf_dir: Path, suffix: str) -> Path:
    matches = sorted(ttf_dir.glob(f"*{suffix}"))
    if not matches:
        raise FileNotFoundError(f"Missing TTF ending with {suffix!r} in {ttf_dir}")
    return matches[0]


def load_existing_bundle(ttf_dir: Path) -> StyleBundle:
    """Load an already-built Iosevka TTF-Unhinted directory into a StyleBundle."""
    if not ttf_dir.is_dir():
        raise FileNotFoundError(f"TTF directory does not exist: {ttf_dir}")
    reg = _find_style_ttf(ttf_dir, "-Regular.ttf")
    bold = _find_style_ttf(ttf_dir, "-Bold.ttf")
    ital = _find_style_ttf(ttf_dir, "-Italic.ttf")
    hasher = hashlib.sha256()
    for path in (reg, bold, ital):
        hasher.update(path.read_bytes())
    return StyleBundle(
        regular_ttf=reg,
        bold_ttf=bold,
        italic_ttf=ital,
        param_hash=hasher.hexdigest(),
    )


def build_in_place(
    iosevka_repo: Path,
    plan: IosevkaPlanSpec,
    ranges: tuple[tuple[int, int], ...] = DEFAULT_TELEMETRY_RANGES,
    j_cmd: int = 4,
) -> StyleBundle:
    """Write plan TOML into iosevka_repo/private-build-plans.toml and build unhinted TTFs."""
    if not iosevka_repo.is_dir():
        raise FileNotFoundError(f"Iosevka repository not found: {iosevka_repo}")
    toml_path = iosevka_repo / "private-build-plans.toml"
    toml_content = plan.to_toml(ranges)
    toml_path.write_text(toml_content, encoding="utf-8")

    npm_bin = shutil.which("npm")
    if npm_bin is None:
        raise FileNotFoundError("npm executable not found on PATH")

    cmd = [
        npm_bin,
        "run",
        "build",
        "--",
        f"ttf-unhinted::{plan.plan_name}",
        f"--jCmd={j_cmd}",
    ]
    proc = subprocess.run(
        cmd,
        cwd=iosevka_repo,
        capture_output=True,
        text=True,
        check=False,
        shell=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Iosevka build failed (exit {proc.returncode}):\n{proc.stderr[-1500:]}"
        )

    out_dir = iosevka_repo / "dist" / plan.plan_name / "TTF-Unhinted"
    bundle = load_existing_bundle(out_dir)
    return StyleBundle(
        regular_ttf=bundle.regular_ttf,
        bold_ttf=bundle.bold_ttf,
        italic_ttf=bundle.italic_ttf,
        param_hash=plan.param_hash(ranges),
    )
