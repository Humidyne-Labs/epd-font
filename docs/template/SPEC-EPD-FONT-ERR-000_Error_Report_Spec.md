# `SPEC-EPD-FONT-ERR-000`: Formal Error & Issues Matrix Report Specification

**Document ID:** `SPEC-EPD-FONT-ERR-000`
**Version:** `1.0.0`
**Target Subsystem:** `epd-font` Telemetry, Gate Auditing & Diagnostic Reporting
**Callable Entrypoints:** `scripts\epd_font.bat error-report` | `runner.reporting.generate_error_report` | `tools.agent.tools.epd_typography.generate_error_report_tool`

---

## 1. Purpose & Scope

This specification defines the mandatory structure, data bindings, and formatting invariants for all **Error & Issues Matrix Reports** (`ERR-EPD-FONT-XXX`) generated for `epd-font`. Every report must be machine-synthesized from persisted build artifacts (`masters/precondition_manifest.json`, `build/proofs/audit_report.json`, and `build/metadata/quantizer_audit_*.json`) with zero fabricated numbers.

---

## 2. Mandatory Document Sections

| Section | Title | Required Content |
| :---: | :--- | :--- |
| **1** | **Document Control & Baseline Metadata** | Report ID, Spec ID (`SPEC-EPD-FONT-ERR-000`), Timestamp, Branch, Rollback Archive path, `PRE-GATE-01..07` summary, and `GATE-01..04` overall pass/fail counts. |
| **2** | **Full Processing Pipeline Architecture** | Mermaid `graph TD;` flowchart showing Stage P0–P5, Stage 0–1, and Stage 2–4, paired with a module-to-gate mapping table. |
| **3** | **Actual Mathematical Gate Conditions** | Explicit pass/fail predicates and failure codes for `PRE-GATE-01..07` and `GATE-01..06`. |
| **4** | **Multi-Dimensional Error Matrix** | (4.1) Per-Strike table, (4.2) Per-Unicode-Block table, (4.3) Verbatim Basic Latin (`0x0020–0x007E`) failure ledger, and (4.4) Gate & Failure Sub-Mode distribution table. |
| **5** | **Summary of Prevalent Blocking Errors** | Ranked list of blocking error clusters ordered by failure count, showing share %, top offending glyphs, and affected strikes. |

---

## 3. Formatting & Compliance Rules

1. **Strict GFM Compliance:** Follow `gfm` skill rules (`graph TD;` with alphanumeric subgraph IDs, quoted ASCII labels, column-0 multi-line `$$` MathJax blocks if used, and canonical `> [!TYPE]` alerts).
2. **Empirical Ground Truth:** Every count, percentage, and glyph name must originate directly from JSON telemetry files in `masters/` and `build/`.
