# `SPEC-EPD-FONT-REM-000`: Formal Remediation Report & Action Plan Specification

**Document ID:** `SPEC-EPD-FONT-REM-000`
**Version:** `1.0.0`
**Target Subsystem:** `epd-font` Deterministic Master & Solver Remediation
**Callable Entrypoints:** `scripts\epd_font.bat rem-report` | `runner.reporting.generate_remediation_report` | `tools.agent.tools.epd_typography.generate_remediation_report_tool`

---

## 1. Purpose & Governance Invariants

This specification defines the mandatory structure for all **Remediation Reports** (`SPEC-EPD-FONT-REM-XXX`). Every remediation proposal must link directly to a companion Error Report (`ERR-EPD-FONT-XXX`) and uphold:
1. **Zero Character-Specific Bitmap Mutators:** No per-codepoint `if cp == ...` overrides or post-solve pixel patching.
2. **Golden Master First:** Geometric defects are fixed in `masters/` (`runner/preconditioner.py`) or `designspaces/` (`runner/designspace_gen.py`); solver upgrades in `runner/quantizer.py` must be strictly glyph-agnostic.

---

## 2. Mandatory Document Sections

| Section | Title | Required Content |
| :---: | :--- | :--- |
| **1** | **Document Control & Governance Invariants** | Spec ID, Format Spec (`SPEC-EPD-FONT-REM-000`), Companion Error Report ID, Timestamp, and Architectural Invariants. |
| **2** | **Executive Summary of Changes to Be Made** | Prioritized (`P0..PN`) table mapping each blocking error cluster to its current count, target module, mathematical/vector mechanism, and expected residual. |
| **3** | **Detailed Change Sections with Examples** | One numbered subsection per change (`3.1`, `3.2`, ...) containing Target Defect, Mathematical/Algorithmic Fix, and a concrete Python/config code example. |
| **4** | **Expected Quantitative Results & Acceptance Thresholds** | Side-by-side `Current` vs. `Target` table across `PRE-GATE-01..07` and `GATE-01..06`, with explicit numeric acceptance criteria. |
| **5** | **Conclusion & Hardware Sign-Off Protocol** | Engineering conclusion and physical Waveshare 1.54" V2 (`SSD1681`) + `build/proofs/` verification checklist. |
