#!/usr/bin/env python3
# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT

"""Generate face-down, flush two-material keycaps from STL or LED 3MF blanks."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import uuid
import zipfile

import manifold3d as mf
import numpy as np
import trimesh
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from lxml import etree as ET
from shapely import affinity
from shapely.geometry import LineString, Polygon, MultiPolygon, box
from shapely.ops import polygonize, unary_union
from shapely import make_valid

from profiles import (DEFAULT_PROFILE, PROFILES, SIZES, LEGEND_SURFACE_THICKNESSES,
                      LEGEND_SURFACE_FILAMENTS, STEM_SLOT_ADJUSTMENTS, default_led_template, default_standard_stl)
from version import __version__

HOME = Path(__file__).resolve().parent
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
ROOT = "3D/3dmodel.model"
CFG = "Metadata/model_settings.config"
SETTINGS = "Metadata/project_settings.config"
IDENTITY = "1 0 0 0 1 0 0 0 1 0 0 0"
MAT4 = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
MARGIN = 0.10
NS = {"m": CORE}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def q(name):
    return f"{{{CORE}}}{name}"


def p(name):
    return f"{{{PROD}}}{name}"


def uid():
    return str(uuid.uuid4())


def fmt(value):
    return f"{float(value):.12f}".rstrip("0").rstrip(".") or "0"


def meta(node, key, value):
    elem = node.find(f"metadata[@key='{key}']")
    if elem is None:
        elem = ET.SubElement(node, "metadata", key=key)
    elem.set("value", str(value))


def getmeta(node, key, default=None):
    elem = node.find(f"metadata[@key='{key}']")
    return elem.get("value") if elem is not None else default


def valid_poly(geom):
    geom = make_valid(geom)
    polys = []
    def collect(g):
        if g.geom_type == "Polygon":
            if g.area > 1e-10:
                polys.append(g)
        elif hasattr(g, "geoms"):
            for item in g.geoms:
                collect(item)
    collect(geom)
    require(bool(polys), "Legend has no filled geometry.")
    return unary_union(polys)


def winding(point, ring):
    x, y = point
    result = 0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        cross = (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)
        if y0 <= y < y1 and cross > 0:
            result += 1
        elif y1 <= y < y0 and cross < 0:
            result -= 1
    return result


def filled_contours(rings, evenodd=False):
    rings = [list(r) for r in rings if len(r) >= 3]
    require(bool(rings), "No closed outlines found.")
    lines = [LineString(r + [r[0]]) for r in rings]
    faces = list(polygonize(unary_union(lines)))
    filled = []
    for face in faces:
        pt = face.representative_point()
        w = sum(winding((pt.x, pt.y), r) for r in rings)
        if (w % 2 != 0 if evenodd else w != 0):
            filled.append(face)
    return valid_poly(unary_union(filled))


class OutlinePen(BasePen):
    """Flatten font curves using adaptive subdivision in font units."""
    def __init__(self, glyphset, tolerance):
        super().__init__(glyphset)
        self.tol = tolerance
        self.rings = []
        self.current = []

    def _moveTo(self, pt):
        self.current = [tuple(pt)]

    def _lineTo(self, pt):
        self.current.append(tuple(pt))

    def _curveToOne(self, p1, p2, p3):
        points = [np.asarray(t, dtype=float) for t in (self.current[-1], p1, p2, p3)]
        self._flatten(points)

    def _qCurveToOne(self, p1, p2):
        points = [np.asarray(t, dtype=float) for t in (self.current[-1], p1, p2)]
        self._flatten(points)

    def _flatten(self, points, depth=0):
        chord = points[-1] - points[0]
        denom = np.linalg.norm(chord)
        error = max((abs(chord[0] * (a[1] - points[0][1]) -
                         chord[1] * (a[0] - points[0][0])) / denom
                     if denom > 1e-12 else np.linalg.norm(a - points[0])
                     for a in points[1:-1]), default=0)
        if error <= self.tol or depth >= 14:
            self.current.append(tuple(points[-1]))
            return
        levels = [points]
        while len(levels[-1]) > 1:
            row = levels[-1]
            levels.append([(a + b) * 0.5 for a, b in zip(row, row[1:])])
        self._flatten([row[0] for row in levels], depth + 1)
        self._flatten([row[-1] for row in reversed(levels)], depth + 1)

    def _closePath(self):
        if len(self.current) > 1 and self.current[0] == self.current[-1]:
            self.current.pop()
        if len(self.current) >= 3:
            self.rings.append(self.current)
        self.current = []

    def _endPath(self):
        self._closePath()


def text_shape(text, font_path):
    require(bool(text.strip()), "Legend text is empty.")
    with TTFont(font_path) as font:
        glyphs = font.getGlyphSet()
        cmap = font.getBestCmap()
        units = font["head"].unitsPerEm
        pieces, cursor = [], 0.0
        for char in text:
            name = cmap.get(ord(char))
            require(name is not None, f"Font has no glyph for {char!r} (U+{ord(char):04X}).")
            glyph = glyphs[name]
            pen = OutlinePen(glyphs, units / 900)
            glyph.draw(pen)
            if pen.rings:
                pieces.append(affinity.translate(filled_contours(pen.rings), xoff=cursor))
            cursor += glyph.width
    return valid_poly(unary_union(pieces))


def svg_shape(path):
    """Accept filled SVG paths, ignoring inert class names without stylesheets."""
    from svgpathtools import parse_path
    root = ET.parse(str(path), ET.XMLParser(resolve_entities=False, no_network=True)).getroot()
    require(ET.QName(root).localname == "svg", "Expected an SVG file.")
    require(not root.getroottree().xpath("//processing-instruction('xml-stylesheet')"),
            "Flatten external SVG stylesheets before export.")
    pieces = []
    for e in root.iter():
        if not isinstance(e.tag, str):
            continue
        kind = ET.QName(e).localname
        if kind in ("title", "desc", "metadata"):
            continue
        require(kind in ("svg", "g", "path"), f"Unsupported SVG element {kind!r}; convert it to a filled path.")
        # Bootstrap Icons include class names but specify their filled paths inline.
        # A class name alone has no effect without a stylesheet.
        require(not e.get("transform") and not e.get("style"),
                "Flatten SVG transforms and CSS styles before export.")
        require(e.get("stroke", "none") == "none", "Convert SVG strokes to filled paths.")
        require(e.get("fill", "black") != "none", "SVG must use filled paths.")
        require(not e.get("clip-path") and not e.get("mask"), "Flatten SVG clips/masks.")
        if kind != "path":
            require(e.get("fill-rule") is None, "Set SVG fill-rule directly on each path.")
            continue
        parsed = parse_path(e.get("d", ""))
        rings = []
        for sub in parsed.continuous_subpaths():
            ring = []
            for seg in sub:
                n = 1 if type(seg).__name__ == "Line" else 32
                ring.extend((seg.point(k/n).real, -seg.point(k/n).imag) for k in range(n))
            # SVG fill implicitly closes open subpaths. Preserve the final endpoint
            # before filled_contours connects it back to the first point.
            if len(sub) and not sub.isclosed():
                end = sub[-1].end
                ring.append((end.real, -end.imag))
            rings.append(ring)
        pieces.append(filled_contours(rings, e.get("fill-rule") == "evenodd"))
    return valid_poly(unary_union(pieces))


def size_shape(geom, height):
    x0, y0, x1, y1 = geom.bounds
    require(y1 > y0 and height > 0, "Legend height must be positive.")
    scale = height / (y1 - y0)
    return affinity.scale(affinity.translate(geom, -(x0+x1)/2, -(y0+y1)/2),
                          xfact=scale, yfact=scale, origin=(0, 0))


SHIFT_FIELDS = ("shift_x", "shift_y", "shift_height", "shift_rotate")


def center_shape(geom):
    """Center an outline by its bounding box, in installed-view coordinates."""
    x0, y0, x1, y1 = geom.bounds
    return affinity.translate(geom, -(x0 + x1) / 2, -(y0 + y1) / 2)


def independent_pair(geom, args, fit_width):
    """Position two glyphs independently; explicit centers survive width fitting."""
    primary = center_shape(affinity.rotate(geom, args.rotate, origin=(0, 0)))
    shift = size_shape(text_shape(args.shift_legend, args.font),
                       args.shift_height if args.shift_height is not None else args.height)
    shift = center_shape(affinity.rotate(shift, args.shift_rotate if args.shift_rotate is not None
                                         else args.rotate, origin=(0, 0)))
    pw = primary.bounds[2] - primary.bounds[0]
    sw = shift.bounds[2] - shift.bounds[0]
    # Automatic placement keeps the pair centered on x and fits the complete
    # width (including the gap), just as the legacy horizontal pair does.
    # Explicit shift_x selects absolute centers and must not be rescaled.
    scale = 1.0
    if fit_width is not None:
        if args.shift_x is None:
            scale = min(1.0, fit_width / (pw + sw + args.gap))
        else:
            separation = abs(args.x - args.shift_x)
            require(separation < fit_width,
                    "Explicit legend X positions cannot fit within max-width after reserving legend expansion.")
            scale = min(1.0, fit_width / max(pw, sw),
                        (fit_width - separation) / ((pw + sw) / 2))
    primary = affinity.scale(primary, scale, scale, origin=(0, 0))
    shift = affinity.scale(shift, scale, scale, origin=(0, 0))
    if args.shift_x is None:
        px = args.x + (sw + args.gap) * scale / 2
        sx = args.x - (pw + args.gap) * scale / 2
    else:
        px, sx = args.x, args.shift_x
    sy = args.y if args.shift_y is None else args.shift_y
    return unary_union([affinity.translate(primary, px, args.y),
                        affinity.translate(shift, sx, sy)])


def finish_legend(geom, expand):
    """Mirror the installed view and offset the final outline in millimeters."""
    geom = valid_poly(affinity.scale(geom, -1, 1, origin=(0, 0)))
    if expand:
        # Buffer the final, sized geometry rather than the unscaled font/SVG.
        # Both the figure and its black optical-mask opening use this outline.
        geom = valid_poly(geom.buffer(expand, quad_segs=8))
    return geom


def make_legend(args):
    expand = getattr(args, "legend_expand", 0.0)
    require(math.isfinite(expand) and expand >= 0,
            "Legend expansion must be a finite nonnegative number.")
    fit_width = args.max_width
    if expand and fit_width is not None:
        # Reserve room for the final physical offset instead of scaling it away.
        fit_width -= 2 * expand
        require(fit_width > 0, "Max-width must exceed twice the legend expansion.")

    geom = svg_shape(args.svg) if args.svg else text_shape(args.legend, args.font)
    geom = size_shape(geom, args.height)
    if args.shift_legend and any(getattr(args, name, None) is not None for name in SHIFT_FIELDS):
        geom = independent_pair(geom, args, fit_width)
        return finish_legend(geom, expand)
    if args.shift_legend:
        shift = size_shape(text_shape(args.shift_legend, args.font), args.height)
        shift = affinity.translate(shift, xoff=-shift.bounds[2] - args.gap/2)
        geom = affinity.translate(geom, xoff=-geom.bounds[0] + args.gap/2)
        geom = unary_union([shift, geom])
    x0, y0, x1, y1 = geom.bounds
    geom = affinity.translate(geom, -(x0+x1)/2, -(y0+y1)/2)
    if fit_width and (geom.bounds[2] - geom.bounds[0]) > fit_width:
        k = fit_width / (geom.bounds[2] - geom.bounds[0])
        geom = affinity.scale(geom, k, k, origin=(0, 0))
    geom = affinity.rotate(geom, args.rotate, origin=(0, 0))
    # User-facing coordinates are installed orientation. Face-down mesh keeps
    # north +Y; viewing the cap after turning about Y reverses X.
    geom = affinity.translate(geom, args.x, args.y)
    geom = finish_legend(geom, expand)
    if args.svg:
        # Discard coincident/nearly coincident vertices before earcut extrusion.
        # This is in physical millimeters, far below printable detail.
        geom = valid_poly(geom.simplify(1e-6, preserve_topology=True))
    return geom


def mesh_check(mesh, name):
    require(len(mesh.faces) > 0 and np.isfinite(mesh.vertices).all(), f"{name}: empty/invalid mesh.")
    require(mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0,
            f"{name}: mesh must be closed, consistently oriented and positive-volume.")


def to_manifold(mesh, name):
    mesh_check(mesh, name)
    solid = mf.Manifold(mf.Mesh64(np.asarray(mesh.vertices, dtype=np.float64),
                                  np.asarray(mesh.faces, dtype=np.uint64)))
    require(solid.status() == mf.Error.NoError, f"{name}: {solid.status()}")
    return solid


def from_manifold(solid, name):
    require(solid.status() == mf.Error.NoError and not solid.is_empty(),
            f"{name}: Boolean failed ({solid.status()}) or produced no material.")
    out = solid.to_mesh64()
    mesh = trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3],
                           np.asarray(out.tri_verts), process=False)
    mesh_check(mesh, name)
    return mesh


def prism(geom, z0, z1):
    require(z1 > z0, "Invalid extrusion depth.")
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    parts = []
    for poly in polys:
        mesh = trimesh.creation.extrude_polygon(poly, z1-z0, engine="earcut")
        mesh.apply_translation([0, 0, z0])
        parts.append(mesh)
    result = trimesh.util.concatenate(parts)
    mesh_check(result, "Extruded polygon")
    return result


def projection(mesh):
    triangles = mesh.vertices[mesh.faces, :2]
    cross = ((triangles[:, 1, 0] - triangles[:, 0, 0]) *
             (triangles[:, 2, 1] - triangles[:, 0, 1]) -
             (triangles[:, 1, 1] - triangles[:, 0, 1]) *
             (triangles[:, 2, 0] - triangles[:, 0, 0]))
    return valid_poly(unary_union([Polygon(a) for a in triangles[abs(cross) > 1e-11]]))


def read_mesh(node, transform=IDENTITY):
    v = np.array([[float(a.get(k)) for k in "xyz"]
                  for a in node.findall("m:mesh/m:vertices/m:vertex", NS)])
    f = np.array([[int(a.get(k)) for k in ("v1", "v2", "v3")]
                  for a in node.findall("m:mesh/m:triangles/m:triangle", NS)])
    t = np.array([float(i) for i in transform.split()])
    require(len(t) == 12, "Invalid 3MF component transform.")
    v = v @ t[:9].reshape(3, 3) + t[9:]
    return trimesh.Trimesh(v, f, process=False)


def write_mesh(node, mesh):
    existing = node.find(q("mesh"))
    if existing is not None:
        node.remove(existing)
    m = ET.SubElement(node, q("mesh"))
    verts, tris = ET.SubElement(m, q("vertices")), ET.SubElement(m, q("triangles"))
    for a in mesh.vertices:
        ET.SubElement(verts, q("vertex"), dict(zip("xyz", map(fmt, a))))
    for a in mesh.faces:
        ET.SubElement(tris, q("triangle"), dict(zip(("v1", "v2", "v3"), map(str, a))))


def update_stats(part, mesh):
    s = part.find("mesh_stat")
    if s is None:
        s = ET.SubElement(part, "mesh_stat")
    s.attrib.update(dict(face_count=str(len(mesh.faces)), edges_fixed="0",
                    degenerate_facets="0", facets_removed="0",
                    facets_reversed="0", backwards_edges="0"))


# These non-filament_* vectors are per-filament or per-filament/nozzle-variant
# in the bundled P2S PETG reference profile. Do not resize machine/extruder
# settings solely because their vector happens to have the same length.
SURFACE_FILAMENT_VECTORS = frozenset("""
activate_air_filtration additional_cooling_fan_speed additional_fan_full_speed_layer
chamber_temperatures circle_compensation_speed close_additional_fan_first_x_layers
close_fan_the_first_x_layers close_optional_fan_first_x_layers complete_print_exhaust_fan_speed
cool_plate_temp cool_plate_temp_initial_layer cooling_perimeter_transition_distance
cooling_slowdown_logic counter_coef_1 counter_coef_2 counter_coef_3 counter_limit_max
counter_limit_min default_filament_colour diameter_limit during_print_exhaust_fan_speed
effect_plate_temp effect_plate_temp_initial_layer enable_overhang_bridge_fan
enable_pressure_advance eng_plate_temp eng_plate_temp_initial_layer fan_cooling_layer_time
fan_max_speed fan_min_speed fins_extrude_safe_temp first_x_layer_fan_speed
first_x_layer_optional_fan_speed first_x_layer_part_fan_speed flush_volumes_vector
full_fan_speed_layer hole_coef_1 hole_coef_2 hole_coef_3 hole_limit_max hole_limit_min
hot_plate_temp hot_plate_temp_initial_layer impact_strength_z ironing_fan_speed
long_retractions_when_ec min_temperature_when_ec no_slow_down_for_cooling_on_outwalls
nozzle_temperature nozzle_temperature_initial_layer nozzle_temperature_range_high
nozzle_temperature_range_low optional_cooling_fan_speed optional_fan_full_speed_layer
overhang_fan_speed overhang_fan_threshold overhang_threshold_participating_cooling
override_process_overhang_speed pre_start_fan_time pressure_advance reduce_fan_stop_start_freq
required_nozzle_HRC retraction_distances_when_ec slow_down_for_layer_cooling
slow_down_layer_time slow_down_min_speed supertack_plate_temp supertack_plate_temp_initial_layer
temperature_vitrification textured_plate_temp textured_plate_temp_initial_layer
volumetric_speed_coefficients
""".split())


def configure_surface_filament(settings, slot):
    """Clone clear PETG to white slot 4 (or reuse unused mask slot 3).

    Handle the known three-filament reference profile only. Its per-filament
    vectors may contain one value, two nozzle-variant values, or explicitly
    counted drying values. Existing slot assignments and purge entries are
    kept intact except for the chosen surface slot.
    """
    require(settings.get("filament_type") == ["PETG"] * 3 and slot in LEGEND_SURFACE_FILAMENTS,
            "Legend surface requires the reference three-slot PETG profile.")
    count, source, dest = 3, 1, slot - 1
    # Work on a copy; reject unfamiliar profile metadata rather than silently
    # producing a broken fourth-filament vector.
    result = dict(settings)
    processed = set()

    def replace_block(name, counts):
        values = settings.get(name)
        require(isinstance(values, list) and len(counts) == count and
                all(n >= 0 for n in counts) and sum(counts) == len(values),
                f"Legend surface: unexpected filament vector {name!r}. Use a bundled template.")
        start = sum(counts[:source])
        block = list(values[start:start + counts[source]])
        if name == "filament_self_index":
            block = [str(slot)] * len(block)
        left = sum(counts[:dest])
        right = left + (counts[dest] if dest < count else 0)
        result[name] = values[:left] + block + values[right:]
        processed.add(name)

    # Bambu's drying metadata has explicit per-slot block counts (1/4/8).
    declarations = settings.get("filament_dev_value_count")
    require(isinstance(declarations, list), "Legend surface: missing reference filament drying metadata.")
    updated = []
    for declaration in declarations:
        name, sep, encoded = declaration.partition(":")
        require(bool(sep) and name.startswith("filament_dev_"),
                "Legend surface: unexpected filament drying metadata.")
        try:
            counts = [int(x) for x in encoded.split(",")]
        except ValueError:
            raise ValueError("Legend surface: invalid filament drying metadata.") from None
        replace_block(name, counts)
        counts[dest:dest + 1] = [counts[source]]
        updated.append(f"{name}:{','.join(map(str, counts))}")
    result["filament_dev_value_count"] = updated
    processed.add("filament_dev_value_count")

    for name, values in settings.items():
        if name in processed or not isinstance(values, list) or name == "flush_volumes_matrix":
            continue
        if name.startswith("filament_") or name in SURFACE_FILAMENT_VECTORS:
            require(len(values) in (count, 2 * count),
                    f"Legend surface: unexpected filament vector {name!r}. Use a bundled template.")
            replace_block(name, [len(values) // count] * count)
        elif len(values) in (count, 2 * count):
            # The bundled profile has no ambiguous vectors of these lengths.
            raise ValueError(f"Legend surface: unknown reference vector {name!r}. Use a bundled template.")

    for name in ("filament_colour", "filament_multi_colour"):
        require(name in processed, f"Legend surface: missing {name}.")
        result[name][dest] = "#FFFFFF"

    # Preserve all old transitions between remaining materials, initialize new
    # white transitions from the largest existing off-diagonal value, and let
    # the user recalculate flushing volumes in Bambu Studio for actual colors.
    matrix = settings.get("flush_volumes_matrix")
    require(isinstance(matrix, list) and len(matrix) == count * count,
            "Legend surface: unexpected flushing-volume matrix.")
    off_diagonal = [matrix[i * count + j] for i in range(count) for j in range(count) if i != j]
    conservative = max(off_diagonal, key=float)
    new_count = max(count, slot)
    result["flush_volumes_matrix"] = [
        ("0" if i == j else conservative)
        if i == dest or j == dest else matrix[i * count + j]
        for i in range(new_count) for j in range(new_count)
    ]
    return result


class Project:
    """Edit the known single-key Bambu projects without recreating printer settings."""
    def __init__(self, path):
        with zipfile.ZipFile(path) as z:
            self.entries = {n: z.read(n) for n in z.namelist()}
        parser = ET.XMLParser(resolve_entities=False, no_network=True)
        self.root = ET.fromstring(self.entries[ROOT], parser)
        self.cfg = ET.fromstring(self.entries[CFG], parser)
        require(self.root.get("unit") == "millimeter", "3MF must use millimeters.")
        objects = self.root.findall("m:resources/m:object", NS)
        require(len(objects) == 1, "Template must be a single-key Bambu project.")
        self.obj = objects[0]
        self.components = self.obj.find(q("components"))
        require(self.components is not None and len(self.components) >= 1, "Template is not a multi-part project.")
        self.ocfg = self.cfg.find(f"object[@id='{self.obj.get('id')}']")
        require(self.ocfg is not None, "Missing Bambu object settings.")
        self.parts = self.ocfg.findall("part")
        require(len(self.parts) == len(self.components), "Template part/component count mismatch.")
        require([c.get("objectid") for c in self.components] == [a.get("id") for a in self.parts],
                "Template part/component IDs differ.")
        self.path = self.components[0].get(p("path"), "").lstrip("/")
        require(self.path and all(c.get(p("path"), "").lstrip("/") == self.path
                                  for c in self.components), "Expected one external mesh model.")
        self.model = ET.fromstring(self.entries[self.path], parser)
        self.resources = self.model.find(q("resources"))
        self.settings = json.loads(self.entries[SETTINGS])
        require(len(self.settings.get("filament_type", [])) >= 2, "Template needs at least two filaments.")
        self.names = [getmeta(a, "name", "") for a in self.parts]
        require(self.names[0].lower().startswith("body"), "First template part must be the blank body.")
        require(not any(n.lower().startswith("legend") for n in self.names[1:]),
                "Use a blank template, not a key with an existing legend.")
        self.body = self.read(0)

    def node(self, component):
        return self.resources.find(f"m:object[@id='{component.get('objectid')}']", NS)

    def read(self, index):
        c = self.components[index]
        return read_mesh(self.node(c), c.get("transform", IDENTITY))

    def replace(self, component, part, mesh):
        write_mesh(self.node(component), mesh)
        component.set("transform", IDENTITY)
        meta(part, "matrix", MAT4)
        update_stats(part, mesh)

    def remove(self, index):
        c, part = self.components[index], self.parts[index]
        self.resources.remove(self.node(c))
        self.components.remove(c)
        self.ocfg.remove(part)

    def add_legend(self, mesh, name="Legend - flush inlay", extruder=2, index=1):
        pid = str(max(int(o.get("id")) for o in self.resources.findall(q("object"))) + 1)
        node = ET.SubElement(self.resources, q("object"), {"id": pid, "type": "model", p("UUID"): uid()})
        write_mesh(node, mesh)
        c = ET.Element(q("component"), {p("path"): "/" + self.path, "objectid": pid,
                                      "transform": IDENTITY, p("UUID"): uid()})
        self.components.insert(index, c)
        part = ET.Element("part", id=pid, subtype="normal_part", uuid=uid())
        meta(part, "name", name)
        meta(part, "matrix", MAT4)
        meta(part, "extruder", extruder)
        meta(part, "sparse_infill_density", "100%")
        update_stats(part, mesh)
        self.ocfg.insert(self.ocfg.index(self.ocfg.findall("part")[index - 1]) + 1, part)

    def finish(self, name, output):
        # Rebuild the volume-index entries after inserting/removing parts.
        ass = self.cfg.find("assemble")
        require(ass is not None, "Template has no assembly metadata.")
        for a in list(ass):
            if a.get("volume_id") is not None:
                ass.remove(a)
        for i, c in enumerate(self.components):
            if i > 0:
                ET.SubElement(ass, "assemble_item", object_id=self.obj.get("id"),
                              volume_id=str(i), transform=c.get("transform", IDENTITY))
        parts = self.ocfg.findall("part")
        require([c.get("objectid") for c in self.components] == [a.get("id") for a in parts],
                "Output part/component IDs differ.")
        total = sum(int(a.find("mesh_stat").get("face_count")) for a in parts)
        for a in self.ocfg.findall("metadata"):
            if a.get("face_count") is not None:
                a.set("face_count", str(total))
        meta(self.ocfg, "name", name)
        for a in self.root.findall(q("metadata")):
            if a.get("name") == "Title":
                a.text = name
            elif a.get("name") == "Description":
                a.text = ("Generated flush keycap with separate legend surface layer. Inspect Bambu Studio slice before printing."
                          if any(getmeta(part, "name", "") == "Legend - surface layer" for part in parts) else
                          "Generated flush, dual-material keycap. Inspect Bambu Studio slice before printing.")
        def xml(node):
            return ET.tostring(node, encoding="UTF-8", xml_declaration=True)
        self.entries.update({ROOT: xml(self.root), CFG: xml(self.cfg), self.path: xml(self.model)})
        output = Path(output)
        require(output.suffix.lower() == ".3mf", "Output must use the .3mf extension.")
        require(output.parent.is_dir(), "Output directory does not exist.")
        with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".3mf", delete=False) as temp:
            tmp = Path(temp.name)
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                for n, data in self.entries.items():
                    z.writestr(n, data)
            with zipfile.ZipFile(tmp) as z:
                require(z.testzip() is None, "Generated 3MF failed archive integrity check.")
            os.replace(tmp, output)
        finally:
            tmp.unlink(missing_ok=True)


def load_stl(path, flip=False):
    mesh = trimesh.load_mesh(path, process=True)
    require(isinstance(mesh, trimesh.Trimesh), "STL must contain one mesh.")
    require(Path(path).suffix.lower() == ".stl", "Standard input must be an STL file.")
    if flip:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [0, 1, 0]))
    bounds = mesh.bounds
    mesh.apply_translation([-(bounds[0, 0] + bounds[1, 0])/2,
                            -(bounds[0, 1] + bounds[1, 1])/2,
                            -bounds[0, 2]])
    mesh_check(mesh, "STL")
    return mesh


def check_face_down(body):
    """Reject upright/sideways reference-style caps; do not guess orientation."""
    x0, y0, _ = body.bounds[0]
    x1, y1, _ = body.bounds[1]
    floor = prism(box(x0-1, y0-1, x1+1, y1+1), -0.05, 0.5)
    solid = to_manifold(body, "STL body") ^ to_manifold(floor, "Face check")
    surface = projection(from_manifold(solid, "Face check"))
    fraction = surface.area / ((x1-x0)*(y1-y0))
    require(fraction > 0.40,
            "STL does not appear face-down (no broad roof near Z=0). "
            "Use --flip-stl if the face is at the top, or reorient it first.")


# Straight MX cross sockets are identified from their actual opening geometry.
# All bundled profiles use 12-corner, axis-aligned cross bores. For a custom
# blank with different geometry, an active adjustment must fail rather than
# damage a tapered, rotated, or otherwise unsupported socket.
def mx_cross_sections(solid, z):
    """Return the recognized MX cross holes at a horizontal section."""
    result = []
    for ring in solid.slice(z).to_polygons():
        if len(ring) < 3:
            continue
        poly = Polygon(ring)
        if not poly.is_valid or poly.exterior.is_ccw or not 3 < poly.area < 20:
            continue
        poly = poly.simplify(0.00002, preserve_topology=True)
        corners = np.asarray(poly.exterior.coords)[:-1]
        if len(corners) != 12:
            continue

        def planes(values):
            groups = []
            for value in sorted(values):
                if groups and value - groups[-1][-1] < 0.00002:
                    groups[-1].append(value)
                else:
                    groups.append([value])
            return np.array([np.mean(group) for group in groups])

        x, y = planes(corners[:, 0]), planes(corners[:, 1])
        if len(x) != 4 or len(y) != 4:
            continue
        if not (3.4 <= x[3]-x[0] <= 5.0 and 3.4 <= y[3]-y[0] <= 5.0 and
                0.8 <= x[2]-x[1] <= 1.7 and 0.8 <= y[2]-y[1] <= 1.7 and
                abs((x[3]+x[0])-(x[2]+x[1])) <= 0.3 and
                abs((y[3]+y[0])-(y[2]+y[1])) <= 0.3):
            continue
        cross = mx_cross_polygon(x, y)
        if cross.symmetric_difference(poly).area <= 0.0001:
            result.append((x, y, cross, corners))
    return result


def mx_cross_polygon(x, y):
    """Build a cross while keeping its outer arm-tip lengths independent."""
    return box(x[0], y[1], x[3], y[2]).union(box(x[1], y[0], x[2], y[3]))


def adjust_stem_slot(body, adjustment, mode, expected_count=None):
    """Change straight MX cross-slot widths, preserving all other geometry.

    LED mode changes only Z >= 3.0 (after layer 30); standard mode changes
    the full recognized socket. Zero skips all geometry work. The original
    cross center, tip lengths, stem exterior, and socket floor are unchanged.
    """
    require(adjustment in STEM_SLOT_ADJUSTMENTS,
            "Stem slot adjustment must be -0.10 to +0.10 mm in 0.01 mm increments.")
    if adjustment == 0:
        return body
    require(mode in ("led", "standard"), "Invalid stem adjustment mode.")
    solid = to_manifold(body, "Original stem body")
    top = float(body.bounds[1, 2])
    sockets = mx_cross_sections(solid, top - 0.05)
    require(sockets and (expected_count is None or len(sockets) == expected_count),
            "Stem adjustment requires straight, axis-aligned MX cross sockets at the "
            "blank's opening; expected the reference number of sockets.")
    result = solid
    expected_delta = 0.0
    for x, y, original, corners in sockets:
        # All 12 corner walls must run from the same floor to the opening.
        # Exact vertex Z values avoid cutting a few microns into the floor.
        lows, highs = [], []
        for cx, cy in corners:
            v = body.vertices[(abs(body.vertices[:, 0]-cx) < 0.0001) &
                              (abs(body.vertices[:, 1]-cy) < 0.0001)]
            require(len(v), "Stem adjustment could not resolve the socket walls.")
            lows.append(v[:, 2].min())
            highs.append(v[:, 2].max())
        require(np.ptp(lows) < 0.0001 and np.ptp(highs) < 0.0001 and
                abs(max(highs)-top) < 0.0001,
                "Stem adjustment requires a straight socket with a flat floor and opening.")
        floor = float(max(lows))
        require(top-floor > 1.0, "Stem adjustment requires a socket deeper than 1 mm.")
        start = max(floor, 3.0) if mode == "led" else floor
        require(top-start > 0.01, "Stem adjustment has no body-colored socket region.")

        # Verify that the entire bore is empty and surrounded by material,
        # not just its top slice. The guard extends 0.12 mm into the walls,
        # more than the maximum 0.05 mm per-wall adjustment.
        guard = original.buffer(0.12, join_style="mitre")
        core = to_manifold(prism(original, floor+0.0005, top-0.0005), "MX socket core")
        wall = to_manifold(prism(guard.difference(original), floor+0.0005, top-0.0005),
                           "MX socket wall guard")
        require(abs((solid ^ core).volume()) < 0.0002 and
                abs((wall-solid).volume()) < 0.0002,
                "Stem adjustment cannot safely fit a tapered or obstructed socket.")

        # A total width change is distributed symmetrically between opposing
        # slot walls; the two outer tip coordinates on each axis are fixed.
        x_new, y_new = x.copy(), y.copy()
        for axis in (x_new, y_new):
            axis[1] -= adjustment/2
            axis[2] += adjustment/2
        changed = mx_cross_polygon(x_new, y_new)
        expected_delta += (original.area-changed.area)*(top-start)
        if adjustment < 0:
            # Overlap a small amount of the existing solid to avoid an
            # unreliable coplanar-only union along the original wall.
            fill = to_manifold(prism(guard.difference(changed), start, top), "Tighter stem")
            result += fill
        else:
            cut = to_manifold(prism(changed, start, top+0.02), "Looser stem")
            result -= cut

    require(result.status() == mf.Error.NoError and len(result.decompose()) == len(solid.decompose()),
            "Stem adjustment disconnected the body or failed the mesh Boolean.")
    require(abs((result.volume()-solid.volume())-expected_delta) < 0.001,
            "Stem adjustment changed material outside the expected socket volume.")
    adjusted = from_manifold(result, "Adjusted stem body")
    require(np.allclose(adjusted.bounds, body.bounds, rtol=0, atol=0.00001),
            "Stem adjustment changed the external keycap bounds.")
    return adjusted


def partition(body, geom, depth):
    """True body/legend partition: legend follows the original curved outer surface."""
    require(depth > 0 and depth <= 1.5, "Legend depth must be > 0 and <= 1.5 mm.")
    body_solid = to_manifold(body, "Body")
    cutter_mesh = prism(geom, -0.05, depth)
    cutter = to_manifold(cutter_mesh, "Legend cutter")
    legend_solid = body_solid ^ cutter
    cut_solid = body_solid - cutter
    legend = from_manifold(legend_solid, "Legend")
    remainder = from_manifold(cut_solid, "Body with legend pocket")
    require(abs(legend.volume + remainder.volume - body.volume) < max(0.002, body.volume * 2e-6),
            "Boolean pieces do not reconstruct original body volume.")
    # An inlay may not be clipped by the outer rim or by a cavity.
    outline = projection(legend)
    require(geom.difference(outline.buffer(0.0001)).area < max(0.0001, geom.area*0.0002),
            "Legend is clipped by the keycap surface. Move it inward or increase depth.")
    return remainder, legend


def split_legend_surface(legend, geom, thickness):
    """Partition an existing inlay at the first (or second) face-down layer.

    Both solids retain the exact legend outline and original visible surface.
    No surface material is added to the body or optical modifiers.
    """
    x0, y0, _ = legend.bounds[0]
    x1, y1, _ = legend.bounds[1]
    lower = to_manifold(prism(box(x0 - 1, y0 - 1, x1 + 1, y1 + 1), -0.05, thickness),
                        "Legend surface cutter")
    solid = to_manifold(legend, "Original legend")
    surface = from_manifold(solid ^ lower, "Legend surface layer")
    clear = from_manifold(solid - lower, "Clear legend below surface")
    require(abs(surface.volume + clear.volume - legend.volume) < max(0.0001, legend.volume * 2e-6),
            "Surface and clear legend volumes do not reconstruct the original inlay.")
    for mesh in (surface, clear):
        require(geom.difference(projection(mesh).buffer(0.0001)).area < max(0.0001, geom.area * 0.0002),
                "Legend surface does not cover the full outline; use a flat face-down LED template.")
    require(abs(surface.bounds[0, 2]) < 0.002 and
            abs(surface.bounds[1, 2] - thickness) < 1e-5 and
            abs(clear.bounds[0, 2] - thickness) < 1e-5,
            "Legend surface is not aligned to the intended print layer.")
    return clear, surface


def generate(args):
    profile = getattr(args, "profile", DEFAULT_PROFILE)
    require(profile in PROFILES, f"Unknown profile {profile!r}.")
    template = (args.template or default_led_template(profile, args.size)).resolve()
    output = Path(args.output).resolve()
    require(output != template, "Do not overwrite the source template.")
    require(output.suffix.lower() == ".3mf", "Output must end in .3mf.")
    require(not output.exists() or args.force, "Output exists; use --force to replace it.")
    require(not args.svg or not args.shift_legend, "Use either SVG or text pair, not both.")
    shift_values = [getattr(args, name, None) for name in SHIFT_FIELDS]
    require(not any(value is not None for value in shift_values) or bool(args.shift_legend),
            "Shift positioning and size options require --shift-legend.")
    require(all(value is None or math.isfinite(value) for value in shift_values),
            "Shift arguments must be finite.")
    require(args.shift_height is None or args.shift_height > 0, "Shift height must be positive.")
    require(args.gap >= 0 and args.height > 0 and (args.max_width is None or args.max_width > 0),
            "Height/max-width must be positive and gap nonnegative.")
    require(all(math.isfinite(a) for a in (args.height, args.x, args.y, args.rotate, args.gap,
                                          args.mask_margin, args.depth if args.depth is not None else 1,
                                          args.max_width if args.max_width is not None else 1)),
            "Numeric arguments must be finite.")
    require(args.mask_margin >= 0, "Mask margin must be nonnegative.")
    stem_adjustment = getattr(args, "stem_slot_adjust", 0.0)
    require(stem_adjustment in STEM_SLOT_ADJUSTMENTS,
            "Stem slot adjustment must be -0.10 to +0.10 mm in 0.01 mm increments.")
    surface_thickness = getattr(args, "legend_surface_thickness", 0.0)
    surface_slot = getattr(args, "legend_surface_filament", 4)
    require(surface_thickness in LEGEND_SURFACE_THICKNESSES,
            "Legend surface thickness must be 0, 0.1 or 0.2 mm.")
    require(surface_slot in LEGEND_SURFACE_FILAMENTS, "Legend surface filament must be 3 or 4.")
    require(not surface_thickness or args.mode == "led", "Legend surface is LED-only.")
    require(not surface_thickness or surface_slot != 3 or args.no_mask,
            "Surface filament 3 requires --no-mask; filament 3 is reserved for the optical mask.")
    project = Project(template)
    geom = make_legend(args)
    if args.mode == "standard":
        require(not args.no_mask, "--no-mask applies only to LED mode.")
        stl = args.stl or default_standard_stl(profile, args.size)
        if stl is None:
            require(not args.flip_stl, "--flip-stl requires a standard STL input for this profile.")
            body = project.body
        else:
            body = load_stl(stl, args.flip_stl)
        check_face_down(body)
        # Standard output retains only the opaque body and opaque inlaid legend.
        for i in range(len(project.parts)-1, 0, -1):
            project.remove(i)
        depth = args.depth if args.depth is not None else 0.5
    else:
        require(args.stl is None and not args.flip_stl, "LED mode requires a blank optical 3MF; STL is standard-only.")
        require(project.settings.get("filament_type") == ["PETG"] * 3 and
                float(project.settings["layer_height"]) == 0.1 and
                float(project.settings["initial_layer_print_height"]) == 0.1,
                "LED mode expects the reference 3-slot PETG profile and 0.1 mm layers.")
        body = project.body
        allowed = ("North LED", "Clear roof extension", "Clear Y", "Clear stem",
                   "Clear south", "Clear north", "Clear west", "Clear east", "Clear light-spreading", "Black optical mask")
        require(all(n.startswith(allowed) for n in project.names[1:]),
                "LED input must be a blank optical template without a previous legend.")
        require(abs(body.bounds[0, 2]) < 0.002, "LED blank must be face-down at Z=0.")
        matches = [i for i,n in enumerate(project.names) if n.startswith("Clear light-spreading")]
        masks = [i for i,n in enumerate(project.names) if n.startswith("Black optical mask")]
        require(len(matches) == 1 and len(masks) == 1 and
                any(n.startswith("Clear Y") for n in project.names) and
                any(n.startswith("Clear stem") for n in project.names),
                "LED blank must contain the spreading layer, Y guide, stem modifier and blank mask.")
        spread = project.read(matches[0])
        mask_i = masks[0]
        mask = project.read(mask_i)
        require(np.allclose(spread.bounds[:, 2], [0.6, 1.8], atol=1e-5) and
                np.allclose(mask.bounds[:, 2], [0.4, 0.6], atol=1e-5),
                "LED template must use the revised 0.4-0.6 mm mask and 0.6-1.8 mm spreading layer.")
        require(projection(spread).covers(geom.buffer(args.mask_margin)),
                "Legend plus mask clearance exceeds the clear spreading region. Reduce height/width/legend expansion or move it inward.")
        depth = args.depth if args.depth is not None else 0.8
        require(depth >= 0.65, "LED legend depth must reach beyond the 0.6 mm spreading-layer start.")
        if args.no_mask:
            project.remove(mask_i)
        else:
            # Subtract the exact projected legend with clearance from the original mask.
            opening = geom.buffer(args.mask_margin, quad_segs=4)
            mask_area = projection(mask).difference(opening)
            require(mask_area.area > 0 and mask_area.intersection(geom).area < 1e-8,
                    "Optical mask opening failed.")
            new_mask = prism(valid_poly(mask_area), *mask.bounds[:, 2])
            project.replace(project.components[mask_i], project.parts[mask_i], new_mask)
            meta(project.parts[mask_i], "name", "Black optical mask - 0.2 mm (layers 5-6) - legend openings")
    if stem_adjustment:
        if args.mode == "led":
            require(all(project.read(i).bounds[1, 2] <= 3.00001 for i in range(1, len(project.parts))),
                    "Stem adjustment expects the optical geometry to end at layer 30 (Z=3 mm).")
        # All bundled 2U-family models have a center cross and two end crosses;
        # the shorter sizes have one. Custom inputs may have a different count.
        bundled = (args.stl is None and
                   (args.template is None or template == default_led_template(profile, args.size).resolve()))
        expected_count = (3 if args.size.startswith("2") else 1) if bundled else None
        body = adjust_stem_slot(body, stem_adjustment, args.mode, expected_count)
    cut, legend = partition(body, geom, depth)
    if args.mode == "led":
        # Ensure a continuous legend path into the spreading layer.
        require(legend.bounds[1, 2] >= 0.65, "Legend did not reach light-spreading layer.")
        connection = to_manifold(legend, "Legend") ^ to_manifold(spread, "Spreading layer")
        connected = projection(from_manifold(connection, "Optical connection"))
        require(geom.difference(connected.buffer(0.0001)).area < max(0.0001, geom.area*0.0002),
                "Part of the legend does not connect to the clear spreading layer.")
    project.replace(project.components[0], project.parts[0], cut)
    meta(project.parts[0], "name", "Body - legend pocket")
    meta(project.parts[0], "extruder", 1)
    if surface_thickness:
        clear, surface = split_legend_surface(legend, geom, surface_thickness)
        project.settings = configure_surface_filament(project.settings, surface_slot)
        project.entries[SETTINGS] = json.dumps(project.settings, ensure_ascii=False, indent=2).encode("utf-8")
        project.add_legend(clear)
        project.add_legend(surface, name="Legend - surface layer", extruder=surface_slot, index=2)
    else:
        project.add_legend(legend)
    profile_label = "" if profile == DEFAULT_PROFILE else f"{profile} "
    project.finish(f"{profile_label}{args.mode.upper()} {args.size} - {args.legend or Path(args.svg).stem}", output)
    print(f"Saved {output}: body={cut.volume:.3f} mm³, legend={legend.volume:.3f} mm³; "
          f"{len(project.components)} parts, installed-facing text mirrored for face-down printing.")
    return output


def parser():
    p0 = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p0.add_argument("--version", action="version", version=f"LED Keycap Generator {__version__}")
    p0.add_argument("--mode", choices=["standard", "led"], default="standard")
    p0.add_argument("--size", choices=SIZES, default="1U")
    p0.add_argument("--profile", choices=PROFILES, default=DEFAULT_PROFILE,
                    help="Select the bundled keycap profile; explicit template or STL paths take precedence.")
    p0.add_argument("--stl", type=Path, help="Standard blank STL (mm); legacy XDA defaults to bundled STL, other sizes/profiles to the template body.")
    p0.add_argument("--template", type=Path, help="Single-key Bambu 3MF template; also supplies printer settings.")
    p0.add_argument("--flip-stl", action="store_true", help="Rotate an upside-up standard STL 180 degrees about Y first.")
    legend = p0.add_mutually_exclusive_group(required=True)
    legend.add_argument("--legend", help="Text/Unicode legend in installed viewing orientation.")
    legend.add_argument("--svg", type=Path, help="Filled, untransformed SVG paths.")
    p0.add_argument("--shift-legend", help="Secondary text placed to the left of the primary legend.")
    p0.add_argument("--shift-x", type=float, help="Absolute installed-view X center of shift legend (mm); --x becomes primary center.")
    p0.add_argument("--shift-y", type=float, help="Absolute installed-view Y center of shift legend (mm); defaults to --y.")
    p0.add_argument("--shift-height", type=float, help="Shift outline height (mm) before width fitting; defaults to --height.")
    p0.add_argument("--shift-rotate", type=float, help="Shift rotation in installed view (degrees CCW); defaults to --rotate.")
    p0.add_argument("--font", type=Path, default=HOME / "fonts" / "DejaVuSans-Bold.ttf")
    p0.add_argument("--height", type=float, default=3.5, help="Nominal legend height before expansion (mm).")
    p0.add_argument("--legend-expand", type=float, default=0.0,
                    help="Outward offset of the final legend outline per edge (mm); thickens strokes.")
    p0.add_argument("--stem-slot-adjust", type=float, choices=STEM_SLOT_ADJUSTMENTS, default=0.0,
                    help="Total MX slot-width delta in mm (-0.10 tighter to +0.10 looser, 0.01 mm steps); LED above layer 30 only.")
    p0.add_argument("--legend-surface-thickness", type=float, choices=LEGEND_SURFACE_THICKNESSES,
                    default=0.0, help="Experimental LED-only white surface layer (mm): 0 disabled, 0.1 one layer, 0.2 two layers.")
    p0.add_argument("--legend-surface-filament", type=int, choices=LEGEND_SURFACE_FILAMENTS,
                    default=4, help="White surface PETG slot; 3 only when --no-mask, otherwise 4.")
    p0.add_argument("--max-width", type=float, help="Uniformly shrink group if wider than this many mm.")
    p0.add_argument("--gap", type=float, default=0.8, help="Horizontal gap for paired legends (mm).")
    p0.add_argument("--x", type=float, default=0.0, help="Installed-face horizontal offset (mm).")
    p0.add_argument("--y", type=float, default=3.0, help="North (+Y) offset (mm).")
    p0.add_argument("--rotate", type=float, default=0.0, help="Installed-face CCW rotation (degrees).")
    p0.add_argument("--depth", type=float, help="Inlay depth (mm); default 0.5 standard / 0.8 LED.")
    p0.add_argument("--no-mask", action="store_true", help="LED only: omit black mask, retain other optics.")
    p0.add_argument("--mask-margin", type=float, default=MARGIN, help="Clearance around legend in optical mask (mm).")
    p0.add_argument("--output", "-o", type=Path, required=True)
    p0.add_argument("--force", action="store_true", help="Replace an existing output.")
    return p0


def main(argv=None):
    try:
        generate(parser().parse_args(argv))
        return 0
    except (ValueError, OSError, KeyError, RuntimeError, zipfile.BadZipFile, ET.XMLSyntaxError) as exc:
        print(f"keycap: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
