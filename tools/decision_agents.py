"""Bounded Local Decision-Agent Contracts & Zero-Trust Gatekeeper (SPEC-EPD-TILE-001 v2.0 Section 4)."""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from PIL import Image, ImageDraw

from tools.tile_compiler import (
    TILE_DEFS,
    compute_aligned_hamming,
    expand_tiles,
    symbols_to_grid,
    validate_glyph_topology,
)

SIGMA_14_ALPHABET: tuple[str, ...] = tuple(sym for sym, _ in TILE_DEFS)


class PerceptualVerdict(str, Enum):
    ACCEPT = "ACCEPT"
    CONFUSABLE_WITH_NEIGHBOR = "CONFUSABLE_WITH_NEIGHBOR"
    UNREADABLE_SIMPLIFY = "UNREADABLE_SIMPLIFY"
    WIDEN_GRID = "WIDEN_GRID"


@dataclass(frozen=True)
class RepairProposal:
    action: str  # "propose_tile_patch" | "escalate_grid_width" | "downgrade_profile" | "flag_for_designer"
    grid_rows: list[str] = field(default_factory=list)
    new_wm: int | None = None
    profile: str | None = None
    reason: str = ""


@dataclass(frozen=True)
class IconFallbackProposal:
    source_codepoint: str
    source_name: str
    reason: str
    fallback_codepoint: str
    fallback_name: str


def build_tile_patch_json_schema(hm: int, wm: int) -> dict[str, Any]:
    """Build strict JSON Schema restricting every cell to Sigma-14 and exact (hm, wm) dimensions."""
    escaped = "".join("\\" + ch if ch in r"\^$.|?*+()[]{}" else ch for ch in SIGMA_14_ALPHABET)
    row_pattern = f"^[{escaped}]{{{wm}}}$"
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["action", "grid_rows", "reason"],
        "properties": {
            "action": {"type": "string", "enum": ["propose_tile_patch", "flag_for_designer"]},
            "grid_rows": {
                "type": "array",
                "minItems": hm,
                "maxItems": hm,
                "items": {"type": "string", "pattern": row_pattern},
            },
            "reason": {"type": "string"},
        },
    }


def build_tile_patch_gbnf(hm: int, wm: int) -> str:
    """Build llama.cpp GBNF grammar constraining every grid cell strictly to Sigma-14."""
    quoted = " | ".join(f'"{sym}"' for sym in SIGMA_14_ALPHABET)
    row_cells = " ".join(["tile"] * wm)
    rows_rule = ' "," '.join(["row"] * hm)
    return (
        f'root ::= "{{\\"grid_rows\\": [" {rows_rule} "]}}"\n'
        f'row ::= "\\"" {row_cells} "\\""\n'
        f"tile ::= {quoted}\n"
    )


