# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT
"""Create experimental intermediate/long blank templates from reference 3MFs.

Run from generator/ with dependencies installed:
    python tools/extend_templates.py
Only opted-in new sizes are written. Existing reference blanks are not changed.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import keycap as k

# Preserve the reference 18 mm 1U envelope and use 19.05 mm key pitch
# for the additional units. Keep legacy footprints unchanged.
PITCH = 19.05
SPECS = {
    # nominal units, source family, start/end of stretch strip (absolute mm)
    "1.25U": (1.25, "1U", 4.6, 6.5),
    "1.75U": (1.75, "1.5U", 6.8, 10.0),
    "2.25U": (2.25, "2U", 15.1, 16.1),
    "2.75U": (2.75, "2U", 15.1, 16.1),
}
OPTICAL_EXTEND = ("Clear roof extension", "Clear light-spreading", "Black optical mask")


def split_at(mesh, axis, plane):
    """Split crossed triangles without capping; keep shared edge vertices."""
    v, f = mesh.vertices, mesh.faces
    d = v[:, axis] - plane
    crosses = (d[f].min(axis=1) < -1e-9) & (d[f].max(axis=1) > 1e-9)
    vertices = v.tolist()
    faces = f[~crosses].tolist()
    edge_points = {}

    def intersect(i, j):
        if abs(d[i]) <= 1e-9:
            return int(i)
        if abs(d[j]) <= 1e-9:
            return int(j)
        key = tuple(sorted((int(i), int(j))))
        if key not in edge_points:
            p = v[i] + d[i] / (d[i] - d[j]) * (v[j] - v[i])
            p[axis] = plane
            edge_points[key] = len(vertices)
            vertices.append(p.tolist())
        return edge_points[key]

    for tri in f[crosses]:
        for lower in (True, False):
            poly = []
            for i, j in zip(tri, np.roll(tri, -1)):
                a = d[i] <= 1e-9 if lower else d[i] >= -1e-9
                b = d[j] <= 1e-9 if lower else d[j] >= -1e-9
                if a:
                    poly.append(int(i))
                if a != b:
                    poly.append(intersect(i, j))
            clean = []
            for i in poly:
                if not clean or clean[-1] != i:
                    clean.append(i)
            if len(clean) > 1 and clean[0] == clean[-1]:
                clean.pop()
            faces.extend([clean[0], clean[i], clean[i + 1]]
                         for i in range(1, len(clean) - 1))
    return k.trimesh.Trimesh(np.asarray(vertices), np.asarray(faces), process=False)


def extend_body(body, axis, start, end, delta):
    # Exactly preserve the central mechanical region and translate the
    # outer perimeter as a rigid strip, stretching only the intervening roof.
    m = body
    for plane in (-end, -start, start, end):
        m = split_at(m, axis, plane)
    v = m.vertices.copy()
    q = v[:, axis].copy()
    v[:, axis] += np.sign(q) * delta * np.clip((np.abs(q) - start) / (end - start), 0, 1)
    m = k.trimesh.Trimesh(v, m.faces.copy(), process=False)
    k.mesh_check(m, "Extended body")
    return m


def extend_optic(mesh, axis, delta, name):
    # Append solid end wings at the original layer heights, keeping all
    # original socket relief and the interior geometry untouched.
    bounds = mesh.bounds
    solid = k.to_manifold(mesh, name)
    for sign in (-1, 1):
        low, high = bounds[0].copy(), bounds[1].copy()
        if sign < 0:
            high[axis] = low[axis] + 0.02
            low[axis] -= delta
        else:
            low[axis] = high[axis] - 0.02
            high[axis] += delta
        wing = k.mf.Manifold.cube(tuple(high - low)).translate(tuple(low))
        solid = solid + wing
    return k.from_manifold(solid, name + " extended")


def verify_preserved_region(original, extended, axis, start):
    # Boolean compare the entire protected core, including all socket bores.
    low, high = original.bounds[0] - 1, original.bounds[1] + 1
    low[axis], high[axis] = -start + .001, start - .001
    region = k.mf.Manifold.cube(tuple(high - low)).translate(tuple(low))
    a = k.to_manifold(original, "Reference body") ^ region
    b = k.to_manifold(extended, "Extended body") ^ region
    error = abs(((a-b)+(b-a)).volume())
    k.require(error < 1e-5, f"Protected core changed by {error} mm³")


def create_one(profile, base_size, wide, template_root, *, force=False):
    units, source, start, end = SPECS[base_size]
    size = base_size + ("-wide" if wide else "")
    axis = 0 if wide else 1  # north stays +Y
    if source != "1U" and wide:
        source += "-wide"
    directory = template_root / ("led" if profile == "xda" else profile + "/led")
    project = k.Project(directory / (source + ".3mf"))
    output = directory / (size + ".3mf")
    k.require(force or not output.exists(), f"Output exists: {output}")
    original = project.body
    length = 18.0 + (units - 1.0) * PITCH
    delta = (length - np.ptp(original.bounds[:, axis])) / 2
    k.require(delta > 0, "New template must extend the source")
    body = extend_body(original, axis, start, end, delta)
    verify_preserved_region(original, body, axis, start)
    k.require(np.isclose(np.ptp(body.bounds[:, axis]), length, atol=1e-6), "Unexpected length")
    k.require(np.allclose(np.delete(body.bounds, axis, 1), np.delete(original.bounds, axis, 1)),
              "Unexpected short-axis or height change")
    project.replace(project.components[0], project.parts[0], body)
    k.meta(project.parts[0], "name", f"Body - {profile} {size} - reference sockets preserved")
    normal_parts = [k.to_manifold(body, "Extended body")]
    for i, name in enumerate(project.names[1:], 1):
        mesh = project.read(i)
        if name.startswith(OPTICAL_EXTEND):
            mesh = extend_optic(mesh, axis, delta, name)
            project.replace(project.components[i], project.parts[i], mesh)
        if project.parts[i].get("subtype") == "normal_part":
            normal_parts.append(k.to_manifold(mesh, name))
    # Ensure all normal material is connected (no detached light collectors).
    total = normal_parts[0]
    for solid in normal_parts[1:]:
        total += solid
    k.require(total.status() == k.mf.Error.NoError and len(total.decompose()) == 1,
              "Assembled keycap is disconnected")
    spread = project.read(next(i for i, n in enumerate(project.names)
                               if n.startswith("Clear light-spreading")))
    mask = project.read(next(i for i, n in enumerate(project.names)
                             if n.startswith("Black optical mask")))
    k.require(np.allclose(spread.bounds[:, 2], [.6, 1.8]), "Spreading Z changed")
    k.require(np.allclose(mask.bounds[:, 2], [.4, .6]), "Mask Z changed")
    k.require(k.projection(mask).covers(k.projection(spread)), "Mask misses spreading region")
    # Retain the same outside inset, including the solid corners.
    k.require(k.projection(body).buffer(1e-6).covers(k.projection(mask)), "Optics extend outside shell")
    project.finish(f"{profile} {size} experimental LED blank", output)
    reopened = k.Project(output)
    for i, name in enumerate(reopened.names):
        k.mesh_check(reopened.read(i), name)
    print(profile, size, source, np.ptp(reopened.body.bounds, axis=0).round(4).tolist(),
          "protected core unchanged", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--template-root", type=Path, default=k.HOME / "templates")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    for profile in ("xda", "xda-ultra-low"):
        for size in SPECS:
            for wide in (False, True):
                create_one(profile, size, wide, args.template_root, force=args.force)


if __name__ == "__main__":
    main()
