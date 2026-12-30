"""Strict boundary configuration loaders for H1OS v5.0.0 font pack JSON manifests."""

from __future__ import annotations

__all__ = [
    "REQUIRED_STYLES",
    "VALID_STRIKE_SOURCES",
    "ConfigError",
    "ConfigFileNotFoundError",
    "HardwareConfig",
    "IconGlyphSpec",
    "IconSuiteConfig",
    "IconsManifestConfig",
    "IosevkaMasterConfig",
    "PackConfig",
    "PackOutputConfig",
    "StrikeConfig",
    "StrikeSource",
    "load_hardware_config",
    "load_icons_config",
    "load_pack_config",
    "resolve_repo_root",
]

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, cast

if TYPE_CHECKING:
    from pathlib import Path

StrikeSource = Literal["iosevka", "bdf", "icons"]
VALID_STRIKE_SOURCES: frozenset[str] = frozenset({"iosevka", "bdf", "icons"})
REQUIRED_STYLES: tuple[str, ...] = ("Regular", "Bold", "Italic")


class ConfigFileNotFoundError(FileNotFoundError):
    """Raised when a required JSON configuration manifest cannot be found on disk."""

    def __init__(self, path: Path) -> None:
        """Initialize the error with the missing configuration file path."""
        super().__init__(f"Configuration file not found: {path}")


class ConfigError(ValueError):
    """Raised when a pack, hardware, or icon JSON manifest is missing required fields or invalid."""

    @classmethod
    def unknown_suite(cls, suite_id: str) -> ConfigError:
        """Build an error for an unrecognized icon suite identifier."""
        return cls(f"Unknown icon suite_id {suite_id!r} in icons manifest")

    @classmethod
    def malformed_json(cls, path: Path, exc: Exception) -> ConfigError:
        """Build an error for a JSON manifest that failed to parse."""
        return cls(f"Malformed JSON in {path}: {exc}")

    @classmethod
    def expected_object(cls, path: Path) -> ConfigError:
        """Build an error when a JSON manifest root is not an object."""
        return cls(f"Expected top-level JSON object in {path}")

    @classmethod
    def invalid_field(cls, ctx: str, detail: str) -> ConfigError:
        """Build an error for a missing or invalid configuration field."""
        return cls(f"{ctx}: {detail}")


@dataclass(frozen=True, slots=True)
class PackOutputConfig:
    """Output paths, C header names, and symbol prefix for an emitted font pack."""

    symbol_prefix: str
    primary_header: str
    compat_header: str
    dist_dir: str


@dataclass(frozen=True, slots=True)
class IosevkaMasterConfig:
    """Metadata and license provenance for the Iosevka master font plan."""

    plan_name: str
    spdx_license: str
    license_file: str


@dataclass(frozen=True, slots=True)
class StrikeConfig:
    """Configured strike family, source backend, style, and pixel sizes."""

    family: str
    source: StrikeSource
    style: str
    sizes: tuple[int, ...]
    bdf_path: str | None = None
    suite_id: str | None = None
    spdx_license: str | None = None
    license_file: str | None = None


@dataclass(frozen=True, slots=True)
class PackConfig:
    """Validated top-level pack build manifest loaded from epd_font_v5.json."""

    schema_version: str
    pack_id: str
    spdx_license: str
    project_license_file: str
    hardware_config: str
    icons_config: str
    output: PackOutputConfig
    iosevka_master: IosevkaMasterConfig
    anisotropic_kx_8x: dict[str, int]
    strikes: tuple[StrikeConfig, ...]
    semantic_roles: dict[str, str]


@dataclass(frozen=True, slots=True)
class HardwareConfig:
    """Target microcontroller hardware identity and flash .rodata budget."""

    schema_version: str
    hw_id: str
    chip: str
    flash_budget_bytes: int


@dataclass(frozen=True, slots=True)
class IconGlyphSpec:
    """Single icon codepoint, semantic identifier, and optional donor font override."""

    codepoint: int
    name: str
    font_path: str | None = None


@dataclass(frozen=True, slots=True)
class IconSuiteConfig:
    """Icon font source, license metadata, and glyph list for one icon suite."""

    id: str
    family: str
    style: str
    font_path: str
    spdx_license: str
    license_file: str
    prefix: str
    glyphs: tuple[IconGlyphSpec, ...]


