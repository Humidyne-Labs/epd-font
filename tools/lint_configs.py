#!/usr/bin/env python3
"""
Config & Master Inventory Linter for SPEC-EPD-TILE-001 v2.0 (epd-font v4.0.0).

Validates:
  1. All files under config/ parse cleanly (.yaml/.yml, .json, .toml).
  2. Zero legacy v3 spec identifiers (SPEC-EPD-FONT-REM-003, SPEC-EPD-FONT-001) in config/.
  3. All master .ufoz paths referenced in config/icons.yaml exist on disk.
  4. Exact virgin master inventory in masters/sans/ (4), masters/mono/ (6), and
     masters/symbols/ (1) with no stale legacy .ufoz archives left behind.
  5. Every virgin .ufoz master has valid fontinfo metrics (unitsPerEm > 0,
     capHeight > 0, xHeight > 0, ascender > 0, descender < 0).
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

import ufoLib2
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"
MASTERS_DIR = REPO_ROOT / "masters"

EXPECTED_CONFIG_FILES = frozenset(
    {
        "homoglyph_aliases.yaml",
        "icon_fallback_map.yaml",
        "icon_tiers.yaml",
        "icons.yaml",
        "project.toml",
        "unicode_scope.json",
    }
)

LEGACY_SPEC_IDS = (
    "SPEC-EPD-FONT-REM-003",
    "SPEC-EPD-FONT-001",
)

EXPECTED_SANS_MASTERS = frozenset(
    {
        "EPDSans-Upright-Default.ufoz",
        "EPDSans-Upright-Bold.ufoz",
        "EPDSans-Italic-Default.ufoz",
        "EPDSans-Italic-Bold.ufoz",
    }
)

EXPECTED_MONO_MASTERS = frozenset(
    {
        "EPDMono-Upright-A.ufoz",
        "EPDMono-Upright-B.ufoz",
        "EPDMono-Upright-C.ufoz",
        "EPDMono-Italic-A.ufoz",
        "EPDMono-Italic-B.ufoz",
        "EPDMono-Italic-C.ufoz",
    }
)

EXPECTED_SYMBOLS_MASTERS = frozenset({"Symbols-Regular.ufoz"})


def _parse_config_file(path: Path) -> Any:
    raw = path.read_text(encoding="utf-8")
    if path.suffix in {".yaml", ".yml"}:
        return yaml.safe_load(raw)
    if path.suffix == ".json":
        return json.loads(raw)
    if path.suffix == ".toml":
        return tomllib.loads(raw)
    raise ValueError(f"Unsupported config file extension: {path.name}")


def _check_icon_paths(icons_cfg: Any, errors: list[str]) -> None:
    if not isinstance(icons_cfg, dict):
        errors.append("config/icons.yaml did not parse to a mapping")
        return

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for v in node.values():
                _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)
        elif isinstance(node, str) and node.endswith((".ufoz", ".ufo")):
            target = REPO_ROOT / node
            if not target.exists():
                errors.append(f"config/icons.yaml references missing master: {node}")

    _walk(icons_cfg)


def _check_master_group(
    subdir: str,
    expected: frozenset[str],
    errors: list[str],
    checked_paths: list[Path],
) -> None:
    group_dir = MASTERS_DIR / subdir
    if not group_dir.is_dir():
        errors.append(f"Missing master directory: masters/{subdir}")
        return

    actual = {p.name for p in group_dir.glob("*.ufoz")}
    extra = sorted(actual - expected)
    missing = sorted(expected - actual)
    if extra:
        errors.append(f"Stale/unlisted .ufoz in masters/{subdir}/: {extra}")
    if missing:
        errors.append(f"Missing expected .ufoz in masters/{subdir}/: {missing}")

    for name in sorted(actual & expected):
        checked_paths.append(group_dir / name)


def _check_virgin_metrics(path: Path, errors: list[str]) -> None:
    rel = str(path.relative_to(REPO_ROOT)).replace("\\", "/")
    ufo = ufoLib2.Font.open(path)
    try:
        info = ufo.info
        upm = info.unitsPerEm
        cap = info.capHeight
        xh = info.xHeight
        asc = info.ascender
        desc = info.descender
    finally:
        if hasattr(ufo, "close"):
            ufo.close()

    if upm is None or upm <= 0:
        errors.append(f"{rel}: invalid unitsPerEm={upm}")
    if cap is None or cap <= 0:
        errors.append(f"{rel}: invalid capHeight={cap}")
    if xh is None or xh <= 0:
        errors.append(f"{rel}: invalid xHeight={xh}")
    if asc is None or asc <= 0:
        errors.append(f"{rel}: invalid ascender={asc}")
    if desc is None or desc >= 0:
        errors.append(f"{rel}: invalid descender={desc}")


def main() -> None:
    errors: list[str] = []
    parsed_configs: dict[str, Any] = {}

    cfg_files = sorted(p for p in CONFIG_DIR.iterdir() if p.is_file())
    actual_cfg_names = {p.name for p in cfg_files}
    extra_cfgs = sorted(actual_cfg_names - EXPECTED_CONFIG_FILES)
    missing_cfgs = sorted(EXPECTED_CONFIG_FILES - actual_cfg_names)
    if extra_cfgs:
        errors.append(f"Legacy/unlisted file(s) in config/: {extra_cfgs}")
    if missing_cfgs:
        errors.append(f"Missing expected config file(s) in config/: {missing_cfgs}")

    for cfg_path in cfg_files:
        raw_text = cfg_path.read_text(encoding="utf-8")
        for legacy_id in LEGACY_SPEC_IDS:
            if legacy_id in raw_text:
                errors.append(f"config/{cfg_path.name} contains legacy spec_id '{legacy_id}'")
        try:
            parsed_configs[cfg_path.name] = _parse_config_file(cfg_path)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"config/{cfg_path.name} failed to parse: {exc}")

    if "icons.yaml" in parsed_configs:
        _check_icon_paths(parsed_configs["icons.yaml"], errors)

    virgin_paths: list[Path] = []
    _check_master_group("sans", EXPECTED_SANS_MASTERS, errors, virgin_paths)
    _check_master_group("mono", EXPECTED_MONO_MASTERS, errors, virgin_paths)
    _check_master_group("symbols", EXPECTED_SYMBOLS_MASTERS, errors, virgin_paths)

    for vp in virgin_paths:
        _check_virgin_metrics(vp, errors)

    print(
        f"Config & Master Lint: {len(cfg_files)} config files, "
        f"{len(virgin_paths)} virgin masters checked, {len(errors)} error(s)"
    )
    if errors:
        for err in errors:
            print(f"  ERR: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
