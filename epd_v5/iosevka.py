"""Stage A: In-place Iosevka parametric build driver and TTF bundle loader."""

from __future__ import annotations

__all__ = [
    "IosevkaArtifactNotFoundError",
    "IosevkaBuildError",
    "IosevkaStyleError",
    "StyleBundle",
    "build_in_place",
    "load_existing_bundle",
]

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from typing import TYPE_CHECKING

from epd_v5.config import DEFAULT_TELEMETRY_RANGES, IosevkaPlanSpec

if TYPE_CHECKING:
    from pathlib import Path


class IosevkaStyleError(KeyError):
    """Raised when an unsupported font style name is requested from a StyleBundle."""

    def __init__(self, style_name: str) -> None:
        """Initialize the error with the unsupported style name."""
        super().__init__(
            f"Unknown style {style_name!r}; expected Regular, Bold, or Italic"
        )


class IosevkaArtifactNotFoundError(FileNotFoundError):
    """Raised when an expected Iosevka TTF, repository directory, or npm binary is missing."""

    @classmethod
    def missing_ttf(cls, suffix: str, ttf_dir: Path) -> IosevkaArtifactNotFoundError:
        """Build an error when no TTF matching the expected style suffix exists."""
        return cls(f"Missing TTF ending with {suffix!r} in {ttf_dir}")

    @classmethod
    def missing_ttf_dir(cls, path: Path) -> IosevkaArtifactNotFoundError:
        """Build an error when the unhinted TTF bundle directory does not exist."""
        return cls(f"TTF directory does not exist: {path}")

    @classmethod
    def missing_repo_dir(cls, path: Path) -> IosevkaArtifactNotFoundError:
        """Build an error when the Iosevka source repository directory does not exist."""
        return cls(f"Iosevka repository does not exist: {path}")

    @classmethod
    def missing_npm(cls) -> IosevkaArtifactNotFoundError:
        """Build an error when the npm executable is unavailable on PATH."""
        return cls("npm executable not found on PATH")


class IosevkaBuildError(RuntimeError):
    """Raised when an in-place Iosevka npm build fails or exceeds its timeout."""

    def __init__(self, returncode: int, stderr: str) -> None:
        """Initialize the error with the process exit code and trailing stderr."""
        super().__init__(f"Iosevka build failed (exit {returncode}):\n{stderr[-1500:]}")

    @classmethod
    def timed_out(cls, timeout_s: float) -> IosevkaBuildError:
        """Build an error when the Iosevka npm subprocess exceeds its timeout."""
        err = cls.__new__(cls)
        RuntimeError.__init__(err, f"Iosevka build timed out after {timeout_s:.1f}s")
        return err


@dataclass(frozen=True, slots=True)
class StyleBundle:
    """Resolved 3-style unhinted TTF bundle (BoldItalic discarded per SPEC-EPD-FONT-001)."""

    regular_ttf: Path
    bold_ttf: Path
    italic_ttf: Path
    param_hash: str

    def path_for(self, style_name: str) -> Path:
        """Return the unhinted TTF path for Regular, Bold, or Italic."""
        mapping = {
            "Regular": self.regular_ttf,
            "Bold": self.bold_ttf,
            "Italic": self.italic_ttf,
        }
        if style_name not in mapping:
            raise IosevkaStyleError(style_name)
        return mapping[style_name]


def _find_style_ttf(ttf_dir: Path, suffix: str) -> Path:
    matches = sorted(ttf_dir.glob(f"*{suffix}"))
    if not matches:
        raise IosevkaArtifactNotFoundError.missing_ttf(suffix, ttf_dir)
    return matches[0]


def load_existing_bundle(ttf_dir: Path) -> StyleBundle:
    """Load an already-built Iosevka TTF-Unhinted directory into a StyleBundle."""
    if not ttf_dir.is_dir():
        raise IosevkaArtifactNotFoundError.missing_ttf_dir(ttf_dir)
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
    *,
    ranges: tuple[tuple[int, int], ...] = DEFAULT_TELEMETRY_RANGES,
    j_cmd: int = 4,
    timeout_s: float = 600.0,
) -> StyleBundle:
    """Write plan TOML into iosevka_repo/private-build-plans.toml and build unhinted TTFs."""
    if not iosevka_repo.is_dir():
        raise IosevkaArtifactNotFoundError.missing_repo_dir(iosevka_repo)
    toml_path = iosevka_repo / "private-build-plans.toml"
    toml_content = plan.to_toml(ranges)
    toml_path.write_text(toml_content, encoding="utf-8")

    npm_bin = shutil.which("npm")
    if npm_bin is None:
        raise IosevkaArtifactNotFoundError.missing_npm()

    cmd = [
        npm_bin,
        "run",
        "build",
        "--",
        f"ttf-unhinted::{plan.plan_name}",
        f"--jCmd={j_cmd}",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=iosevka_repo,
            capture_output=True,
            text=True,
            check=False,
            shell=False,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired as exc:
        raise IosevkaBuildError.timed_out(timeout_s) from exc
    if proc.returncode != 0:
        raise IosevkaBuildError(proc.returncode, proc.stderr)

    out_dir = iosevka_repo / "dist" / plan.plan_name / "TTF-Unhinted"
    bundle = load_existing_bundle(out_dir)
    return StyleBundle(
        regular_ttf=bundle.regular_ttf,
        bold_ttf=bundle.bold_ttf,
        italic_ttf=bundle.italic_ttf,
        param_hash=plan.param_hash(ranges),
    )
