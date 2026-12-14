"""Firmware distribution packager for `epd-font` v3.0.0.

Packages a self-contained, ESP-IDF / CMake-ready firmware distribution containing:
  - Pre-rasterized Strike Vault (`humid1_epd_vault.json.gz`) and/or LVGL >= 9.6.0 `.c`/`.h` pairs
  - On-device LVGL font test harness (`humid1_epd_font_test.{c,h}`)
  - Zero-dependency Python firmware emitter & CMake integration modules (`tools/`, `cmake/`, `CMakeLists.txt`)
  - Declarative firmware & hardware schemes (`schemes/`, `esp32s3-N8R8-hw_scheme.json`, `generic_hw.json`)
  - Complete upstream font/icon SPDX licenses + MIT `LICENSE` (`licenses/`)

Strictly excludes supplemental `.bdf`/`.afm` files, `.pbm`/`.bpm` visual debug dumps,
and proof sheets from the distribution archive.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from runner.config import ProjectConfig

EXCLUDED_EXTENSIONS = {".bdf", ".afm", ".pbm", ".bpm", ".png", ".jpg", ".jpeg", ".pyc"}
PackMode = Literal["vault", "c_arrays", "both"]


def _copy_if_allowed(src: Path, dst: Path) -> bool:
    if not src.is_file():
        return False
    if src.suffix.lower() in EXCLUDED_EXTENSIONS:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def pack_distribution(
    cfg: ProjectConfig,
    mode: PackMode = "both",
    out_dir: Path | None = None,
    create_zip: bool = True,
) -> Path:
    """Assemble a clean firmware distribution directory (and optional `.zip` archive)."""
    if mode not in ("vault", "c_arrays", "both"):
        raise ValueError(f"Unsupported pack mode '{mode}'; expected one of: vault, c_arrays, both")

    repo_root = cfg.repo_root
    version = str(cfg.project.get("project", {}).get("version", "3.0.0"))
    dist_root = (out_dir or (repo_root / "dist" / f"epd-font_v{version}_distro")).resolve()
    if dist_root.exists():
        shutil.rmtree(dist_root)
    dist_root.mkdir(parents=True, exist_ok=True)

    included_files: list[str] = []

    def _stage(src: Path, rel_dst: str) -> None:
        dst = dist_root / rel_dst
        if _copy_if_allowed(src, dst):
            included_files.append(rel_dst)

    # 1. Strike Vault
    vault_src = repo_root / "build" / "dist" / "humid1_epd_vault.json.gz"
    if mode in ("vault", "both"):
        if not vault_src.is_file():
            raise FileNotFoundError(
                f"Strike Vault not found at '{vault_src}'. Run `build` before `pack`."
            )
        _stage(vault_src, "humid1_epd_vault.json.gz")

    # 2. Pre-generated LVGL >= 9.6.0 .c/.h pairs + test harness
    c_src_dir = repo_root / "build" / "c_arrays"
    if mode in ("c_arrays", "both"):
        if not c_src_dir.is_dir():
            raise FileNotFoundError(
                f"Compiled LVGL C arrays directory not found at '{c_src_dir}'. Run `build` before `pack`."
            )
        c_count = 0
        for ext in ("*.c", "*.h"):
            for f in sorted(c_src_dir.glob(ext)):
                _stage(f, f"fonts/{f.name}")
                c_count += 1
        if c_count == 0:
            raise FileNotFoundError(f"No .c/.h files found in '{c_src_dir}'. Run `build` before `pack`.")

    # 3. CMake & zero-dependency Python firmware scripts
    fw_dir = repo_root / "tools" / "fw"
    _stage(fw_dir / "epd_font_esp_idf.cmake", "cmake/epd_font_esp_idf.cmake")
    _stage(fw_dir / "example_CMakeLists.txt", "CMakeLists.txt")
    for py_name in (
        "humid1_cmake_font_builder.py",
        "humid1_fw_emit.py",
        "humid1_runtime.py",
        "epd_font_test_harness.py",
    ):
        _stage(fw_dir / py_name, f"tools/{py_name}")

    # 4. Hardware & firmware schemes
    for hw_name in ("esp32s3-N8R8-hw_scheme.json", "generic_hw.json"):
        _stage(repo_root / hw_name, hw_name)
    default_scheme = repo_root / "config" / "h1os_epd_v3.scheme.json"
    if default_scheme.is_file():
        _stage(default_scheme, f"schemes/{default_scheme.name}")

    # 5. Unified icon metadata (if generated)
    icon_meta = repo_root / "build" / "metadata" / "unified_icon_names.json"
    if icon_meta.is_file():
        _stage(icon_meta, "metadata/unified_icon_names.json")

    # 6. Complete SPDX licenses (repository MIT + upstream font/icon licenses)
    _stage(repo_root / "LICENSE", "licenses/epd-font_MIT_LICENSE.txt")
    lic_dir = repo_root / "masters" / "licenses"
    if lic_dir.is_dir():
        for lf in sorted(lic_dir.iterdir()):
            if lf.is_file():
                _stage(lf, f"licenses/{lf.name}")

    # 7. Distribution manifest
    manifest = {
        "schema_version": version,
        "package_name": dist_root.name,
        "pack_mode": mode,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "excluded_formats": sorted(EXCLUDED_EXTENSIONS),
        "file_count": len(included_files),
        "files": sorted(included_files),
    }
    (dist_root / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if create_zip:
        zip_path = dist_root.with_suffix(".zip")
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for p in sorted(dist_root.rglob("*")):
                if p.is_file():
                    zf.write(p, arcname=f"{dist_root.name}/{p.relative_to(dist_root).as_posix()}")
        print(f"[+] Packed firmware distribution ({mode}, {len(included_files)} files) -> {zip_path}")
        return zip_path

    print(f"[+] Staged firmware distribution ({mode}, {len(included_files)} files) -> {dist_root}")
    return dist_root
