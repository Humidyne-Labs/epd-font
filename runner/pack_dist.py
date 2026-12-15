"""Firmware distribution packager for `epd-font` v4.1.0 (Hybrid SDF + Dual-Bin CP-SAT)."""

from __future__ import annotations

import json
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from runner.config import TileProjectConfig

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
    cfg: TileProjectConfig,
    mode: PackMode = "both",
    out_dir: Path | None = None,
    create_zip: bool = True,
    build_root: Path | None = None,
) -> Path:
    """Assemble a clean ESP-IDF / CMake firmware distribution directory (and optional .zip)."""
    if mode not in ("vault", "c_arrays", "both"):
        raise ValueError(f"Unsupported pack mode '{mode}'; expected one of: vault, c_arrays, both")

    repo_root = cfg.repo_root
    build_dir = (build_root or (repo_root / "build")).resolve()
    version = cfg.version
    dist_root = (out_dir or (repo_root / "dist" / f"epd-font_v{version}_distro")).resolve()
    if dist_root.exists():
        shutil.rmtree(dist_root)
    dist_root.mkdir(parents=True, exist_ok=True)

    included_files: list[str] = []

    def _stage(src: Path, rel_dst: str) -> None:
        dst = dist_root / rel_dst
        if _copy_if_allowed(src, dst):
            included_files.append(rel_dst)

    vault_src = build_dir / "dist" / "humid1_epd_vault.json.gz"
    if mode in ("vault", "both"):
        if not vault_src.is_file():
            raise FileNotFoundError(f"Strike Vault not found at '{vault_src}'. Run `build` before `pack`.")
        _stage(vault_src, "humid1_epd_vault.json.gz")

    c_src_dir = build_dir / "c_arrays"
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

    metrics_src_dir = build_dir / "metrics"
    if metrics_src_dir.is_dir():
        for csv_f in sorted(metrics_src_dir.glob("*.csv")):
            _stage(csv_f, f"metrics/{csv_f.name}")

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

    proof_app_dir = fw_dir / "examples" / "lvgl_font_proof_app"
    if proof_app_dir.is_dir():
        for ef in sorted(proof_app_dir.iterdir()):
            if ef.is_file():
                _stage(ef, f"examples/lvgl_font_proof_app/{ef.name}")

    for hw_name in ("esp32s3-N8R8-hw_scheme.json", "generic_hw.json"):
        _stage(repo_root / hw_name, hw_name)

    default_scheme = repo_root / "config" / "h1os_epd_v4.scheme.json"
    if default_scheme.is_file():
        _stage(default_scheme, f"schemes/{default_scheme.name}")

    icon_meta = build_dir / "metadata" / "unified_icon_names.json"
    if icon_meta.is_file():
        _stage(icon_meta, "metadata/unified_icon_names.json")

    _stage(repo_root / "LICENSE", "licenses/epd-font_MIT_LICENSE.txt")
    lic_dir = repo_root / "masters" / "licenses"
    if lic_dir.is_dir():
        for lf in sorted(lic_dir.iterdir()):
            if lf.is_file():
                _stage(lf, f"licenses/{lf.name}")

    manifest = {
        "schema_version": version,
        "spec_id": "SPEC-EPD-TILE-001",
        "package_name": dist_root.name,
        "pack_mode": mode,
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
