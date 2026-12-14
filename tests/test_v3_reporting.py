"""Unit tests for formal Error Report and Remediation Report generators."""

from __future__ import annotations

from pathlib import Path

from runner.config import REPO_ROOT, load_config
from runner.reporting import generate_error_report, generate_remediation_report
from tools.agent.tools.epd_typography import generate_error_report_tool, generate_remediation_report_tool


def test_generate_error_report_sections(tmp_path: Path) -> None:
    cfg = load_config(REPO_ROOT)
    out = tmp_path / "ERR-TEST.md"
    written = generate_error_report(cfg, out_path=out, report_id="ERR-TEST-001")
    assert written == out
    txt = out.read_text(encoding="utf-8")
    for required in (
        "# ERR-TEST-001:",
        "## 1. Document Control & Baseline Metadata",
        "## 2. Full Processing Pipeline Architecture",
        "```mermaid",
        "## 3. Actual Mathematical Gate Conditions",
        "## 4. Multi-Dimensional Error Matrix",
        "### 4.1 Per-Strike Error Matrix",
        "### 4.2 Per-Unicode-Block Error Matrix",
        "### 4.3 Basic Latin",
        "## 5. Summary of Prevalent Blocking Errors",
    ):
        assert required in txt, f"Missing section: {required}"


def test_generate_remediation_report_sections(tmp_path: Path) -> None:
    cfg = load_config(REPO_ROOT)
    out = tmp_path / "REM-TEST.md"
    written = generate_remediation_report(cfg, out_path=out, spec_id="SPEC-TEST-REM-001", err_report_id="ERR-TEST-001")
    assert written == out
    txt = out.read_text(encoding="utf-8")
    for required in (
        "# SPEC-TEST-REM-001:",
        "## 1. Document Control & Governance Invariants",
        "## 2. Executive Summary of Changes to Be Made",
        "## 3. Detailed Change Sections with Examples",
        "```python",
        "## 4. Expected Quantitative Results & Acceptance Thresholds",
        "## 5. Conclusion & Hardware Sign-Off Protocol",
    ):
        assert required in txt, f"Missing section: {required}"


def test_agent_tool_wrappers(tmp_path: Path) -> None:
    res_err = generate_error_report_tool(
        workspace_dir=str(REPO_ROOT),
        report_id="ERR-TOOL-001",
        out_path=tmp_path / "err_tool.md",
    )
    assert Path(res_err["output_path"]).is_file()
    res_rem = generate_remediation_report_tool(
        workspace_dir=str(REPO_ROOT),
        spec_id="REM-TOOL-001",
        err_report_id="ERR-TOOL-001",
        out_path=tmp_path / "rem_tool.md",
    )
    assert Path(res_rem["output_path"]).is_file()
