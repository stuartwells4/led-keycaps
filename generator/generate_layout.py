#!/usr/bin/env python3
# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT

"""Generate one 3MF per key from a versioned JSON keyboard layout.

Planning and validation use only the Python standard library. Geometry is
delegated to the existing keycap.py engine; no optical geometry is duplicated.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import os
from typing import Any

from profiles import (DEFAULT_PROFILE, PROFILES, SIZES, LEGEND_SURFACE_THICKNESSES,
                      LEGEND_SURFACE_FILAMENTS, STEM_SLOT_ADJUSTMENTS, default_led_template, default_standard_stl)
from version import __version__

HOME = Path(__file__).resolve().parent
MODES = ("standard", "led")
ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
PATH_FIELDS = {"font", "stl", "template", "svg"}
SHIFT_FIELDS = {"shift_x", "shift_y", "shift_height", "shift_rotate"}
NUMERIC_FIELDS = {"height", "max_width", "gap", "x", "y", "rotate", "depth", "mask_margin", "legend_expand", "legend_surface_thickness", "stem_slot_adjust"} | SHIFT_FIELDS
INTEGER_FIELDS = {"legend_surface_filament"}
BOOL_FIELDS = {"optical_mask", "flip_stl"}
OPTION_FIELDS = {"mode", "size", "profile"} | (PATH_FIELDS - {"svg"}) | NUMERIC_FIELDS | INTEGER_FIELDS | BOOL_FIELDS
KEY_FIELDS = OPTION_FIELDS | {"id", "legend", "shift_legend", "svg", "enabled"}
ROOT_FIELDS = {"$schema", "schema_version", "name", "description", "expected_keys", "defaults", "sections"}
SECTION_FIELDS = {"id", "label", "rows"}
DEFAULTS: dict[str, Any] = {
    "mode": "standard", "size": "1U", "profile": DEFAULT_PROFILE, "optical_mask": True,
    "height": 3.5, "gap": 0.8, "x": 0.0, "y": 3.0, "rotate": 0.0,
    "mask_margin": 0.1, "legend_expand": 0.0, "flip_stl": False,
    "legend_surface_thickness": 0.0, "legend_surface_filament": 4,
    "stem_slot_adjust": 0.0,
}


class LayoutError(ValueError):
    """An invalid keyboard layout or conflicting output plan."""


def require(ok, message):
    if not ok:
        raise LayoutError(message)


def object_fields(value, allowed, context):
    require(isinstance(value, dict), f"{context}: expected a JSON object.")
    unknown = sorted(set(value) - allowed)
    require(not unknown, f"{context}: unknown field(s): {', '.join(unknown)}.")


def identifier(value, context):
    require(isinstance(value, str) and ID_PATTERN.fullmatch(value) is not None,
            f"{context}: use 1-80 letters, digits, underscores or hyphens; start with a letter/digit.")
    return value


def nonempty(value, context):
    require(isinstance(value, str) and bool(value.strip()),
            f"{context}: expected a nonempty string.")
    return value


def no_duplicate_fields(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, f"Duplicate JSON field: {name!r}.")
        result[name] = value
    return result


def validate_options(options, context):
    """Check both default options and per-key overrides before merging."""
    for name, val in options.items():
        if name == "mode":
            require(val in MODES, f"{context}.mode: choose 'standard' or 'led'.")
        elif name == "profile":
            require(val in PROFILES, f"{context}.profile: choose {', '.join(PROFILES)}.")
        elif name == "size":
            require(val in SIZES, f"{context}.size: choose {', '.join(SIZES)}.")
        elif name in PATH_FIELDS:
            # null clears an inherited optional path (or uses the bundled default).
            if val is not None:
                nonempty(val, f"{context}.{name}")
        elif name in BOOL_FIELDS:
            require(type(val) is bool, f"{context}.{name}: expected true or false.")
        elif name in INTEGER_FIELDS:
            require(type(val) is int and val in LEGEND_SURFACE_FILAMENTS,
                    f"{context}.{name}: choose 3 or 4.")
        elif name in NUMERIC_FIELDS:
            # null clears inherited optional values.
            if val is None and name in {"depth", "max_width"} | SHIFT_FIELDS:
                continue
            require(type(val) in (float, int) and math.isfinite(val),
                    f"{context}.{name}: expected a finite number.")
            if name in {"height", "max_width", "depth", "shift_height"}:
                require(val > 0, f"{context}.{name}: must be positive.")
            if name in {"gap", "mask_margin", "legend_expand"}:
                require(val >= 0, f"{context}.{name}: must be nonnegative.")
            if name == "depth":
                require(val <= 1.5, f"{context}.depth: must be <= 1.5 mm.")
            if name == "stem_slot_adjust":
                require(val in STEM_SLOT_ADJUSTMENTS,
                        f"{context}.{name}: choose -0.10 to +0.10 mm in 0.01 mm increments.")
            if name == "legend_surface_thickness":
                require(val in LEGEND_SURFACE_THICKNESSES, f"{context}.{name}: choose 0, 0.1 or 0.2 mm.")


@dataclass(frozen=True)
class KeySpec:
    id: str
    section: str
    row: int
    column: int
    enabled: bool
    options: dict[str, Any]


@dataclass(frozen=True)
class Layout:
    name: str
    path: Path
    keys: tuple[KeySpec, ...]
    sections: tuple[str, ...]


@dataclass(frozen=True)
class Job:
    key: KeySpec
    options: dict[str, Any]
    output: Path
    argv: tuple[str, ...]
    inputs: tuple[Path, ...]


def load_layout(path: Path | str) -> Layout:
    path = Path(path).resolve()
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=no_duplicate_fields)
    object_fields(data, ROOT_FIELDS, "layout")
    require(type(data.get("schema_version")) is int and data["schema_version"] == 1,
            "layout.schema_version must be 1.")
    name = identifier(data.get("name"), "layout.name")
    for field in ("description", "$schema"):
        if field in data:
            nonempty(data[field], f"layout.{field}")
    defaults = data.get("defaults", {})
    object_fields(defaults, OPTION_FIELDS, "layout.defaults")
    validate_options(defaults, "layout.defaults")
    merged_defaults = {**DEFAULTS, **defaults}
    sections = data.get("sections")
    require(isinstance(sections, list) and bool(sections), "layout.sections: expected a nonempty array.")
    keys, section_ids = [], []
    seen_ids = set()
    seen_sections = set()
    for section in sections:
        object_fields(section, SECTION_FIELDS, "section")
        sid = identifier(section.get("id"), "section.id")
        require(sid.casefold() not in seen_sections, f"Duplicate section id: {sid}.")
        seen_sections.add(sid.casefold())
        section_ids.append(sid)
        if "label" in section:
            nonempty(section["label"], f"section {sid}.label")
        rows = section.get("rows")
        require(isinstance(rows, list) and bool(rows), f"{sid}.rows: expected a nonempty array.")
        for ri, row in enumerate(rows, 1):
            require(isinstance(row, list) and bool(row), f"{sid} row {ri}: expected a nonempty array.")
            for ci, raw in enumerate(row, 1):
                context = f"{sid} row {ri} key {ci}"
                object_fields(raw, KEY_FIELDS, context)
                kid = identifier(raw.get("id"), f"{context}.id")
                require(kid.casefold() not in seen_ids, f"Duplicate key id: {kid}.")
                seen_ids.add(kid.casefold())
                enabled = raw.get("enabled", True)
                require(type(enabled) is bool, f"{kid}.enabled: expected true or false.")
                options = {k: v for k, v in raw.items() if k in OPTION_FIELDS | {"legend", "shift_legend", "svg"}}
                validate_options(options, kid)
                for field in ("legend", "shift_legend", "svg"):
                    if field in raw and raw[field] is not None:
                        nonempty(raw[field], f"{kid}.{field}")
                effective = {**merged_defaults, **options}
                has_text = effective.get("legend") is not None
                has_svg = effective.get("svg") is not None
                require(not (has_text and has_svg), f"{kid}: specify legend or svg, not both.")
                require(not enabled or has_text or has_svg, f"{kid}: enabled key needs a legend or svg.")
                require(effective.get("shift_legend") is None or has_text,
                        f"{kid}: shift_legend requires a text legend.")
                if effective.get("shift_legend") is None:
                    require(not any(options.get(name) is not None for name in SHIFT_FIELDS),
                            f"{kid}: shift positioning and size options require shift_legend.")
                    # Global shift defaults apply only to paired text keys.
                    for field in SHIFT_FIELDS:
                        effective.pop(field, None)
                keys.append(KeySpec(kid, sid, ri, ci, enabled, effective))
    if "expected_keys" in data:
        count = data["expected_keys"]
        require(type(count) is int and count > 0, "layout.expected_keys: expected a positive integer.")
        require(len(keys) == count, f"Layout has {len(keys)} positions; expected {count}. "
                "Update expected_keys if you intentionally add or remove positions.")
    return Layout(name, path, tuple(keys), tuple(section_ids))


def resolve_input(value, base):
    p = Path(value).expanduser()
    return (p if p.is_absolute() else base / p).resolve()


def normalize_options(layout, key, mode_override=None, no_mask=False, profile_override=None,
                      surface_thickness_override=None, surface_filament_override=None, stem_slot_adjust_override=None):
    opts = dict(key.options)
    if mode_override is not None:
        opts["mode"] = mode_override
    if profile_override is not None:
        opts["profile"] = profile_override
    if surface_thickness_override is not None:
        opts["legend_surface_thickness"] = surface_thickness_override
    if surface_filament_override is not None:
        opts["legend_surface_filament"] = surface_filament_override
    if stem_slot_adjust_override is not None:
        opts["stem_slot_adjust"] = stem_slot_adjust_override
    mode = opts["mode"]
    # Inherited mask defaults apply only to LED caps. A standard cap never
    # receives LED components, even in a mixed LED/standard layout.
    if mode == "standard" or no_mask:
        opts["optical_mask"] = False
    if mode == "standard":
        # Like optical_mask, a global LED surface setting has no effect on
        # standard keys in mixed layouts or a standard-mode override.
        opts["legend_surface_thickness"] = 0.0
    elif opts["legend_surface_thickness"] and opts["legend_surface_filament"] == 3:
        require(not opts["optical_mask"],
                f"{key.id}: surface filament 3 requires optical_mask=false or --no-mask.")
    if mode == "led":
        require(not opts.get("stl") and not opts["flip_stl"],
                f"{key.id}: LED mode cannot use stl or flip_stl; use an optical template.")
        if opts.get("depth") is not None:
            require(opts["depth"] >= 0.65, f"{key.id}: LED depth must be >= 0.65 mm.")
    if opts["legend_expand"] and opts.get("max_width") is not None:
        require(opts["max_width"] > 2 * opts["legend_expand"],
                f"{key.id}: max_width must exceed twice legend_expand.")
    for field in PATH_FIELDS:
        if opts.get(field) is not None:
            opts[field] = resolve_input(opts[field], layout.path.parent)
    # Resolve the exact inputs used by the original engine to catch missing
    # models before geometry generation starts.
    opts["template"] = opts.get("template") or default_led_template(opts["profile"], opts["size"])
    if mode == "standard":
        opts["stl"] = opts.get("stl") or default_standard_stl(opts["profile"], opts["size"])
        require(not opts["flip_stl"] or opts["stl"] is not None,
                f"{key.id}: flip_stl requires a standard STL input for this profile.")
    opts["font"] = opts.get("font") or HOME / "fonts" / "DejaVuSans-Bold.ttf"
    require(Path(opts["template"]).suffix.lower() == ".3mf", f"{key.id}: template must be a .3mf file.")
    if mode == "standard" and opts.get("stl") is not None:
        require(Path(opts["stl"]).suffix.lower() == ".stl", f"{key.id}: stl must be a .stl file.")
    for field in ("template", "stl", "svg", "font"):
        if opts.get(field) is not None and not (field == "font" and opts.get("svg")):
            path = Path(opts[field])
            require(path.is_file(), f"{key.id}: missing {field} file: {path}")
    return opts


def plan(layout, output_dir, only=(), sections=(), mode_override=None, no_mask=False, force=False,
         profile_override=None, surface_thickness_override=None, surface_filament_override=None, stem_slot_adjust_override=None):
    """Validate all selected keys, resolve assets and create a deterministic output plan."""
    require(mode_override is None or mode_override in MODES, "Invalid mode override.")
    require(profile_override is None or profile_override in PROFILES, "Invalid profile override.")
    require(surface_thickness_override is None or surface_thickness_override in LEGEND_SURFACE_THICKNESSES,
            "Invalid legend surface thickness override.")
    require(surface_filament_override is None or surface_filament_override in LEGEND_SURFACE_FILAMENTS,
            "Invalid legend surface filament override.")
    require(stem_slot_adjust_override is None or stem_slot_adjust_override in STEM_SLOT_ADJUSTMENTS,
            "Invalid stem slot adjustment override; choose -0.10 to +0.10 mm in 0.01 mm increments.")
    by_id = {key.id: key for key in layout.keys}
    for kid in only:
        require(kid in by_id, f"Unknown key id: {kid}.")
        require(by_id[kid].enabled, f"Key {kid} is disabled in the layout.")
    for sid in sections:
        require(sid in layout.sections, f"Unknown section: {sid}.")
    only, sections = set(only), set(sections)
    if only and sections:
        require(all(by_id[k].section in sections for k in only),
                "--only contains a key outside the selected --section.")
    output_dir = Path(output_dir).expanduser().resolve()
    require(not output_dir.exists() or output_dir.is_dir(), f"Output directory is not a directory: {output_dir}.")
    jobs = []
    for key in layout.keys:
        if not key.enabled or (only and key.id not in only) or (sections and key.section not in sections):
            continue
        opts = normalize_options(layout, key, mode_override, no_mask, profile_override,
                                 surface_thickness_override, surface_filament_override, stem_slot_adjust_override)
        output = output_dir / (key.id + ".3mf")
        # Use --flag=value so symbols like '-' and '--' are treated as text.
        argv = [f"--mode={opts['mode']}", f"--size={opts['size']}", f"--profile={opts['profile']}",
                f"--template={opts['template']}", f"--output={output}"]
        if opts.get("svg") is not None:
            argv.append(f"--svg={opts['svg']}")
        else:
            argv.extend([f"--legend={opts['legend']}", f"--font={opts['font']}"])
            if opts.get("shift_legend") is not None:
                argv.append(f"--shift-legend={opts['shift_legend']}")
        if opts["mode"] == "standard":
            if opts.get("stl") is not None:
                argv.append(f"--stl={opts['stl']}")
            if opts["flip_stl"]:
                argv.append("--flip-stl")
        elif not opts["optical_mask"]:
            argv.append("--no-mask")
        for field in sorted(NUMERIC_FIELDS | INTEGER_FIELDS):
            if opts.get(field) is not None:
                argv.append(f"--{field.replace('_', '-')}={opts[field]}")
        if force:
            argv.append("--force")
        inputs = tuple(Path(opts[field]).resolve() for field in PATH_FIELDS
                       if opts.get(field) is not None)
        jobs.append(Job(key, opts, output, tuple(argv), inputs))
    require(bool(jobs), "No enabled keys match the selection.")
    sources = {layout.path}
    sources.update(p for job in jobs for p in job.inputs)
    for job in jobs:
        if job.output.is_symlink():
            raise LayoutError(f"Refusing to write through a symlink: {job.output}")
        require(job.output.resolve() not in sources, f"{job.key.id}: output would overwrite an input.")
        require(not job.output.exists() or (force and job.output.is_file()),
                f"Output already exists: {job.output}. Use --force to replace selected generated files.")
    return jobs


def legend_display(opts):
    if opts.get("svg"):
        return Path(opts["svg"]).name
    return " ".join(str(x) for x in (opts.get("shift_legend"), opts.get("legend")) if x is not None)


def show_plan(layout, jobs):
    print(f"{layout.name}: {len(layout.keys)} positions, {len(jobs)} selected for generation")
    for job in jobs:
        opts = job.options
        mask = ("mask" if opts["optical_mask"] else "no-mask") if opts["mode"] == "led" else "standard"
        if opts["legend_surface_thickness"]:
            mask += f"/surface={opts['legend_surface_thickness']}mm:F{opts['legend_surface_filament']}"
        if opts["stem_slot_adjust"]:
            mask += f"/stem={opts['stem_slot_adjust']:+.2f}mm"
        print(f"{job.key.section:12} {job.key.id:15} {opts['profile']:14} {opts['size']:10} {mask:9} "
              f"{legend_display(opts)!r} -> {job.output.name}")
    total_led = sum(j.options["mode"] == "led" for j in jobs)
    print(f"Plan: {total_led} LED, {len(jobs)-total_led} standard. No files written by planning.")


def manifest_row(job, status, error=None):
    opts = job.options
    row = {"id": job.key.id, "section": job.key.section, "row": job.key.row,
           "column": job.key.column, "size": opts["size"], "mode": opts["mode"],
           "profile": opts["profile"],
           "optical_mask": opts["optical_mask"], "legend": opts.get("legend"),
           "shift_legend": opts.get("shift_legend"),
           "legend_expand": opts["legend_expand"],
           "stem_slot_adjust": opts["stem_slot_adjust"],
           "legend_surface_thickness": opts["legend_surface_thickness"],
           "legend_surface_filament": (opts["legend_surface_filament"] if opts["legend_surface_thickness"] else None),
           "svg": str(opts["svg"]) if opts.get("svg") else None,
           "output": job.output.name, "status": status}
    for field in sorted(SHIFT_FIELDS):
        if opts.get(field) is not None:
            row[field] = opts[field]
    if error is not None:
        row["error"] = str(error)
    return row


def run_jobs(jobs, engine, keep_going=False):
    """Parse every existing-engine command first, then run each selected key."""
    parsed = []
    parser = engine.parser()
    for job in jobs:
        try:
            parsed.append(parser.parse_args(job.argv))
        except SystemExit as exc:
            raise LayoutError(f"{job.key.id}: existing generator rejected options (exit {exc.code}).") from exc
    jobs[0].output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    stopped = False
    for job, args in zip(jobs, parsed):
        if stopped:
            results.append(manifest_row(job, "not-run"))
            continue
        print(f"[{len(results)+1}/{len(jobs)}] {job.key.id} {legend_display(job.options)}", flush=True)
        try:
            engine.generate(args)
            if not job.output.is_file():
                raise RuntimeError("Generator did not create the expected 3MF.")
        except Exception as exc:  # one failed key must be reported with its ID
            print(f"{job.key.id}: {exc}", file=sys.stderr)
            results.append(manifest_row(job, "failed", exc))
            stopped = not keep_going
        else:
            results.append(manifest_row(job, "generated"))
    return results


def write_manifest(path, layout, results):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "generator_version": __version__,
               "layout": layout.name, "total_positions": len(layout.keys),
               "selected": len(results), "keys": results}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     suffix=".json", delete=False) as stream:
        tmp = Path(stream.name)
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=f"LED Keycap Generator {__version__}")
    p.add_argument("layout", type=Path, help="JSON keyboard layout.")
    p.add_argument("--output-dir", type=Path, help="Output directory (default: generated/<layout name>).")
    p.add_argument("--only", action="append", nargs="+", default=[], metavar="KEY_ID",
                   help="Generate selected key IDs; repeatable.")
    p.add_argument("--section", action="append", default=[], help="Generate a selected section; repeatable.")
    p.add_argument("--mode", choices=MODES, help="Override the mode of every selected key.")
    p.add_argument("--profile", choices=PROFILES, help="Override the profile of every selected key.")
    p.add_argument("--no-mask", action="store_true", help="Omit the mask from every selected LED key.")
    p.add_argument("--stem-slot-adjust", type=float, choices=STEM_SLOT_ADJUSTMENTS,
                   help="Override total MX slot-width delta of selected keys, -0.10 to +0.10 mm in 0.01 mm steps.")
    p.add_argument("--legend-surface-thickness", type=float, choices=LEGEND_SURFACE_THICKNESSES,
                   help="Override the experimental LED legend surface thickness of selected keys (mm).")
    p.add_argument("--legend-surface-filament", type=int, choices=LEGEND_SURFACE_FILAMENTS,
                   help="Override the LED surface slot (3 requires no mask, default 4).")
    p.add_argument("--dry-run", action="store_true", help="Validate and list outputs without importing the geometry engine.")
    p.add_argument("--force", action="store_true", help="Replace only explicitly selected existing outputs/report.")
    p.add_argument("--keep-going", action="store_true", help="Attempt remaining keys after a geometry failure.")
    p.add_argument("--manifest", type=Path, help="Optional JSON report of generated/failed/not-run keys.")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        layout = load_layout(args.layout)
        out = args.output_dir or Path("generated") / layout.name
        jobs = plan(layout, out, [k for group in args.only for k in group], args.section,
                    args.mode, args.no_mask, args.force, args.profile,
                    args.legend_surface_thickness, args.legend_surface_filament, args.stem_slot_adjust)
        report = args.manifest.expanduser().absolute() if args.manifest else None
        if report is not None:
            require(report.suffix.lower() == ".json", "Manifest must have a .json extension.")
            require(not report.is_symlink(), "Refusing to write manifest through a symlink.")
            protected = {layout.path, *(p for j in jobs for p in j.inputs), *(j.output.resolve() for j in jobs)}
            require(report.resolve() not in protected, "Manifest would overwrite an input or output.")
            require(not report.exists() or (args.force and report.is_file()),
                    f"Manifest already exists: {report}. Use --force to replace.")
        if args.dry_run:
            show_plan(layout, jobs)
            return 0
        try:
            import keycap as engine
        except ImportError as exc:
            raise LayoutError(f"Cannot import geometry engine: {exc}. "
                              "Activate the generator's Python 3.12 environment and install requirements.txt.") from exc
        results = run_jobs(jobs, engine, args.keep_going)
        if report is not None:
            write_manifest(report, layout, results)
        ok = sum(r["status"] == "generated" for r in results)
        failed = sum(r["status"] == "failed" for r in results)
        pending = len(results) - ok - failed
        print(f"Result: {ok} generated, {failed} failed, {pending} not run.")
        return 0 if ok == len(results) else 1
    except (LayoutError, OSError, ValueError) as exc:
        print(f"generate_layout: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
