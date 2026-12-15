"""Declarative configuration loader for SPEC-EPD-TILE-001 v2.0 (epd-font v4.0.0)."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def parse_range_list(ranges: list[str]) -> list[int]:
    """Expand hex/int range strings (e.g. '0x222D-0x2233', '0x22AA') into sorted codepoints."""
    cps: set[int] = set()
    for item in ranges:
        s = str(item).strip()
        if "-" in s:
            lo_s, hi_s = s.split("-", 1)
            cps.update(range(int(lo_s, 0), int(hi_s, 0) + 1))
        else:
            cps.add(int(s, 0))
    return sorted(cps)


@dataclass
class TileProjectConfig:
    repo_root: Path
    project: dict[str, Any]
    recipe: dict[str, Any]
    metrics: dict[str, Any]
    homoglyphs: dict[str, Any]
    icon_tiers: dict[str, Any]
    icon_fallbacks: dict[str, Any]
    tile_overrides: dict[str, Any]
    icons_cfg: dict[str, Any]
    excluded_codepoints: set[int]

    @property
    def scales(self) -> list[str]:
        return [str(s) for s in self.project.get("project", {}).get("scales", [])]

    @property
    def modifiers(self) -> list[str]:
        return [str(m) for m in self.project["variants"]["modifiers"]]

    @property
    def styles(self) -> list[str]:
        return [str(s) for s in self.project["variants"]["styles"]]

    @property
    def icon_sizes_px(self) -> list[int]:
        return [int(x) for x in self.project["project"]["icon_sizes_px"]]

    def alias_map(self) -> dict[int, int]:
        """Return mapping of aliased_cp -> canonical_cp."""
        out: dict[int, int] = {}
        for canon_hex, aliases in (self.homoglyphs.get("aliases") or {}).items():
            canon_cp = int(str(canon_hex), 0)
            for a_hex in aliases:
                out[int(str(a_hex), 0)] = canon_cp
        return out

    def anti_confusable_pairs(self) -> list[tuple[int, int]]:
        pairs: list[tuple[int, int]] = []
        for pair in self.homoglyphs.get("anti_confusable_pairs") or []:
            if len(pair) == 2:
                pairs.append((int(str(pair[0]), 0), int(str(pair[1]), 0)))
        return pairs

    def tabular_codepoints(self) -> set[int]:
        return {int(str(x), 0) for x in (self.metrics.get("tabular", {}).get("codepoints") or [])}

    def active_non_icon_codepoints(self) -> list[int]:
        """Parse docs/GLYPH_MANIFEST.md and subtract config/unicode_scope.json exclusions (580 active)."""
        manifest_path = self.repo_root / "docs" / "GLYPH_MANIFEST.md"
        if not manifest_path.is_file():
            raise FileNotFoundError(f"Missing {manifest_path}")
        txt = manifest_path.read_text(encoding="utf-8")
        found = {
            int(m, 16)
            for m in re.findall(r"^\| `U\+([0-9A-F]{4,6})` \| .*? \| .*? \| Yes \| (?:Yes|No) \|$", txt, re.MULTILINE)
        }
        return sorted(found - self.excluded_codepoints)

    def terminus_codepoints(self) -> set[int]:
        """Return subset of active non-icon codepoints supported by Terminus."""
        manifest_path = self.repo_root / "docs" / "GLYPH_MANIFEST.md"
        txt = manifest_path.read_text(encoding="utf-8")
        found = {
            int(m, 16)
            for m in re.findall(r"^\| `U\+([0-9A-F]{4,6})` \| .*? \| .*? \| Yes \| Yes \|$", txt, re.MULTILINE)
        }
        return found - self.excluded_codepoints

    def parse_icon_manifest(self) -> dict[str, dict[int, str]]:
        """Parse docs/ICON_MANIFEST.md into suite_key -> {cp: semantic_name}."""
        manifest_path = self.repo_root / "docs" / "ICON_MANIFEST.md"
        if not manifest_path.is_file():
            return {}
        txt = manifest_path.read_text(encoding="utf-8")
        suites: dict[str, dict[int, str]] = {
            "icon_fa7_solid": {},
            "icon_fa7_regular": {},
            "icon_lucide_regular": {},
            "icon_phosphor_regular": {},
            "icon_phosphor_bold": {},
            "icon_phosphor_fill": {},
            "icon_tabler_regular": {},
            "icon_tabler_filled": {},
        }
        current_sec = ""
        for line in txt.splitlines():
            if line.startswith("## "):
                current_sec = line
                continue
            if not line.startswith("| `U+"):
                continue
            m_fa7 = re.match(r"^\| `U\+([0-9A-F]{4,6})` \| (S|R|S, R) \| `([^`]+)` \|", line)
            if m_fa7 and "Font Awesome 7" in current_sec:
                cp = int(m_fa7.group(1), 16)
                styles = m_fa7.group(2)
                name = m_fa7.group(3)
                if "S" in styles:
                    suites["icon_fa7_solid"][cp] = name
                if "R" in styles:
                    suites["icon_fa7_regular"][cp] = name
                continue
            m_other = re.match(r"^\| `U\+([0-9A-F]{4,6})` \| `([^`]+)` \|", line)
            if m_other:
                cp = int(m_other.group(1), 16)
                name = m_other.group(2)
                if "Lucide" in current_sec:
                    suites["icon_lucide_regular"][cp] = name
                elif "Phosphor" in current_sec:
                    suites["icon_phosphor_regular"][cp] = name
                    suites["icon_phosphor_bold"][cp] = name
                    suites["icon_phosphor_fill"][cp] = name
                elif "Tabler Outline" in current_sec:
                    suites["icon_tabler_regular"][cp] = name
                elif "Tabler Filled" in current_sec:
                    suites["icon_tabler_filled"][cp] = name
        return suites

    def write_unified_icon_names(self) -> Path:
        """Write build/metadata/unified_icon_names.json from docs/ICON_MANIFEST.md."""
        parsed = self.parse_icon_manifest()
        vendor_map = {
            "icon_fa7": ["icon_fa7_solid", "icon_fa7_regular"],
            "icon_lucide": ["icon_lucide_regular"],
            "icon_phosphor": ["icon_phosphor_regular"],
            "icon_tabler": ["icon_tabler_regular"],
            "icon_tabler_filled": ["icon_tabler_filled"],
        }
        by_cp: dict[str, dict[str, str]] = {}
        by_name: dict[str, dict[str, str]] = {}
        for vendor, suite_keys in vendor_map.items():
            v_cp: dict[str, str] = {}
            v_nm: dict[str, str] = {}
            for sk in suite_keys:
                for cp, name in parsed.get(sk, {}).items():
                    cp_hex = f"0x{cp:04X}"
                    v_cp[cp_hex] = name
                    v_nm[name] = cp_hex
            by_cp[vendor] = v_cp
            by_name[vendor] = v_nm

        out_path = self.repo_root / "build" / "metadata" / "unified_icon_names.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"schema_version": "4.0.0", "by_codepoint": by_cp, "by_name": by_name}, indent=2),
            encoding="utf-8",
        )
        return out_path


def load_config(repo_root: Path | None = None) -> TileProjectConfig:
    """Load all SPEC-EPD-TILE-001 v2.0 configurations."""
    root = (repo_root or REPO_ROOT).resolve()
    cfg_dir = root / "config"
    with (cfg_dir / "project.toml").open("rb") as f:
        project = tomllib.load(f)

    recipe_path = cfg_dir / "recipe.yaml"
    recipe = yaml.safe_load(recipe_path.read_text(encoding="utf-8")) if recipe_path.is_file() else {}
    metrics_path = cfg_dir / "font_metrics.yaml"
    metrics = yaml.safe_load(metrics_path.read_text(encoding="utf-8")) if metrics_path.is_file() else {}
    homoglyphs = yaml.safe_load((cfg_dir / "homoglyph_aliases.yaml").read_text(encoding="utf-8"))
    icon_tiers = yaml.safe_load((cfg_dir / "icon_tiers.yaml").read_text(encoding="utf-8"))
    icon_fallbacks = yaml.safe_load((cfg_dir / "icon_fallback_map.yaml").read_text(encoding="utf-8"))
    overrides_path = cfg_dir / "tile_overrides.yaml"
    tile_overrides = (
        yaml.safe_load(overrides_path.read_text(encoding="utf-8")) if overrides_path.is_file() else {}
    )
    icons_cfg = yaml.safe_load((cfg_dir / "icons.yaml").read_text(encoding="utf-8"))

    scope_path = cfg_dir / "unicode_scope.json"
    excluded: set[int] = set()
    if scope_path.is_file():
        scope_data = json.loads(scope_path.read_text(encoding="utf-8"))
        excluded = set(parse_range_list(scope_data.get("excluded_ranges", [])))

    return TileProjectConfig(
        repo_root=root,
        project=project,
        recipe=recipe,
        metrics=metrics,
        homoglyphs=homoglyphs,
        icon_tiers=icon_tiers,
        icon_fallbacks=icon_fallbacks,
        tile_overrides=tile_overrides,
        icons_cfg=icons_cfg,
        excluded_codepoints=excluded,
    )