@dataclass(frozen=True, slots=True)
class IconsManifestConfig:
    """Validated icons manifest containing all configured icon suites."""

    schema_version: str
    suites: tuple[IconSuiteConfig, ...]

    def suite_by_id(self, suite_id: str) -> IconSuiteConfig:
        """Return the icon suite matching suite_id or raise ConfigError."""
        for suite in self.suites:
            if suite.id == suite_id:
                return suite
        raise ConfigError.unknown_suite(suite_id)


def _load_json_object(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ConfigFileNotFoundError(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError.malformed_json(path, exc) from exc
    if not isinstance(raw, dict):
        raise ConfigError.expected_object(path)
    return raw


def _req_str(obj: dict[str, Any], key: str, ctx: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ConfigError.invalid_field(ctx, f"missing or empty string key {key!r}")
    return val


def _opt_str(obj: dict[str, Any], key: str, ctx: str) -> str | None:
    if key not in obj or obj[key] is None:
        return None
    return _req_str(obj, key, ctx)


def _req_int(obj: dict[str, Any], key: str, ctx: str, *, min_value: int = 0) -> int:
    val = obj.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or val < min_value:
        raise ConfigError.invalid_field(
            ctx, f"key {key!r} must be an integer >= {min_value}"
        )
    return val


def _req_dict(obj: dict[str, Any], key: str, ctx: str) -> dict[str, Any]:
    val = obj.get(key)
    if not isinstance(val, dict):
        raise ConfigError.invalid_field(ctx, f"missing or non-object key {key!r}")
    return val


def _req_list(obj: dict[str, Any], key: str, ctx: str) -> list[Any]:
    val = obj.get(key)
    if not isinstance(val, list) or not val:
        raise ConfigError.invalid_field(ctx, f"missing or empty list key {key!r}")
    return val


def _parse_strike(raw: Any, ctx: str) -> StrikeConfig:
    if not isinstance(raw, dict):
        raise ConfigError.invalid_field(ctx, "strike entry must be an object")
    source_raw = _req_str(raw, "source", ctx)
    if source_raw not in VALID_STRIKE_SOURCES:
        raise ConfigError.invalid_field(
            ctx, f"unsupported strike source {source_raw!r}"
        )
    source = cast("StrikeSource", source_raw)

    sizes_raw = _req_list(raw, "sizes", ctx)
    sizes: list[int] = []
    for sz in sizes_raw:
        if isinstance(sz, bool) or not isinstance(sz, int) or sz <= 0:
            raise ConfigError.invalid_field(
                ctx, f"strike size {sz!r} must be a positive integer"
            )
        sizes.append(sz)

    bdf_path = _req_str(raw, "bdf_path", ctx) if source == "bdf" else None
    spdx_license = _req_str(raw, "spdx_license", ctx) if source == "bdf" else None
    license_file = _req_str(raw, "license_file", ctx) if source == "bdf" else None
    suite_id = _req_str(raw, "suite_id", ctx) if source == "icons" else None

    return StrikeConfig(
        family=_req_str(raw, "family", ctx),
        source=source,
        style=_req_str(raw, "style", ctx),
        sizes=tuple(sizes),
        bdf_path=bdf_path,
        suite_id=suite_id,
        spdx_license=spdx_license,
        license_file=license_file,
    )


def resolve_repo_root(config_path: Path) -> Path:
    """Resolve the repository root deterministically from a pack config path."""
    resolved = config_path.resolve()
    parent = resolved.parent
    if parent.name == "config":
        return parent.parent
    for candidate in (parent, *parent.parents):
        if (candidate / "pyproject.toml").is_file() or (
            candidate / "LICENSE"
        ).is_file():
            return candidate
    return parent


def load_pack_config(path: Path) -> PackConfig:
    """Parse and validate config/epd_font_v5.json at the system boundary."""
    ctx = str(path)
    raw = _load_json_object(path)
    out_raw = _req_dict(raw, "output", ctx)
    ios_raw = _req_dict(raw, "iosevka_master", ctx)
    kx_raw = _req_dict(raw, "anisotropic_kx_8x", ctx)
    roles_raw = _req_dict(raw, "semantic_roles", ctx)

    anisotropic_kx: dict[str, int] = {}
    for style_name in REQUIRED_STYLES:
        anisotropic_kx[style_name] = _req_int(
            kx_raw, style_name, f"{ctx}.anisotropic_kx_8x", min_value=0
        )

    semantic_roles: dict[str, str] = {}
    for role, target in roles_raw.items():
        if (
            not isinstance(role, str)
            or not isinstance(target, str)
            or not target.strip()
        ):
            raise ConfigError.invalid_field(
                f"{ctx}.semantic_roles", f"invalid mapping {role!r} -> {target!r}"
            )
        semantic_roles[role] = target

    strikes_raw = _req_list(raw, "strikes", ctx)
    strikes = tuple(
        _parse_strike(item, f"{ctx}.strikes[{i}]") for i, item in enumerate(strikes_raw)
    )

    return PackConfig(
        schema_version=_req_str(raw, "schema_version", ctx),
        pack_id=_req_str(raw, "pack_id", ctx),
        spdx_license=_req_str(raw, "spdx_license", ctx),
        project_license_file=_req_str(raw, "project_license_file", ctx),
        hardware_config=_req_str(raw, "hardware_config", ctx),
        icons_config=_req_str(raw, "icons_config", ctx),
        output=PackOutputConfig(
            symbol_prefix=_req_str(out_raw, "symbol_prefix", f"{ctx}.output"),
            primary_header=_req_str(out_raw, "primary_header", f"{ctx}.output"),
            compat_header=_req_str(out_raw, "compat_header", f"{ctx}.output"),
            dist_dir=_req_str(out_raw, "dist_dir", f"{ctx}.output"),
        ),
        iosevka_master=IosevkaMasterConfig(
            plan_name=_req_str(ios_raw, "plan_name", f"{ctx}.iosevka_master"),
            spdx_license=_req_str(ios_raw, "spdx_license", f"{ctx}.iosevka_master"),
            license_file=_req_str(ios_raw, "license_file", f"{ctx}.iosevka_master"),
        ),
        anisotropic_kx_8x=anisotropic_kx,
        strikes=strikes,
        semantic_roles=semantic_roles,
    )


def load_hardware_config(path: Path) -> HardwareConfig:
    """Parse and validate config/esp32s3_n8r8_hw.json at the system boundary."""
    ctx = str(path)
    raw = _load_json_object(path)
    return HardwareConfig(
        schema_version=_req_str(raw, "schema_version", ctx),
        hw_id=_req_str(raw, "hw_id", ctx),
        chip=_req_str(raw, "chip", ctx),
        flash_budget_bytes=_req_int(raw, "flash_budget_bytes", ctx, min_value=1),
    )


def load_icons_config(path: Path) -> IconsManifestConfig:
    """Parse and validate config/icons_tier1.json at the system boundary."""
    ctx = str(path)
    raw = _load_json_object(path)
    suites_raw = _req_list(raw, "suites", ctx)
    suites: list[IconSuiteConfig] = []
    for idx, s_raw in enumerate(suites_raw):
        s_ctx = f"{ctx}.suites[{idx}]"
        if not isinstance(s_raw, dict):
            raise ConfigError.invalid_field(s_ctx, "suite entry must be an object")
        glyphs_raw = _req_list(s_raw, "glyphs", s_ctx)
        glyphs: list[IconGlyphSpec] = []
        for g_idx, g_raw in enumerate(glyphs_raw):
            g_ctx = f"{s_ctx}.glyphs[{g_idx}]"
            if not isinstance(g_raw, dict):
                raise ConfigError.invalid_field(g_ctx, "glyph entry must be an object")
            cp_str = _req_str(g_raw, "cp", g_ctx)
            try:
                cp_int = int(cp_str, 16)
            except ValueError as exc:
                raise ConfigError.invalid_field(
                    g_ctx, f"invalid hex codepoint {cp_str!r}"
                ) from exc
            glyphs.append(
                IconGlyphSpec(
                    codepoint=cp_int,
                    name=_req_str(g_raw, "name", g_ctx),
                    font_path=_opt_str(g_raw, "font_path", g_ctx),
                )
            )

        suites.append(
            IconSuiteConfig(
                id=_req_str(s_raw, "id", s_ctx),
                family=_req_str(s_raw, "family", s_ctx),
                style=_req_str(s_raw, "style", s_ctx),
                font_path=_req_str(s_raw, "font_path", s_ctx),
                spdx_license=_req_str(s_raw, "spdx_license", s_ctx),
                license_file=_req_str(s_raw, "license_file", s_ctx),
                prefix=_req_str(s_raw, "prefix", s_ctx),
                glyphs=tuple(glyphs),
            )
        )

    return IconsManifestConfig(
        schema_version=_req_str(raw, "schema_version", ctx),
        suites=tuple(suites),
    )
