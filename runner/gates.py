"""Virgin SPEC-EPD-FONT-OPT-002 Verification Gates (GATE-01 through GATE-06)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

from runner.config import ProjectConfig
from runner.hint_raster import CompiledStrike, RasterizedGlyph
from runner.math_psf import compute_psf_contrast_retention
from runner.terminus_icons import _bdf_rows_to_array, _parse_bdf_file

BASELINE_REF_CPS = (0x0048, 0x0049, 0x0045, 0x004C, 0x0054)  # H, I, E, L, T (flat baseline)


@dataclass
class GateResult:
    gate: str
    passed: bool
    detail: str
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass
class StrikeAudit:
    ppem: int
    modifier: str
    style: str
    symbol_name: str
    glyph_count: int
    passed: bool
    gates: list[GateResult]
    tier1_relaxed_count: int = 0
    psf_135um_ret_pct: float = 0.0
    psf_270um_ret_pct: float = 0.0


def _load_strike_from_bdf(cfg: ProjectConfig, mod: str, sty: str, p: int) -> CompiledStrike | None:
    sym_name = f"humid1_{mod}_{sty}_{p}" if mod.startswith("icon_") else f"humid1_font_epd_{mod}_{sty}_{p}"
    bdf_path = cfg.repo_root / "build" / "bdf" / f"{sym_name}.bdf"
    if not bdf_path.is_file():
        return None
    asc, desc, raw_glyphs = _parse_bdf_file(bdf_path)
    r_glyphs: list[RasterizedGlyph] = []
    for gid, rg in enumerate(sorted(raw_glyphs, key=lambda x: x["cp"]), start=1):
        bw, bh, ox, oy = rg["bbx"]
        arr = _bdf_rows_to_array(rg["rows"], bw, bh)
        adv_px = int(rg["dwidth"])
        r_glyphs.append(
            RasterizedGlyph(
                codepoint=int(rg["cp"]),
                glyph_id=gid,
                name=str(rg["name"]),
                adv_w_fp4=adv_px * 16,
                advance_px=adv_px,
                box_w=bw,
                box_h=bh,
                ofs_x=ox,
                ofs_y=oy,
                bitmap=arr,
            )
        )
    return CompiledStrike(
        ppem=p,
        modifier=mod,
        style=sty,
        symbol_name=sym_name,
        ttf_path=bdf_path,
        font_ascent=asc,
        font_descent=desc,
        line_height=asc + desc,
        base_line=desc,
        glyphs=r_glyphs,
        kern_pairs=[],
        fallback_symbol=None if mod.startswith("icon_") else f"humid1_icon_fa7_solid_{p}",
    )


def evaluate_virgin_strike(
    cfg: ProjectConfig,
    strike: CompiledStrike,
) -> StrikeAudit:
    """Evaluate GATE-01 through GATE-06 (SPEC-EPD-FONT-OPT-002 Section 4.1)."""
    q_path = cfg.repo_root / "build" / "metadata" / f"quantizer_audit_{strike.symbol_name}.json"
    q_glyphs: list[dict[str, Any]] = []
    if q_path.is_file():
        q_glyphs = json.loads(q_path.read_text(encoding="utf-8")).get("glyphs", [])

    gate_fails: dict[str, list[str]] = {f"GATE-0{i}": [] for i in range(1, 5)}
    tier1_cnt = 0
    for g in q_glyphs:
        if g.get("tier1_bold_relaxed"):
            tier1_cnt += 1
        for f in g.get("gate_failures", []):
            gid = f.split(" ")[0].strip()
            if gid in gate_fails:
                gate_fails[gid].append(str(g.get("glyph_name", "?")))

    gates: list[GateResult] = []
    for gid in ("GATE-01", "GATE-02", "GATE-03", "GATE-04"):
        bad = gate_fails[gid]
        ok = len(bad) == 0
        detail = f"0/{len(q_glyphs)} failed" if ok else f"{len(bad)}/{len(q_glyphs)} failed ({', '.join(bad[:6])})"
        gates.append(GateResult(gid, ok, detail, {"fail_count": len(bad), "samples": bad[:10]}))

    # GATE-05: Baseline Alignment (integer ofs_y == 0 on flat-baseline reference glyphs)
    gmap = {g.codepoint: g for g in strike.glyphs}
    if strike.modifier.startswith("icon_"):
        gates.append(GateResult("GATE-05", True, "N/A (icon)", {}))
    else:
        ofs_vals = {chr(cp): gmap[cp].ofs_y for cp in BASELINE_REF_CPS if cp in gmap}
        drift = (max(ofs_vals.values()) - min(ofs_vals.values())) if ofs_vals else 0
        max_abs = max((abs(v) for v in ofs_vals.values()), default=0)
        g5_ok = (drift == 0) and (max_abs == 0)
        gates.append(
            GateResult(
                "GATE-05",
                g5_ok,
                f"baseline_drift={drift}px, max_ofs_y={max_abs}px",
                {"ofs_y": ofs_vals, "drift": drift},
            )
        )

    # GATE-06: Monospace Invariance
    if strike.modifier != "mono":
        gates.append(GateResult("GATE-06", True, "N/A (non-mono)", {"std": 0.0}))
    else:
        advs = [g.advance_px for g in strike.glyphs if g.codepoint >= 0x0020]
        std_val = float(np.std(advs)) if advs else 0.0
        gates.append(
            GateResult(
                "GATE-06",
                std_val == 0.0,
                f"std(adv_w)={std_val:.4f} (adv={advs[0] if advs else 0}px)",
                {"std": std_val, "advance_px": advs[0] if advs else 0},
            )
        )

    ref_g = gmap.get(0x0048)
    p135 = compute_psf_contrast_retention(ref_g.bitmap, sigma_um=135.0)["retention_pct"] if ref_g else 0.0
    p270 = compute_psf_contrast_retention(ref_g.bitmap, sigma_um=270.0)["retention_pct"] if ref_g else 0.0

    return StrikeAudit(
        ppem=strike.ppem,
        modifier=strike.modifier,
        style=strike.style,
        symbol_name=strike.symbol_name,
        glyph_count=len(strike.glyphs),
        passed=all(g.passed for g in gates),
        gates=gates,
        tier1_relaxed_count=tier1_cnt,
        psf_135um_ret_pct=p135,
        psf_270um_ret_pct=p270,
    )


def run_audit_and_proofs(
    cfg: ProjectConfig,
    ppems: list[int] | None = None,
    modifiers: list[str] | None = None,
    styles: list[str] | None = None,
    emit_proofs: bool = True,
) -> bool:
    """Audit all built strikes against virgin GATE-01..06 and render visual proofs."""
    from runner.proofs import render_icon_strike_proofs, render_multifont_showcase, render_strike_proofs

    target_ppems = ppems or cfg.ppem_range
    target_mods = modifiers or list(cfg.project["variants"]["modifiers"])
    target_styles = styles or list(cfg.project["variants"]["styles"])

    audits: dict[tuple[int, str, str], StrikeAudit] = {}
    strikes_cache: dict[tuple[int, str, str], CompiledStrike] = {}

    for p in target_ppems:
        for mod in target_mods:
            for sty in target_styles:
                strike = _load_strike_from_bdf(cfg, mod, sty, p)
                if strike is None:
                    continue
                strikes_cache[(p, mod, sty)] = strike
                audits[(p, mod, sty)] = evaluate_virgin_strike(cfg, strike)

    if emit_proofs:
        for (p, mod, sty), strike in strikes_cache.items():
            render_strike_proofs(cfg, strike, audits[(p, mod, sty)])

    # Terminus exact-bitmap strikes
    if modifiers is None or "terminus" in modifiers:
        from runner.terminus_icons import build_terminus_strikes

        term_ppems = cfg.terminus_ppem_range if (ppems is None or ppems == cfg.ppem_range) else target_ppems
        for t_strike in build_terminus_strikes(cfg, term_ppems):
            t_aud = evaluate_virgin_strike(cfg, t_strike)
            audits[(t_strike.ppem, "terminus", t_strike.style)] = t_aud
            strikes_cache[(t_strike.ppem, "terminus", t_strike.style)] = t_strike
            if emit_proofs:
                render_strike_proofs(cfg, t_strike, t_aud)

    # Icon strikes
    if modifiers is None or any(m.startswith("icon_") for m in modifiers):
        from runner.terminus_icons import build_icon_strikes

        icon_strikes = build_icon_strikes(cfg, target_ppems)
        uni_path = cfg.repo_root / "build" / "metadata" / "unified_icon_names.json"
        uni_by_cp: dict[str, dict[str, str]] = {}
        if uni_path.is_file():
            uni_by_cp = json.loads(uni_path.read_text(encoding="utf-8")).get("by_codepoint", {})

        showcase_map: dict[str, CompiledStrike] = {s.symbol_name: s for s in strikes_cache.values()}
        for ic_s in icon_strikes:
            showcase_map[ic_s.symbol_name] = ic_s
            audits[(ic_s.ppem, ic_s.modifier, ic_s.style)] = evaluate_virgin_strike(cfg, ic_s)
            if emit_proofs:
                cat_key = "icon_tabler_filled" if (ic_s.modifier == "icon_tabler" and ic_s.style == "filled") else ic_s.modifier
                raw_map = uni_by_cp.get(cat_key, {})
                cp_names = {int(k, 0): str(v) for k, v in raw_map.items()}
                render_icon_strike_proofs(cfg, ic_s, cp_names)

        if emit_proofs and target_ppems == cfg.ppem_range:
            render_multifont_showcase(cfg, showcase_map)

    proof_root = cfg.repo_root / "build" / "proofs"
    proof_root.mkdir(parents=True, exist_ok=True)
    total = len(audits)
    passed_cnt = sum(1 for a in audits.values() if a.passed)
    all_ok = (total > 0) and (passed_cnt == total)

    report = {
        "spec": "SPEC-EPD-FONT-OPT-002",
        "total_strikes": total,
        "passed_strikes": passed_cnt,
        "failed_strikes": total - passed_cnt,
        "overall_status": "PASS" if all_ok else "FAIL",
        "strikes": [asdict(a) for a in sorted(audits.values(), key=lambda x: (x.ppem, x.modifier, x.style))],
    }
    (proof_root / "audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# EPD Bi-Level Typography Audit Report (`SPEC-EPD-FONT-OPT-002`)",
        "",
        f"- **Summary:** `{passed_cnt} / {total} PASS` ({total - passed_cnt} FAIL)",
        "",
        "| PPEM | Modifier | Style | Glyphs | GATE-01 | GATE-02 | GATE-03 | GATE-04 | GATE-05 | GATE-06 | Tier1_Relaxed | Status |",
        "| ---: | :--- | :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: | ---: | :---: |",
    ]
    for a in sorted(audits.values(), key=lambda x: (x.ppem, x.modifier, x.style)):
        g_map = {g.gate: ("PASS" if g.passed else f"FAIL({g.metrics.get('fail_count', 1)})") for g in a.gates}
        md_lines.append(
            f"| {a.ppem} | {a.modifier} | {a.style} | {a.glyph_count} | "
            f"{g_map.get('GATE-01', '-')} | {g_map.get('GATE-02', '-')} | "
            f"{g_map.get('GATE-03', '-')} | {g_map.get('GATE-04', '-')} | "
            f"{g_map.get('GATE-05', '-')} | {g_map.get('GATE-06', '-')} | "
            f"{a.tier1_relaxed_count} | **{'PASS' if a.passed else 'FAIL'}** |"
        )
    (proof_root / "AUDIT.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"[*] Virgin Audit Result: {passed_cnt}/{total} strikes PASSED -> build/proofs/AUDIT.md")
    if not all_ok:
        for a in audits.values():
            if not a.passed:
                bad = [f"{g.gate}({g.detail})" for g in a.gates if not g.passed]
                print(f"  [FAIL] {a.ppem}px {a.modifier} {a.style}: {'; '.join(bad)}")

    if emit_proofs:
        from scripts.collect_proof_sheets import collect_all_full_sheets

        collect_all_full_sheets(proof_root)
    return all_ok
