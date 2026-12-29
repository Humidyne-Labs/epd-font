"""Single source of truth for epd_v5 style specs, glyph classes, and parametric Iosevka plans."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

SDF_SCALE_FACTOR: int = 1000
SUPERSAMPLE: int = 8
MAX_LAZY_CUTS: int = 5
SOLVER_TIMEOUT_S: float = 1.0
MIN_BOLD_INK_RATIO: float = 1.15
MAX_BOLD_INK_RATIO: float = 1.45

# Expanded 15-glyph Phase 0 / Sweep canary set covering every critical failure mode
CANARY_GLYPHS: tuple[str, ...] = (
    "e", "a", "s", "m", "w", "W", "8", "B", "R", "g", "k", "0", "i", "j", "E"
)

# Glyphs whose canonical vector geometry has zero enclosed counters
OPEN_GLYPHS: frozenset[str] = frozenset(
    "sSmMwWvVcCGrnNuUxXzZkKlLtTfFjJiIhHyY12357!?:;.,-+*/\\<>[]{}()|~^_'\"`°µ±×÷≤≥•→"
)

# Glyphs whose canonical vector geometry has at most 1 enclosed counter
SINGLE_COUNTER_GLYPHS: frozenset[str] = frozenset("aeoOpPqQbdDgRPA4690ΔΩ")

# Three-stem wide glyphs requiring >= 3 * w_stem_min + 2 px ink width
THREE_STEM_GLYPHS: frozenset[str] = frozenset("mwMW")

# Symmetric center-stem glyphs whose grid width parity must match stem width parity
# (even width for 2 px Regular/Italic center stems; odd width for 3 px Bold center stems)
SYMMETRIC_CENTER_STEM_GLYPHS: frozenset[str] = frozenset("TYIWwMm")

# Vertical registration classes (applied strictly AFTER Stage 2 solving)
DESCENDER_GLYPHS: frozenset[str] = frozenset("Qgjpqyµ,;()[]{}|")
FLOATING_CENTER_GLYPHS: frozenset[str] = frozenset("-+=±×÷≤≥∞•→~<>:")
TOP_ALIGNED_GLYPHS: frozenset[str] = frozenset("°'\"^*`")


@dataclass(frozen=True)
class StyleSpec:
    """Physical stroke floors and regularization weights for one style."""

    name: str
    ttf_suffix: str
    w_stem_min: int
    h_bar_min: int
    tv_penalty: int
    thin_penalties: tuple[int, ...] = (400, 280)
    target_gap_px: int = 1
    cov_threshold: float = 0.40


DEFAULT_STYLES: tuple[StyleSpec, ...] = (
    StyleSpec(
        name="Regular",
        ttf_suffix="-Regular.ttf",
        w_stem_min=2,
        h_bar_min=1,
        tv_penalty=20,
        thin_penalties=(400, 280),
        target_gap_px=1,
        cov_threshold=0.39,
    ),
    StyleSpec(
        name="Bold",
        ttf_suffix="-Bold.ttf",
        w_stem_min=3,
        h_bar_min=2,
        tv_penalty=140,
        thin_penalties=(400, 280),
        target_gap_px=2,
        cov_threshold=0.42,
    ),
    StyleSpec(
        name="Italic",
        ttf_suffix="-Italic.ttf",
        w_stem_min=2,
        h_bar_min=1,
        tv_penalty=15,
        thin_penalties=(400, 280),
        target_gap_px=1,
        cov_threshold=0.39,
    ),
)

DEFAULT_TELEMETRY_RANGES: tuple[tuple[int, int], ...] = (
    (32, 126),
    (176, 177),
    (181, 181),
    (215, 215),
    (247, 247),
    (916, 916),
    (937, 937),
    (956, 956),
    (8226, 8226),
    (8486, 8486),
    (8594, 8594),
    (8710, 8710),
    (8734, 8734),
    (8804, 8805),
)


def ranges_for_chars(chars: tuple[str, ...]) -> tuple[tuple[int, int], ...]:
    """Convert a set of characters into sorted single-codepoint Iosevka subset ranges."""
    # Always include space (32) + reference metric glyphs H, x, p alongside target chars
    cps = sorted({32, ord("H"), ord("x"), ord("p"), *(ord(c) for c in chars)})
    return tuple((cp, cp) for cp in cps)


@dataclass(frozen=True)
class IosevkaPlanSpec:
    """Parametric Iosevka build plan (SPEC-EPD-FONT-001 v1.3.1)."""

    plan_name: str = "EPDSansV5"
    family: str = "EPD Sans V5"
    spacing: str = "quasi-proportional-extension-only"
    width_shape: int = 664
    regular_weight: int = 470
    bold_weight: int = 820
    italic_angle: float = 8.5
    italic_shape: str = "oblique"
    cap: int = 820
    ascender: int = 820
    x_height: int = 610
    leading: int = 1140
    sb: int = 30
    arch_depth: int = 160
    small_arch_depth: int = 160
    var_zero: str = "slashed"
    var_eight: str = "two-circles"
    var_a: str = "single-storey-tailed"
    var_g: str = "single-storey-flat-hook-serifless"
    var_w: str = "rounded-vertical-sides-serifless"
    var_percent: str = "dots"

    def to_toml(self, ranges: tuple[tuple[int, int], ...] = DEFAULT_TELEMETRY_RANGES) -> str:
        """Render canonical TOML block using subset.include.ranges exclusively."""
        range_lines = ",\n".join(f"    [{lo}, {hi}]" for lo, hi in ranges)
        p = self.plan_name
        return (
            f"[buildPlans.{p}]\n"
            f'family = "{self.family}"\n'
            f'spacing = "{self.spacing}"\n'
            f'serifs = "sans"\n'
            f"noLigation = true\n"
            f"noCvSs = true\n"
            f"exportGlyphNames = false\n\n"
            f"[buildPlans.{p}.widths.Normal]\n"
            f"shape = {self.width_shape}\n"
            f"menu = 5\n"
            f'css = "normal"\n\n'
            f"[buildPlans.{p}.weights.Regular]\n"
            f"shape = {self.regular_weight}\n"
            f"menu = 400\n"
            f"css = 400\n\n"
            f"[buildPlans.{p}.weights.Bold]\n"
            f"shape = {self.bold_weight}\n"
            f"menu = 700\n"
            f"css = 700\n\n"
            f"[buildPlans.{p}.slopes.Upright]\n"
            f"angle = 0\n"
            f'shape = "upright"\n'
            f'menu = "upright"\n'
            f'css = "normal"\n\n'
            f"[buildPlans.{p}.slopes.Italic]\n"
            f"angle = {self.italic_angle}\n"
            f'shape = "{self.italic_shape}"\n'
            f'menu = "italic"\n'
            f'css = "italic"\n\n'
            f"[buildPlans.{p}.variants.design]\n"
            f'zero = "{self.var_zero}"\n'
            f'one = "base"\n'
            f'eight = "{self.var_eight}"\n'
            f'capital-i = "short-serifed"\n'
            f'l = "tailed"\n'
            f'g = "{self.var_g}"\n'
            f'a = "{self.var_a}"\n'
            f'w = "{self.var_w}"\n'
            f'capital-w = "{self.var_w}"\n'
            f'percent = "{self.var_percent}"\n\n'
            f"[buildPlans.{p}.metricOverride]\n"
            f"cap = {self.cap}\n"
            f"ascender = {self.ascender}\n"
            f"xHeight = {self.x_height}\n"
            f"leading = {self.leading}\n"
            f"sb = {self.sb}\n"
            f"archDepth = {self.arch_depth}\n"
            f"smallArchDepth = {self.small_arch_depth}\n\n"
            f"[buildPlans.{p}.subset.include]\n"
            f"ranges = [\n{range_lines},\n]\n"
        )

    def param_hash(self, ranges: tuple[tuple[int, int], ...] = DEFAULT_TELEMETRY_RANGES) -> str:
        return hashlib.sha256(self.to_toml(ranges).encode("utf-8")).hexdigest()
