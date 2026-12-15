#!/usr/bin/env python3
"""
Phase 2 Full-Manifest Stress Test (592 active / 580 canonical codepoints).

Runs extract_strike_parallel at 12 px (headroom_px=3) and 32 px (headroom_px=8)
across all canonical active non-icon codepoints from docs/GLYPH_MANIFEST.md,
reports per-Unicode-block pass/fail totals to build/audit_full_manifest.json,
and renders 200x200 1-bit EPD hardware proof screens.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runner.binpack_engine import extract_strike_parallel
from runner.config import load_config
from runner.epd_audit import StrikeGlyph, render_epd_string


def _unicode_block(cp: int) -> str:
    if 0x0020 <= cp <= 0x007E:
        return "Basic Latin (ASCII)"
    if 0x00A0 <= cp <= 0x00FF:
        return "Latin-1 Supplement"
    if 0x0370 <= cp <= 0x03FF:
        return "Greek and Coptic"
    if 0x1D00 <= cp <= 0x1D7F:
        return "Phonetic Extensions"
    if 0x2070 <= cp <= 0x209F:
        return "Superscripts and Subscripts"
    if 0x2100 <= cp <= 0x214F:
        return "Letterlike Symbols"
    if 0x2190 <= cp <= 0x21FF:
        return "Arrows"
    if 0x2200 <= cp <= 0x22FF:
        return "Mathematical Operators"
    if 0x2300 <= cp <= 0x23FF:
        return "Miscellaneous Technical"
    if 0x27C0 <= cp <= 0x27EF:
        return "Misc Math Symbols-A"
    return "Other"


def _summarize_by_block(
    canonical_cps: list[int],
    glyphs: dict[str, StrikeGlyph],
) -> tuple[int, int, dict[str, dict[str, Any]]]:
    blocks: dict[str, dict[str, Any]] = {}
    total_pass = 0
    total_checked = 0

    for cp in canonical_cps:
        ch = chr(cp)
        blk = _unicode_block(cp)
        entry = blocks.setdefault(blk, {"total": 0, "passed": 0, "failed": 0, "failures": []})
        if ch in (" ", "\u00a0"):
            continue
        entry["total"] += 1
        total_checked += 1
        g = glyphs[ch]
        if not g.audit:
            entry["passed"] += 1
            total_pass += 1
        else:
            entry["failed"] += 1
            fmt = [
                f"CONFUSE({g.confused_with})" if f == "CONFUSE" and g.confused_with else f
                for f in g.audit
            ]
            entry["failures"].append({"cp": f"U+{cp:04X}", "char": ch, "flags": fmt})

    return total_pass, total_checked, blocks


def _save_manifest_12_proof(out_path: Path, g12: dict[str, StrikeGlyph]) -> None:
    epd = np.zeros((200, 200), dtype=bool)
    rows = [
        "MANIFEST 12PX +HR3",
        "0123456789 ABCDEFGHIJ",
        "abcdefghij klmnopqrst",
        "ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕ",
        "àáâãäåçèéêëìíîïñòóôõ",
        "23.5°C 48%RH ±0.1Ω",
        "ΔΣµπαβγδεθλμπσφψω",
        "←→↑↓↖↗↘↙ ≤≥≠≈∞∑√",
        "H1OS 160MHz 512KB OK",
    ]
    y = 4
    for r in rows:
        render_epd_string(epd, g12, r, x=4, y=y, gap_px=1)
        y += 20
    Image.fromarray(np.where(epd, 0, 255).astype(np.uint8), mode="L").save(out_path)


def _save_manifest_32_proof(out_path: Path, g32: dict[str, StrikeGlyph]) -> None:
    epd = np.zeros((200, 200), dtype=bool)
    rows = [
        "23.5°C",
        "48%RH",
        "±0.1Ω",
        "ÀÉÑÖÜ",
    ]
    y = 4
    for r in rows:
        render_epd_string(epd, g32, r, x=4, y=y, gap_px=2)
        y += 48
    Image.fromarray(np.where(epd, 0, 255).astype(np.uint8), mode="L").save(out_path)


def main() -> None:
    t0 = time.perf_counter()
    cfg = load_config(REPO_ROOT)
    active_cps = cfg.active_non_icon_codepoints()
    alias_map = cfg.alias_map()
    canonical_cps = [cp for cp in active_cps if cp not in alias_map]
    chars = [chr(cp) for cp in canonical_cps]

    g12 = extract_strike_parallel(REPO_ROOT, chars, cap_px=12, headroom_px=3)
    g32 = extract_strike_parallel(REPO_ROOT, chars, cap_px=32, headroom_px=8)
    for alias_cp, canon_cp in alias_map.items():
        alias_ch, canon_ch = chr(alias_cp), chr(canon_cp)
        if canon_ch in g12:
            g12[alias_ch] = g12[canon_ch]
        if canon_ch in g32:
            g32[alias_ch] = g32[canon_ch]
    elapsed = time.perf_counter() - t0

    p12, tot12, blk12 = _summarize_by_block(canonical_cps, g12)
    p32, tot32, blk32 = _summarize_by_block(canonical_cps, g32)

    report = {
        "elapsed_sec": round(elapsed, 2),
        "active_codepoints": len(active_cps),
        "canonical_codepoints": len(canonical_cps),
        "strikes": {
            "12px_hr3": {"passed": p12, "total": tot12, "blocks": blk12},
            "32px_hr8": {"passed": p32, "total": tot32, "blocks": blk32},
        },
    }
    out_json = REPO_ROOT / "build" / "audit_full_manifest.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    proof_dir = REPO_ROOT / "build" / "proofs"
    proof_dir.mkdir(parents=True, exist_ok=True)
    p12_png = proof_dir / "manifest_12_200x200.png"
    p32_png = proof_dir / "manifest_32_200x200.png"
    _save_manifest_12_proof(p12_png, g12)
    _save_manifest_32_proof(p32_png, g32)

    print(
        f"Full-manifest stress test ({len(active_cps)} active / {len(canonical_cps)} canonical) "
        f"finished in {elapsed:.2f}s"
    )
    print(f"  12px (headroom=3): {p12}/{tot12} PASS")
    for blk, stats in blk12.items():
        print(f"    - {blk:<28}: {stats['passed']:>3}/{stats['total']:<3} PASS")
    print(f"  32px (headroom=8): {p32}/{tot32} PASS")
    for blk, stats in blk32.items():
        print(f"    - {blk:<28}: {stats['passed']:>3}/{stats['total']:<3} PASS")
    print(f"Report: {out_json}")
    print(f"Proofs: {p12_png}, {p32_png}")


if __name__ == "__main__":
    main()
