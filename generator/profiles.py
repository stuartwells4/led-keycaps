# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT
"""Bundled keycap profiles; shared by the geometry engine and JSON planner."""
from __future__ import annotations

from pathlib import Path

HOME = Path(__file__).resolve().parent
DEFAULT_PROFILE = "xda"
PROFILES = (DEFAULT_PROFILE, "xda-ultra-low")
# The reference print profile has uniform 0.1 mm first and subsequent layers.
LEGEND_SURFACE_THICKNESSES = (0.0, 0.1, 0.2)
LEGEND_SURFACE_FILAMENTS = (3, 4)
# Total change to the cross-slot width in millimeters, not per wall.
STEM_SLOT_ADJUSTMENTS = tuple(i / 100 for i in range(-10, 11))
LEGACY_SIZES = ("1U", "1.5U", "1.5U-wide", "2U", "2U-wide")
SIZES = (
    "1U", "1.25U", "1.25U-wide", "1.5U", "1.5U-wide",
    "1.75U", "1.75U-wide", "2U", "2U-wide",
    "2.25U", "2.25U-wide", "2.75U", "2.75U-wide",
)
EXTENDED_SIZES = tuple(size for size in SIZES if size not in LEGACY_SIZES)


def default_led_template(profile: str, size: str) -> Path:
    root = HOME / "templates"
    if profile != DEFAULT_PROFILE:
        root /= profile
    return root / "led" / (size + ".3mf")


def default_standard_stl(profile: str, size: str) -> Path | None:
    # Extended sizes and Ultra Low use the original opaque 3MF body directly
    # by default, avoiding a float32 STL round trip. Standalone STL exports
    # are also available and may be selected explicitly with --stl.
    if profile == DEFAULT_PROFILE and size in LEGACY_SIZES:
        return HOME / "templates" / "standard" / (size + ".stl")
    return None
