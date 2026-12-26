#!/usr/bin/env python3
# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT

"""
JSON-driven keyboard layout generator for custom 3D-printable keycaps.

Supports standard multicolor and LED shine-through keycaps,
configurable legends, and complete keyboard layout generation.

Project: https://github.com/stuartwells4/led-keycaps
"""

"""Regression tests for the delivered templates and material partition."""
import sys
from pathlib import Path
import tempfile
import unittest
import zipfile

import numpy as np
from lxml import etree as E
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import keycap as k


def inspect(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        root = E.fromstring(z.read(k.ROOT))
        cfg = E.fromstring(z.read(k.CFG))
        obj = root.find("m:resources/m:object", k.NS)
        components = obj.find(k.q("components"))
        parts = cfg.find("object").findall("part")
        assert [c.get("objectid") for c in components] == [p.get("id") for p in parts]
        result = {}
        for c, p in zip(components, parts):
            m = E.fromstring(z.read(c.get(k.p("path")).lstrip("/")))
            node = m.find(f"m:resources/m:object[@id='{c.get('objectid')}']", k.NS)
            mesh = k.read_mesh(node, c.get("transform", k.IDENTITY))
            k.mesh_check(mesh, k.getmeta(p, "name"))
            assert int(p.find("mesh_stat").get("face_count")) == len(mesh.faces)
            result[k.getmeta(p, "name")] = (mesh, k.getmeta(p, "extruder"), p.get("subtype"))
        return result, z.read(k.SETTINGS)


class GeneratorTests(unittest.TestCase):
    def run_generator(self, directory, label, arguments):
        out = Path(directory) / (label + ".3mf")
        args = k.parser().parse_args([*arguments, "--output", str(out)])
        k.generate(args)
        return inspect(out)

    def test_all_sizes_standard_and_led(self):
        with tempfile.TemporaryDirectory() as tmp:
            for size in k.SIZES:
                for mode in ("standard", "led"):
                    with self.subTest(size=size, mode=mode):
                        parts, settings = self.run_generator(tmp, f"{size}-{mode}",
                            ["--mode", mode, "--size", size, "--legend", "A"])
                        src = k.Project(k.HOME / "templates" / "led" / f"{size}.3mf")
                        body, body_slot, _ = parts["Body - legend pocket"]
                        legend, legend_slot, _ = parts["Legend - flush inlay"]
                        self.assertEqual((body_slot, legend_slot), ("1", "2"))
                        self.assertAlmostEqual(body.volume + legend.volume, src.body.volume, delta=0.002)
                        self.assertTrue(np.allclose(body.bounds, src.body.bounds, atol=0.00001))
                        self.assertEqual(settings, src.entries[k.SETTINGS])
                        if mode == "standard":
                            self.assertEqual(len(parts), 2)
                            continue
                        self.assertEqual(len(parts), len(src.parts)+1)
                        for i, name in enumerate(src.names[1:], 1):
                            if name.startswith("Black optical mask"):
                                continue
                            mesh, slot, subtype = parts[name]
                            reference = src.read(i)
                            self.assertTrue(np.array_equal(mesh.vertices, reference.vertices), name)
                            self.assertTrue(np.array_equal(mesh.faces, reference.faces), name)
                            self.assertEqual((slot, subtype), ("2", src.parts[i].get("subtype")))
                        mask, slot, subtype = next(v for n, v in parts.items() if n.startswith("Black optical mask"))
                        self.assertEqual((slot, subtype), ("3", "modifier_part"))
                        self.assertTrue(np.allclose(mask.bounds[:, 2], [0.4, 0.6]))
                        self.assertLess(k.projection(mask).intersection(k.projection(legend)).area, 1e-7)

    def test_holes_and_face_down_mirroring(self):
        font = k.HOME / "fonts" / "DejaVuSans-Bold.ttf"
        shape = k.text_shape("O", font)
        self.assertEqual(len(shape.interiors), 1)
        args = k.parser().parse_args(["--legend", "F", "--x", "2", "--y", "3", "-o", "dummy.3mf"])
        geom = k.make_legend(args)
        x0,y0,x1,y1 = geom.bounds
        self.assertAlmostEqual((x0+x1)/2, -2)
        self.assertAlmostEqual((y0+y1)/2, 3)

    def test_original_stl_and_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            parts, _ = self.run_generator(tmp, "original",
                ["--mode","standard","--size","1.5U-wide",
                 "--stl", str(k.HOME/"templates/standard/original-1.5U-wide.stl"),
                 "--legend","ESC","--max-width","10"])
            self.assertEqual(len(parts),2)
            parts, _ = self.run_generator(tmp, "pair",
                ["--mode","led","--legend","7","--shift-legend","&"])
            self.assertEqual(len(parts),8)
            parts, _ = self.run_generator(tmp, "unmasked",
                ["--mode","led","--legend","O","--no-mask"])
            self.assertFalse(any(n.startswith("Black optical") for n in parts))

    def test_svg_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            svg = Path(tmp)/"symbol.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path fill-rule="evenodd" d="M0 0H10V10H0Z M3 3H7V7H3Z"/></svg>')
            shape = k.svg_shape(svg)
            self.assertEqual(len(shape.interiors),1)
            parts,_ = self.run_generator(tmp, "svg", ["--mode","standard","--svg",str(svg)])
            self.assertEqual(len(parts),2)
            with self.assertRaisesRegex(ValueError, "exceeds"):
                self.run_generator(tmp,"oversize",["--mode","led","--legend","A","--height","50"])
            with self.assertRaisesRegex(ValueError,"STL is standard-only"):
                self.run_generator(tmp,"wrongmode",["--mode","led","--legend","A","--stl","some.stl"])
            with self.assertRaisesRegex(ValueError,"face-down"):
                self.run_generator(tmp,"flipped",["--mode","standard","--legend","A","--flip-stl"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
