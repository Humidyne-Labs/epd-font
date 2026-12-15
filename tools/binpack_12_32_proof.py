#!/usr/bin/env python3
"""
Hybrid SDF + Dual-Bin CP-SAT Alphanumeric Proof Driver (12–40 px Modular Ladder).

Uses runner.binpack_engine (parallelized ProcessPoolExecutor) and runner.epd_audit
to extract and audit the 62-glyph alphanumeric core across:
  - 12 px (normal, bold, italic)
  - 16 px (normal)
  - 20 px, 24 px, 32 px (4 px stems), and 40 px (normal)
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runner.binpack_engine import extract_strike_parallel, strike_to_yaml_dict, summarize_strike
from runner.epd_audit import StrikeGlyph, blit_anatomy, blit_bitmap, render_epd_string

SPECIMEN_CHARS: list[str] = (
    [" "]
    + [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    + [chr(c) for c in range(ord("a"), ord("z") + 1)]
    + [chr(c) for c in range(ord("0"), ord("9") + 1)]
)


def build_12px_screen(g12: dict[str, StrikeGlyph]) -> np.ndarray:
    epd = np.zeros((200, 200), dtype=bool)
    epd[0:17, 0:200] = True
    render_epd_string(epd, g12, "ALNUM 12PX 188DPI", 3, 2, gap_px=2, invert_bg=True)
    lines = [
        "0123456789 ABCDEFGHI",
        "KLMNOPQRSTUVWXYZ",
        "abcdefghijklm nopqrst",
        "uvwxyz 160MHz LOAD",
        "The quick brown fox",
        "jumps over a lazy dog",
        "BAT 418V 94PCT CHG",
        "RAM 148 512 KB 29PCT",
        "GPS 4000N 08268W ALT",
        "SYS OK 0x00 READY",
    ]
    y = 20
    for line in lines:
        render_epd_string(epd, g12, line, 2, y, gap_px=2)
        y += 18
    return epd


def build_32px_screen(
    g12: dict[str, StrikeGlyph],
    g12_bold: dict[str, StrikeGlyph],
    g12_italic: dict[str, StrikeGlyph],
    g32: dict[str, StrikeGlyph],
) -> np.ndarray:
    epd = np.zeros((200, 200), dtype=bool)
    render_epd_string(epd, g32, "248C", 4, 4, gap_px=4)
    render_epd_string(epd, g32, "805R", 4, 48, gap_px=4)
    render_epd_string(epd, g32, "H1OS", 4, 92, gap_px=4)
    render_epd_string(epd, g12, "12px NORM 01234567", 4, 140, gap_px=2)
    render_epd_string(epd, g12_bold, "12px BOLD 01234567", 4, 158, gap_px=2)
    render_epd_string(epd, g12_italic, "12px ITAL The quick", 4, 178, gap_px=2)
    return epd


def build_ladder_screen(strikes: dict[int, dict[str, StrikeGlyph]]) -> np.ndarray:
    epd = np.zeros((200, 200), dtype=bool)
    render_epd_string(epd, strikes[12], "12px H1OS 0123456789", 4, 2, gap_px=2)
    render_epd_string(epd, strikes[16], "16px H1OS 248C", 4, 20, gap_px=2)
    render_epd_string(epd, strikes[20], "20px H1OS 24", 4, 44, gap_px=3)
    render_epd_string(epd, strikes[24], "24px 805R", 4, 72, gap_px=3)
    render_epd_string(epd, strikes[32], "32px 248", 4, 104, gap_px=4)
    render_epd_string(epd, strikes[40], "40px 80", 4, 148, gap_px=4)
    return epd


def main() -> None:
    t0 = time.perf_counter()
    out_dir = REPO_ROOT / "build" / "proofs"
    out_dir.mkdir(parents=True, exist_ok=True)

    g12 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=12)
    g12_bold = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=12, bold=True)
    g12_italic = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=12, italic=True)
    g16 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=16)
    g20 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=20)
    g24 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=24)
    g32 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=32)
    g40 = extract_strike_parallel(REPO_ROOT, SPECIMEN_CHARS, cap_px=40)

    elapsed = time.perf_counter() - t0
    font_sm = ImageFont.load_default()
    non_space = [c for c in SPECIMEN_CHARS if c != " "]

    width, height = 1860, 2350
    img = Image.new("RGB", (width, height), (28, 30, 34))
    draw = ImageDraw.Draw(img)

    draw.text(
        (24, 16),
        f"HYBRID SDF + PARALLEL DUAL-BIN PROOF ({len(non_space)} ALNUM GLYPHS x 8 STRIKES IN {elapsed:.2f}s)",
        fill=(245, 200, 75),
        font=font_sm,
    )
    draw.text(
        (24, 34),
        "Decoupled micro (<20px, 75th%) & display (>=20px, ridge-median, 4px @32px) | Gold=InkBox | Cyan=CounterBox | Green=1px Plug",
        fill=(180, 185, 195),
        font=font_sm,
    )

    # PANEL 1: 10 Showcase Alignments (12px anatomy + 32px)
    draw.text((24, 58), "PANEL 1: 12PX DUAL-BIN ANATOMY & 32PX (4PX STEM) DISPLAY SHOWCASE", fill=(240, 240, 240), font=font_sm)
    showcase = ["A", "B", "O", "S", "0", "4", "8", "e", "a", "m"]
    px0, py0 = 24, 78
    for idx, ch in enumerate(showcase):
        bx = px0 + idx * 182
        s12, s32 = g12[ch], g32[ch]
        draw.rectangle([bx, py0, bx + 174, py0 + 210], fill=(40, 43, 49), outline=(70, 74, 82))
        draw.text((bx + 6, py0 + 4), f"{ch} t12={s12.fit.t_native_px} P:{len(s12.plugs_1px)}", fill=(245, 200, 75), font=font_sm)
        draw.text((bx + 6, py0 + 18), f"t32={s32.fit.t_native_px} d32={s32.fit.delta_px:+.2f}", fill=(150, 215, 255), font=font_sm)
        blit_anatomy(img, s12, bx + 10, py0 + 36, zoom=6)
        blit_bitmap(img, s32.bmp, bx + 10, py0 + 132, zoom=1, fg=(240, 240, 240), bg=(24, 26, 30))

    # PANEL 2: 62-Glyph Specimen Matrix (12px @ 4x, 32px @ 2x)
    sy = 304
    draw.text((24, sy), "PANEL 2: 62-GLYPH ALPHANUMERIC MATRIX & 7-GATE AUDIT (12px & 32px)", fill=(240, 240, 240), font=font_sm)
    sy += 20

    for label_str, gmap, zoom in [("12px (15px box)", g12, 4), ("32px (40px box, 4px stem)", g32, 2)]:
        draw.text((24, sy), f"Strike {label_str} ({zoom}x zoom):", fill=(150, 215, 255), font=font_sm)
        sy += 16
        gx = 24
        max_h = max(gmap[c].height for c in non_space)
        row_h = max_h * zoom + 20
        for ch in non_space:
            g = gmap[ch]
            slot_w = max(g.width * zoom + 12, 46)
            if gx + slot_w > width - 24:
                gx = 24
                sy += row_h + 6
            blit_bitmap(img, g.bmp, gx, sy, zoom=zoom)
            if not g.audit:
                badge, b_color = "OK", (90, 210, 120)
            else:
                fmt = [
                    f"CONFUSE({g.confused_with})" if f == "CONFUSE" and g.confused_with else f
                    for f in g.audit
                ]
                badge, b_color = ",".join(fmt), (255, 85, 85)
            draw.text((gx, sy + g.height * zoom + 2), f"{ch}:{badge}", fill=b_color, font=font_sm)
            gx += slot_w
        sy += row_h + 16

    # PANEL 3: 200x200 Hardware Previews
    epd_12 = build_12px_screen(g12)
    epd_32 = build_32px_screen(g12, g12_bold, g12_italic, g32)
    epd_ladder = build_ladder_screen({12: g12, 16: g16, 20: g20, 24: g24, 32: g32, 40: g40})

    p12_path = out_dir / "binpack_12_200x200.png"
    p32_path = out_dir / "binpack_32_200x200.png"
    plad_path = out_dir / "binpack_ladder_200x200.png"
    proof_path = out_dir / "binpack_12_32_proof.png"
    yaml_path = out_dir / "binpack_12_32_glyphs.yaml"

    Image.fromarray((~epd_12).astype(np.uint8) * 255, mode="L").convert("1").save(p12_path)
    Image.fromarray((~epd_32).astype(np.uint8) * 255, mode="L").convert("1").save(p32_path)
    Image.fromarray((~epd_ladder).astype(np.uint8) * 255, mode="L").convert("1").save(plad_path)

    py_epd = sy + 10
    needed_h = py_epd + 650
    if needed_h > height:
        expanded = Image.new("RGB", (width, needed_h), (28, 30, 34))
        expanded.paste(img, (0, 0))
        img = expanded
        draw = ImageDraw.Draw(img)

    draw.text(
        (24, py_epd),
        "PANEL 3: 200x200 EPD SIMULATIONS (Left: 12px 1:1 & 3x | Right: 32px 4px-stem + 12px Normal/Bold/Italic 1:1 & 3x)",
        fill=(240, 240, 240),
        font=font_sm,
    )
    blit_bitmap(img, epd_12, 24, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_12, 240, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_32, 880, py_epd + 22, zoom=1, fg=(12, 12, 12), bg=(236, 234, 224))
    blit_bitmap(img, epd_32, 1096, py_epd + 22, zoom=3, fg=(12, 12, 12), bg=(236, 234, 224))

    img = img.crop((0, 0, width, py_epd + 640))
    img.save(proof_path)

    y12 = strike_to_yaml_dict(g12)
    y12b = strike_to_yaml_dict(g12_bold)
    y12i = strike_to_yaml_dict(g12_italic)
    y32 = strike_to_yaml_dict(g32)
    yaml_report: dict[str, Any] = {
        k: {"12px": y12[k], "12px_bold": y12b[k], "12px_italic": y12i[k], "32px": y32[k]}
        for k in y12
    }
    with yaml_path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(yaml_report, fh, allow_unicode=True, sort_keys=False)

    print(f"Parallel hybrid extraction (8 strikes x {len(SPECIMEN_CHARS)} glyphs) finished in {elapsed:.2f}s")
    for name, smap in [
        ("12px normal", g12),
        ("12px bold", g12_bold),
        ("12px italic", g12_italic),
        ("16px normal", g16),
        ("20px normal", g20),
        ("24px normal", g24),
        ("32px normal", g32),
        ("40px normal", g40),
    ]:
        passed, total, fails = summarize_strike(smap)
        print(f"  {name:<12}: {passed}/{total} PASS | fails={fails}")


if __name__ == "__main__":
    main()
