"""Donor Silhouette Rasterizer & Tiered Constraint Profile Router (SPEC-EPD-TILE-001 v2.0)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import skia
import ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from scipy.ndimage import label

from runner.ufo_utils import build_unicode_index

PROFILE_A_UNITS = {0x00B0, 0x0025, 0x2126, 0x0394, 0x03A3}  # °, %, Ω, Δ, Σ
PROFILE_A_OPS = {0x002B, 0x002D, 0x003D, 0x003C, 0x003E, 0x00B1, 0x00D7, 0x00F7}  # + - = < > ± × ÷
SMALL_PUNCTUATION = {0x002E, 0x002C, 0x003A, 0x003B, 0x0027, 0x0022, 0x0060, 0x00B4, 0x00A8, 0x00B8, 0x00B7}
SUPER_SUB_CPS = (
    set(range(0x1D62, 0x1D66))
    | set(range(0x2070, 0x209D))
    | {0x00B2, 0x00B3, 0x00B9, 0x00AA, 0x00BA}
)
DESCENDER_CPS = set("gjpqy,;ç") | {0x00E7, 0x00F0, 0x00FD, 0x00FE, 0x00FF, 0x03B2, 0x03B3, 0x03B6, 0x03B7, 0x03BC, 0x03BE, 0x03C1, 0x03C2, 0x03C6, 0x03C7, 0x03C8}


@dataclass(frozen=True)
class GlyphSpec:
    codepoint: int
    profile: str
    hm: int
    wm: int
    ofs_y_1x: int
    advance_px_1x: int
    is_tabular: bool = False


def assign_glyph_spec(
    cp: int,
    tabular_cps: set[int] | None = None,
    wide_grid: bool = False,
) -> GlyphSpec:
    """Route a Unicode codepoint to its Tiered Constraint Profile (A, B, or C) and macro-grid."""
    is_tab = cp in (tabular_cps or set())
    has_desc = cp in DESCENDER_CPS
    ofs_y = -2 if has_desc else 0

    if cp in SUPER_SUB_CPS:
        return GlyphSpec(codepoint=cp, profile="C", hm=3, wm=3, ofs_y_1x=4 if cp < 0x2080 else -2, advance_px_1x=8)
    if cp in SMALL_PUNCTUATION:
        hm = 3 if cp in (0x003A, 0x003B) else 2
        return GlyphSpec(codepoint=cp, profile="C", hm=hm, wm=2, ofs_y_1x=-2 if cp in (0x002C, 0x003B) else (6 if cp in (0x0027, 0x0022, 0x0060, 0x00B4, 0x00A8) else 0), advance_px_1x=6)

    is_profile_a = (
        (0x0030 <= cp <= 0x0039)
        or (0x0041 <= cp <= 0x005A)
        or cp in PROFILE_A_UNITS
        or cp in PROFILE_A_OPS
        or (0x2190 <= cp <= 0x2199)
    )
    if is_profile_a:
        # Tabular numerals lock normal drawn width to 3 macro-cols (6px) inside an 8px box + 2px sidebearing = 10px advance
        if is_tab:
            return GlyphSpec(codepoint=cp, profile="A", hm=5, wm=3, ofs_y_1x=0, advance_px_1x=10, is_tabular=True)
        wm = 5 if cp in (0x004D, 0x0057) else 4
        return GlyphSpec(codepoint=cp, profile="A", hm=5, wm=wm, ofs_y_1x=0, advance_px_1x=wm * 2 + 2)

    # Profile B: lowercase, Latin-1 accented, Greek, dense math operators
    hm = 6 if has_desc else (6 if cp >= 0x00C0 and cp <= 0x00FF and chr(cp).isupper() else 5)
    wm = 5 if wide_grid or cp in (0x006D, 0x0077, 0x00C6, 0x00E6) else 4
    return GlyphSpec(codepoint=cp, profile="B", hm=hm, wm=wm, ofs_y_1x=ofs_y, advance_px_1x=wm * 2 + 2)


class _SkiaPathPen:
    """Minimal fontTools pen adapter into skia.Path."""

    def __init__(self) -> None:
        self.path = skia.Path()

    def moveTo(self, pt: tuple[float, float]) -> None:
        self.path.moveTo(float(pt[0]), float(pt[1]))

    def lineTo(self, pt: tuple[float, float]) -> None:
        self.path.lineTo(float(pt[0]), float(pt[1]))

    def curveTo(self, *pts: tuple[float, float]) -> None:
        if len(pts) == 3:
            self.path.cubicTo(
                float(pts[0][0]), float(pts[0][1]),
                float(pts[1][0]), float(pts[1][1]),
                float(pts[2][0]), float(pts[2][1]),
            )

    def qCurveTo(self, *pts: tuple[float, float] | None) -> None:
        clean = [p for p in pts if p is not None]
        if len(clean) == 2:
            self.path.quadTo(float(clean[0][0]), float(clean[0][1]), float(clean[1][0]), float(clean[1][1]))
        elif len(clean) == 1:
            self.path.lineTo(float(clean[0][0]), float(clean[0][1]))

    def closePath(self) -> None:
        self.path.close()

    def endPath(self) -> None:
        pass


class DonorRasterizer:
    """Renders high-resolution donor silhouettes from preserved UFO 3 masters into target grids."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self._ufos: dict[str, tuple[ufoLib2.Font, dict[int, str]]] = {}

    def _get_ufo(self, rel_path: str) -> tuple[ufoLib2.Font, dict[int, str]]:
        if rel_path not in self._ufos:
            ufo = ufoLib2.Font.open(self.repo_root / rel_path)
            self._ufos[rel_path] = (ufo, build_unicode_index(ufo))
        return self._ufos[rel_path]

    def _find_glyph(self, cp: int, modifier: str = "sans") -> tuple[ufoLib2.Font, str] | None:
        order = [
            "masters/mono/EPDMono-Upright-A.ufoz" if modifier == "mono" else "masters/sans/EPDSans-Upright-Default.ufoz",
            "masters/symbols/Symbols-Regular.ufoz",
            "masters/terminus/ter-u16n.ufoz",
        ]
        for rel in order:
            ufo_path = self.repo_root / rel
            if not ufo_path.exists():
                ufo_path = self.repo_root / rel.replace(".ufoz", ".ufo")
                if not ufo_path.exists():
                    continue
                rel = rel.replace(".ufoz", ".ufo")
            ufo, idx = self._get_ufo(rel)
            if cp in idx:
                return ufo, idx[cp]
        return None

    def render_target_bitmap(
        self,
        cp: int,
        target_h: int,
        target_w: int,
        modifier: str = "sans",
        ofs_y_1x: int = 0,
        profile: str = "A",
    ) -> tuple[np.ndarray, int, int]:
        """
        Render donor UFO glyph onto a (target_h, target_w) bool array,
        returning (bitmap, expected_fg_components, expected_holes).
        """
        if cp == 0x0020 or cp == 0x00A0 or cp == 0x00AD:
            return np.zeros((target_h, target_w), dtype=bool), 0, 0

        found = self._find_glyph(cp, modifier=modifier)
        if found is None:
            return np.zeros((target_h, target_w), dtype=bool), 0, 0

        ufo, gname = found
        glyph = ufo[gname]
        rec = DecomposingRecordingPen(ufo)
        glyph.draw(rec)
        spen = _SkiaPathPen()
        rec.replay(spen)
        sk_path = spen.path
        bounds = sk_path.getBounds()
        if bounds.isEmpty():
            return np.zeros((target_h, target_w), dtype=bool), 0, 0

        # Render at 4x supersampled resolution and downsample by area coverage
        ss = 4
        hi_w = target_w * ss
        hi_h = target_h * ss
        surface = skia.Surface(hi_w, hi_h)
        canvas = surface.getCanvas()
        canvas.clear(skia.ColorWHITE)

        # Fit glyph cleanly inside target box; Profile C / micro-register scales against bounds.height()
        upm = float(ufo.info.unitsPerEm or 1000)
        cap_h = float(ufo.info.capHeight or 711)
        if profile == "C" or target_h <= 6:
            ref_h = max(float(bounds.height()), upm * 0.22)
            ref_w = max(float(bounds.width()), upm * 0.12)
        else:
            ref_h = max(cap_h, float(bounds.height()))
            ref_w = max(upm * 0.25, float(bounds.width()))
        scale_y = (hi_h * 0.90) / ref_h
        scale_x = (hi_w * 0.88) / ref_w
        scale = min(scale_x, scale_y)

        tx = (hi_w - bounds.width() * scale) * 0.5 - bounds.left() * scale
        ty = (hi_h + bounds.height() * scale) * 0.5 + bounds.top() * scale
        if ofs_y_1x < 0:
            ty = hi_h * 0.95 + bounds.top() * scale

        matrix = skia.Matrix()
        matrix.setTranslate(tx, ty)
        matrix.preScale(scale, -scale)
        transformed = skia.Path()
        sk_path.transform(matrix, transformed)

        paint = skia.Paint(Color=skia.ColorBLACK, AntiAlias=True, Style=skia.Paint.kFill_Style)
        canvas.drawPath(transformed, paint)

        arr = surface.toarray()  # RGBA uint8
        gray = arr[:, :, 0].astype(np.float32)  # 0 = black ink, 255 = white bg
        ink_hi = (255.0 - gray) / 255.0
        blocks = ink_hi.reshape(target_h, ss, target_w, ss).mean(axis=(1, 3))
        bmp = blocks >= 0.42
        if int(np.sum(bmp)) < max(2, target_h // 2):
            bmp = blocks >= 0.25

        # Count expected holes from the 4x supersampled donor mask so thin 10px strokes don't undercount
        hi_mask = ink_hi >= 0.50
        padded_hi_bg = np.pad(~hi_mask, 1, constant_values=True)
        _, hi_bg_cnt = label(padded_hi_bg, structure=[[1, 1, 1], [1, 1, 1], [1, 1, 1]])
        holes = max(0, int(hi_bg_cnt) - 1)

        _, fg_cnt = label(bmp, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
        return bmp, int(fg_cnt), holes
