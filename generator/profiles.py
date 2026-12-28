# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT
"""Bundled keycap profiles; shared by the geometry engine and JSON planner."""
from __future__ import annotations

from pathlib import Path

HOME = Path(__file__).resolve().parent
DEFAULT_PROFILE = "xda"
PROFILES = (DEFAULT_PROFILE, "xda-ultra-low")
SIZES = ("1U", "1.5U", "1.5U-wide", "2U", "2U-wide")


def default_led_template(profile: str, size: str) -> Path:
    root = HOME / "templates"
    if profile != DEFAULT_PROFILE:
        root /= profile
    return root / "led" / (size + ".3mf")


def default_standard_stl(profile: str, size: str) -> Path | None:
    # Ultra Low standard uses the opaque body directly from the same blank
    # 3MF. This avoids storing duplicate meshes and preserves exact MX fit.
    if profile == DEFAULT_PROFILE:
        return HOME / "templates" / "standard" / (size + ".stl")
    return None