def render_side_by_side_proof(
    donor_bmp: np.ndarray,
    compiled_bmp: np.ndarray,
    neighbor_bmp: np.ndarray | None,
    out_path: Path,
    zoom: int = 4,
) -> Path:
    """Render 4x nearest-neighbor PNG proof sheet showing (a) donor, (b) compiled 1x, (c) neighbor."""
    panels = [np.asarray(donor_bmp, dtype=bool), np.asarray(compiled_bmp, dtype=bool)]
    if neighbor_bmp is not None:
        panels.append(np.asarray(neighbor_bmp, dtype=bool))

    max_h = max(p.shape[0] for p in panels)
    max_w = max(p.shape[1] for p in panels)
    pad = 2 * zoom
    cell_w = max_w * zoom
    cell_h = max_h * zoom
    canvas_w = len(panels) * (cell_w + pad) + pad
    canvas_h = cell_h + 2 * pad

    img = Image.new("L", (canvas_w, canvas_h), color=255)
    draw = ImageDraw.Draw(img)
    for idx, panel in enumerate(panels):
        x0 = pad + idx * (cell_w + pad)
        y0 = pad + (max_h - panel.shape[0]) * zoom
        for r in range(panel.shape[0]):
            for c in range(panel.shape[1]):
                if panel[r, c]:
                    px = x0 + c * zoom
                    py = y0 + r * zoom
                    draw.rectangle([px, py, px + zoom - 1, py + zoom - 1], fill=0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


class ZeroTrustGatekeeper:
    """
    Verifies every agent-proposed tile patch as an untrusted candidate (max 3 attempts)
    before writing to config/tile_overrides.yaml, or escalates to config/review_queue.yaml.
    """

    def __init__(
        self,
        overrides_path: Path,
        review_queue_path: Path,
        icon_fallback_path: Path | None = None,
        max_attempts: int = 3,
    ) -> None:
        self.overrides_path = overrides_path
        self.review_queue_path = review_queue_path
        self.icon_fallback_path = icon_fallback_path
        self.max_attempts = max_attempts

    def evaluate_patch_candidates(
        self,
        codepoint: int,
        profile: str,
        proposals: Sequence[RepairProposal],
        expected_fg: int | None = None,
        expected_holes: int | None = None,
        neighbor_bmps: Sequence[np.ndarray] = (),
        min_hamming_px: int = 4,
    ) -> dict[str, Any]:
        """Evaluate up to max_attempts proposals; persist verified override or log to review_queue.yaml."""
        cp_hex = f"0x{codepoint:04X}"
        last_failures: list[str] = []

        for attempt_idx, prop in enumerate(proposals[: self.max_attempts], start=1):
            if prop.action == "flag_for_designer":
                self._append_review_queue(cp_hex, profile, prop.reason or "flagged_by_agent", attempt_idx)
                return {"accepted": False, "escalated": True, "attempts": attempt_idx, "failures": ["FLAGGED_FOR_DESIGNER"]}

            if prop.action != "propose_tile_patch":
                last_failures = [f"UNSUPPORTED_ACTION:{prop.action}"]
                continue

            try:
                grid = symbols_to_grid(prop.grid_rows)
            except ValueError as exc:
                last_failures = [f"INVALID_SIGMA_14:{exc}"]
                continue

            bmp = expand_tiles(grid, mode="1x")
            topo = validate_glyph_topology(bmp, profile=profile, expected_fg=expected_fg, expected_holes=expected_holes)
            if not topo["passed"]:
                last_failures = list(topo["failures"])
                continue

            hamming_fail = False
            for nb in neighbor_bmps:
                dist = compute_aligned_hamming(bmp, nb)
                if dist < min_hamming_px:
                    last_failures = [f"ANTI_CONFUSABLE_LT_{min_hamming_px}PX(got={dist})"]
                    hamming_fail = True
                    break
            if hamming_fail:
                continue

            self._write_tile_override(cp_hex, profile, prop.grid_rows, prop.reason)
            return {
                "accepted": True,
                "escalated": False,
                "attempts": attempt_idx,
                "failures": [],
                "grid_rows": list(prop.grid_rows),
            }

        self._append_review_queue(cp_hex, profile, "; ".join(last_failures) or "max_attempts_exhausted", len(proposals[: self.max_attempts]))
        return {
            "accepted": False,
            "escalated": True,
            "attempts": len(proposals[: self.max_attempts]),
            "failures": last_failures,
        }

    def record_icon_fallback(
        self,
        proposal: IconFallbackProposal,
        valid_codepoints: set[int],
    ) -> Path:
        """Validate fallback codepoint existence and append agent_pending_review entry."""
        if self.icon_fallback_path is None:
            raise ValueError("icon_fallback_path is not configured")
        src_cp = int(proposal.source_codepoint.replace("U+", "0x"), 16)
        fb_cp = int(proposal.fallback_codepoint.replace("U+", "0x"), 16)
        if src_cp not in valid_codepoints or fb_cp not in valid_codepoints:
            raise ValueError(f"Unknown icon codepoint in fallback proposal: {proposal.source_codepoint} -> {proposal.fallback_codepoint}")

        raw_data: Any = yaml.safe_load(self.icon_fallback_path.read_text(encoding="utf-8")) if self.icon_fallback_path.is_file() else None
        data: dict[str, Any] = dict(raw_data) if isinstance(raw_data, dict) else {"version": 1, "threshold_px": 16, "fallbacks": []}
        fallbacks: list[Any] = list(data.get("fallbacks") or [])
        fallbacks = [f for f in fallbacks if f.get("source_codepoint") != proposal.source_codepoint]
        fallbacks.append(
            {
                "source_codepoint": proposal.source_codepoint,
                "source_name": proposal.source_name,
                "reason": proposal.reason,
                "fallback_codepoint": proposal.fallback_codepoint,
                "fallback_name": proposal.fallback_name,
                "approved_by": "agent_pending_review",
            }
        )
        data["fallbacks"] = fallbacks
        self.icon_fallback_path.parent.mkdir(parents=True, exist_ok=True)
        self.icon_fallback_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return self.icon_fallback_path

    def _write_tile_override(self, cp_hex: str, profile: str, grid_rows: Sequence[str], reason: str) -> None:
        raw_data: Any = yaml.safe_load(self.overrides_path.read_text(encoding="utf-8")) if self.overrides_path.is_file() else None
        data: dict[str, Any] = dict(raw_data) if isinstance(raw_data, dict) else {"version": 1, "spec_id": "SPEC-EPD-TILE-001", "overrides": {}}
        overrides: dict[str, Any] = dict(data.get("overrides") or {})
        overrides[cp_hex] = {
            "profile": profile,
            "grid_rows": list(grid_rows),
            "reason": reason,
        }
        data["overrides"] = overrides
        self.overrides_path.parent.mkdir(parents=True, exist_ok=True)
        self.overrides_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")

    def _append_review_queue(self, cp_hex: str, profile: str, reason: str, attempts: int) -> None:
        raw_data: Any = yaml.safe_load(self.review_queue_path.read_text(encoding="utf-8")) if self.review_queue_path.is_file() else None
        data: dict[str, Any] = dict(raw_data) if isinstance(raw_data, dict) else {"version": 1, "spec_id": "SPEC-EPD-TILE-001", "queue": []}
        queue: list[Any] = list(data.get("queue") or [])
        queue = [q for q in queue if q.get("codepoint") != cp_hex]
        queue.append(
            {
                "codepoint": cp_hex,
                "profile": profile,
                "reason": reason,
                "attempts": attempts,
            }
        )
        data["queue"] = queue
        self.review_queue_path.parent.mkdir(parents=True, exist_ok=True)
        self.review_queue_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def query_local_ollama(
    endpoint: str,
    model: str,
    prompt: str,
    json_schema: dict[str, Any],
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    """Single-request structured-output call to a local Ollama /api/generate endpoint (zero retry loops)."""
    body = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": json_schema,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint.rstrip("/") + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    return json.loads(raw["response"])
