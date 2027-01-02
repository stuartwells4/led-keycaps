"""Regression tests for the delivered templates and material partition."""
from contextlib import redirect_stdout
import io
import json
import sys
from pathlib import Path
import tempfile
import unittest
import zipfile

import numpy as np
from lxml import etree as E
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import keycap as k
from profiles import PROFILES, EXTENDED_SIZES, LEGACY_SIZES
from tools.extend_templates import SPECS, PITCH, OPTICAL_EXTEND, verify_preserved_region
from tools.export_standard_blanks import standard_blank_path, verify_stl
from version import __version__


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
    def test_cli_version(self):
        with redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as exit_context:
                k.main(["--version"])
        self.assertEqual(exit_context.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), f"LED Keycap Generator {__version__}")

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

    def test_ultra_low_all_sizes_and_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for size in k.SIZES:
                src = k.Project(k.default_led_template("xda-ultra-low", size))
                for mode in ("standard", "led"):
                    with self.subTest(size=size, mode=mode):
                        parts, settings = self.run_generator(tmp, f"ultra-{size}-{mode}",
                            ["--profile", "xda-ultra-low", "--mode", mode, "--size", size, "--legend", "7"])
                        body, body_slot, _ = parts["Body - legend pocket"]
                        legend, legend_slot, _ = parts["Legend - flush inlay"]
                        self.assertEqual((body_slot, legend_slot), ("1", "2"))
                        self.assertTrue(np.allclose(body.bounds, src.body.bounds, atol=0.00001))
                        self.assertTrue(np.allclose(body.bounds[:, 2], [0.0, 6.1], atol=0.00001))
                        self.assertAlmostEqual(body.volume + legend.volume, src.body.volume, delta=0.002)
                        self.assertEqual(settings, src.entries[k.SETTINGS])
                        if mode == "standard":
                            self.assertEqual(len(parts), 2)
                        else:
                            self.assertEqual(len(parts), len(src.parts) + 1)
                            mask, slot, _ = next(v for n, v in parts.items() if n.startswith("Black optical mask"))
                            self.assertEqual(slot, "3")
                            self.assertTrue(np.allclose(mask.bounds[:, 2], [0.4, 0.6]))
                            self.assertLess(k.projection(mask).intersection(k.projection(legend)).area, 1e-7)
            parts, _ = self.run_generator(tmp, "ultra-no-mask",
                ["--profile", "xda-ultra-low", "--mode", "led", "--size", "2U-wide", "--legend", "0", "--no-mask"])
            self.assertFalse(any(n.startswith("Black optical mask") for n in parts))

    def test_stem_slot_adjust_geometry(self):
        # Representative one- and three-socket templates, both profiles,
        # LED and standard modes, with tightening and loosening.
        for profile, size, mode, delta in (
                ("xda-ultra-low", "1U", "led", -0.04),
                ("xda-ultra-low", "2U-wide", "led", 0.10),
                ("xda", "2U", "led", -0.10),
                ("xda-ultra-low", "1U", "standard", 0.10),
                ("xda", "1.5U-wide", "standard", -0.01)):
            with self.subTest(profile=profile, size=size, mode=mode, delta=delta):
                src = k.Project(k.default_led_template(profile, size)).body
                count = 3 if size.startswith("2") else 1
                self.assertIs(k.adjust_stem_slot(src, 0.0, mode), src)
                out = k.adjust_stem_slot(src, delta, mode, count)
                self.assertTrue(np.allclose(src.bounds, out.bounds, rtol=0, atol=1e-5))
                old = k.to_manifold(src, "original")
                new = k.to_manifold(out, "adjusted")
                z = src.bounds[1, 2] - 0.05

                def sections(m, height):
                    return sorted(k.mx_cross_sections(m, height),
                                  key=lambda a: (a[0][0], a[1][0]))

                a, b = sections(old, z), sections(new, z)
                self.assertEqual(len(a), count)
                self.assertEqual(len(b), count)
                for (x, y, *_), (nx, ny, *_) in zip(a, b):
                    for orig, changed in ((x, nx), (y, ny)):
                        expected = orig.copy()
                        expected[1] -= delta/2
                        expected[2] += delta/2
                        self.assertTrue(np.allclose(expected, changed, rtol=0, atol=1e-5))
                if profile == "xda-ultra-low":
                    a, b = sections(old, 2.9), sections(new, 2.9)
                    for (x, y, *_), (nx, ny, *_) in zip(a, b):
                        self.assertAlmostEqual(nx[2]-nx[1], x[2]-x[1] + (0 if mode=="led" else delta), places=5)
                        self.assertAlmostEqual(ny[2]-ny[1], y[2]-y[1] + (0 if mode=="led" else delta), places=5)
                if mode == "led":
                    x0, y0, _ = src.bounds[0]
                    x1, y1, _ = src.bounds[1]
                    region = k.to_manifold(k.prism(k.box(x0-1, y0-1, x1+1, y1+1), -0.01, 3.0), "optical region")
                    a, b = old ^ region, new ^ region
                    self.assertLess(abs((a-b).volume()) + abs((b-a).volume()), 1e-5)

    def test_stem_slot_adjust_generated_led_parts_and_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--profile", "xda-ultra-low", "--mode", "led", "--size", "1U", "--legend", "7", "--height", "4"]
            base, settings = self.run_generator(tmp, "base", args)
            zero, unchanged = self.run_generator(tmp, "zero", [*args, "--stem-slot-adjust", "0.0"])
            adjusted, new_settings = self.run_generator(tmp, "tight", [*args, "--stem-slot-adjust", "-0.04"])
            self.assertEqual(settings, unchanged)
            self.assertEqual(settings, new_settings)
            self.assertEqual(set(base), set(adjusted))
            for name, (mesh, slot, kind) in base.items():
                for parts in (zero, adjusted):
                    other, oslot, okind = parts[name]
                    self.assertEqual((slot, kind), (oslot, okind))
                    if parts is zero or name != "Body - legend pocket":
                        if not (np.array_equal(mesh.vertices, other.vertices)
                                and np.array_equal(mesh.faces, other.faces)):
                            # A fresh boolean operation can retriangulate an
                            # identical solid, so compare occupied volume.
                            a = k.to_manifold(mesh, name)
                            b = k.to_manifold(other, name)
                            self.assertLess(abs((a-b).volume()) + abs((b-a).volume()), 1e-5, name)
            body = adjusted["Body - legend pocket"][0]
            sections = k.mx_cross_sections(k.to_manifold(body, "tight socket"), 5.9)
            self.assertEqual(len(sections), 1)
            x, y, *_ = sections[0]
            self.assertAlmostEqual(x[2]-x[1], 1.256, places=5)
            self.assertAlmostEqual(y[2]-y[1], 1.256, places=5)
            # The deep part of the LED socket keeps the original fit.
            x, y, *_ = k.mx_cross_sections(k.to_manifold(body, "tight socket"), 2.9)[0]
            self.assertAlmostEqual(x[2]-x[1], 1.296, places=5)
            self.assertAlmostEqual(y[2]-y[1], 1.296, places=5)

    def test_stem_slot_reject_invalid_adjustment_and_unknown_geometry(self):
        body = k.Project(k.default_led_template("xda-ultra-low", "1U")).body
        for a in (-0.11, 0.11, 0.005, -0.036):
            with self.subTest(adjustment=a), self.assertRaisesRegex(ValueError, "0.01 mm increments"):
                k.adjust_stem_slot(body, a, "led")
        with self.assertRaisesRegex(ValueError, "straight, axis-aligned"):
            k.adjust_stem_slot(k.trimesh.creation.box(extents=[10,10,6]), -0.04, "standard")

    def test_legend_surface_material_partition(self):
        cases = (
            ("masked-text", ["--legend", "A", "--height", "4"], 0.1, 4),
            ("unmasked-pair", ["--profile", "xda-ultra-low", "--size", "1U",
                               "--legend", "7", "--shift-legend", "&", "--no-mask"], 0.2, 3),
            ("wide-svg", ["--size", "2U-wide", "--svg", str(k.HOME / "svg" / "circle.svg"),
                          "--height", "4", "--y", "0", "--legend-expand", "0.1"], 0.1, 4),
        )
        with tempfile.TemporaryDirectory() as tmp:
            for label, argv, thickness, slot in cases:
                with self.subTest(label=label):
                    base, base_settings = self.run_generator(tmp, label + "-base", ["--mode", "led", *argv])
                    parts, settings = self.run_generator(tmp, label, ["--mode", "led", *argv,
                        "--legend-surface-thickness", str(thickness), "--legend-surface-filament", str(slot)])
                    self.assertEqual(len(parts), len(base) + 1)
                    original = base["Legend - flush inlay"][0]
                    clear, clear_slot, clear_type = parts["Legend - flush inlay"]
                    surface, surface_slot, surface_type = parts["Legend - surface layer"]
                    self.assertEqual((clear_slot, clear_type), ("2", "normal_part"))
                    self.assertEqual((surface_slot, surface_type), (str(slot), "normal_part"))
                    self.assertAlmostEqual(surface.bounds[0, 2], original.bounds[0, 2], places=5)
                    self.assertLess(abs(surface.bounds[0, 2]), 0.002)
                    self.assertAlmostEqual(surface.bounds[1, 2], thickness, places=5)
                    self.assertAlmostEqual(clear.bounds[0, 2], thickness, places=5)
                    self.assertAlmostEqual(clear.bounds[1, 2], original.bounds[1, 2], places=5)
                    self.assertAlmostEqual(clear.volume + surface.volume, original.volume, delta=0.0001)
                    self.assertLess(k.projection(surface).symmetric_difference(k.projection(original)).area, 1e-5)
                    self.assertLess(k.projection(clear).symmetric_difference(k.projection(original)).area, 1e-5)
                    overlap = k.to_manifold(clear, "clear") ^ k.to_manifold(surface, "surface")
                    self.assertLess(abs(overlap.volume()), 1e-8)
                    # The body, mask openings and every original optical part
                    # must be identical to the corresponding unmodified key.
                    for name, (expected, old_slot, subtype) in base.items():
                        if name == "Legend - flush inlay":
                            continue
                        actual, actual_slot, actual_type = parts[name]
                        self.assertEqual((actual_slot, actual_type), (old_slot, subtype))
                        self.assertTrue(np.array_equal(actual.vertices, expected.vertices), name)
                        self.assertTrue(np.array_equal(actual.faces, expected.faces), name)
                    old = json.loads(base_settings)
                    new = json.loads(settings)
                    self.assertEqual(new["filament_type"], ["PETG"] * max(3, slot))
                    self.assertEqual(new["filament_colour"][slot - 1], "#FFFFFF")
                    self.assertEqual(new["filament_multi_colour"][slot - 1], "#FFFFFF")
                    self.assertEqual(new["filament_settings_id"][slot - 1], old["filament_settings_id"][1])
                    self.assertEqual(new["filament_self_index"][-2:], [str(slot)] * 2)
                    self.assertEqual(len(new["flush_volumes_matrix"]), max(3, slot) ** 2)
                    self.assertEqual(len(new["flush_volumes_vector"]), 2 * max(3, slot))
                    self.assertEqual(len(new["nozzle_temperature"]), 2 * max(3, slot))
                    self.assertEqual(new["printer_extruder_variant"], old["printer_extruder_variant"])
                    self.assertEqual(new["layer_height"], old["layer_height"])
                    self.assertEqual(new["initial_layer_print_height"], old["initial_layer_print_height"])
                    for declaration in new["filament_dev_value_count"]:
                        name, values = declaration.split(":")
                        counts = [int(x) for x in values.split(",")]
                        self.assertEqual(len(counts), max(3, slot))
                        self.assertEqual(sum(counts), len(new[name]))
                    if slot == 4:
                        for i in range(3):
                            for j in range(3):
                                self.assertEqual(new["flush_volumes_matrix"][4*i+j],
                                                 old["flush_volumes_matrix"][3*i+j])

    def test_legend_surface_invalid_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for args, message in (
                (["--mode", "standard"], "LED-only"),
                (["--mode", "led", "--legend-surface-filament", "3"], "requires --no-mask"),
            ):
                with self.subTest(args=args), self.assertRaisesRegex(ValueError, message):
                    k.generate(k.parser().parse_args([*args, "--legend", "A", "--legend-surface-thickness",
                                                     "0.1", "-o", str(Path(tmp) / "invalid.3mf")]))
            with redirect_stdout(io.StringIO()):
                parts, settings = self.run_generator(tmp, "disabled",
                    ["--mode", "led", "--legend", "A", "--legend-surface-thickness", "0"])
            src = k.Project(k.default_led_template("xda", "1U"))
            self.assertNotIn("Legend - surface layer", parts)
            self.assertEqual(settings, src.entries[k.SETTINGS])

    def test_extended_template_dimensions_and_preserved_sockets(self):
        for profile in PROFILES:
            for size in EXTENDED_SIZES:
                with self.subTest(profile=profile, size=size):
                    base = size.removesuffix("-wide")
                    units, source_size, start, _ = SPECS[base]
                    wide = size.endswith("-wide")
                    if wide and source_size != "1U":
                        source_size += "-wide"
                    axis = 0 if wide else 1
                    src = k.Project(k.default_led_template(profile, source_size))
                    dst = k.Project(k.default_led_template(profile, size))
                    self.assertEqual(len(dst.parts), len(src.parts))
                    self.assertAlmostEqual(dst.body.extents[axis], 18.0 + (units-1)*PITCH, places=5)
                    self.assertTrue(np.allclose(np.delete(dst.body.bounds, axis, 1),
                                                np.delete(src.body.bounds, axis, 1)))
                    verify_preserved_region(src.body, dst.body, axis, start)
                    for i, name in enumerate(src.names[1:], 1):
                        self.assertEqual(name, dst.names[i])
                        a, b = src.read(i), dst.read(i)
                        self.assertEqual(k.getmeta(src.parts[i], "extruder"), k.getmeta(dst.parts[i], "extruder"))
                        if name.startswith(OPTICAL_EXTEND):
                            self.assertTrue(np.allclose(np.delete(a.bounds, axis, 1), np.delete(b.bounds, axis, 1)))
                            self.assertAlmostEqual(b.extents[axis]-a.extents[axis],
                                                   dst.body.extents[axis]-src.body.extents[axis], places=5)
                        else:
                            self.assertTrue(np.array_equal(a.vertices, b.vertices), name)
                            self.assertTrue(np.array_equal(a.faces, b.faces), name)

    def test_standard_blank_stls(self):
        # Standalone blank STL assets for all profiles and orientations.
        for profile in PROFILES:
            for size in k.SIZES:
                with self.subTest(profile=profile, size=size):
                    reference = k.Project(k.default_led_template(profile, size)).body
                    path = standard_blank_path(profile, size)
                    self.assertTrue(path.is_file())
                    if profile == "xda" and size in LEGACY_SIZES:
                        # Preserve the original five STL assets byte-for-byte.
                        mesh = k.load_stl(path)
                        k.check_face_down(mesh)
                        self.assertEqual(len(mesh.split(only_watertight=False)), 1)
                        self.assertTrue(np.allclose(mesh.bounds, reference.bounds, atol=1e-5, rtol=0))
                        self.assertAlmostEqual(mesh.volume, reference.volume, delta=0.002)
                    else:
                        verify_stl(path, reference)

    def test_new_stl_as_generator_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            for profile, size in (("xda", "1.25U"), ("xda-ultra-low", "2.75U-wide")):
                with self.subTest(profile=profile, size=size):
                    path = standard_blank_path(profile, size)
                    parts, _ = self.run_generator(tmp, f"stl-{profile}-{size}",
                        ["--profile", profile, "--size", size, "--mode", "standard",
                         "--stl", str(path), "--legend", "A"])
                    self.assertEqual(len(parts), 2)
                    body, _, _ = parts["Body - legend pocket"]
                    legend, _, _ = parts["Legend - flush inlay"]
                    self.assertAlmostEqual(body.volume + legend.volume,
                        k.load_stl(path).volume, delta=0.002)

    def test_holes_and_face_down_mirroring(self):
        font = k.HOME / "fonts" / "DejaVuSans-Bold.ttf"
        shape = k.text_shape("O", font)
        self.assertEqual(len(shape.interiors), 1)
        args = k.parser().parse_args(["--legend", "F", "--x", "2", "--y", "3", "-o", "dummy.3mf"])
        geom = k.make_legend(args)
        x0,y0,x1,y1 = geom.bounds
        self.assertAlmostEqual((x0+x1)/2, -2)
        self.assertAlmostEqual((y0+y1)/2, 3)

    def test_legacy_pair_rotation_and_placement(self):
        args = k.parser().parse_args(["--legend", "7", "--shift-legend", "&", "--height", "3.5",
            "--gap", "0.8", "--rotate", "35", "--max-width", "5", "--x", "1", "--y", "2",
            "-o", "dummy.3mf"])
        main = k.size_shape(k.text_shape(args.legend, args.font), args.height)
        shift = k.size_shape(k.text_shape(args.shift_legend, args.font), args.height)
        main = k.affinity.translate(main, xoff=-main.bounds[0]+args.gap/2)
        shift = k.affinity.translate(shift, xoff=-shift.bounds[2]-args.gap/2)
        expected = k.unary_union([main, shift])
        x0,y0,x1,y1 = expected.bounds
        expected = k.affinity.translate(expected, -(x0+x1)/2, -(y0+y1)/2)
        factor = min(1, args.max_width/(x1-x0))
        expected = k.affinity.scale(expected, factor, factor, origin=(0,0))
        expected = k.affinity.rotate(expected, args.rotate, origin=(0,0))
        expected = k.affinity.translate(expected, args.x, args.y)
        expected = k.affinity.scale(expected, -1, 1, origin=(0,0))
        self.assertLess(k.make_legend(args).symmetric_difference(expected).area, 1e-9)

    def test_independent_shift_geometry(self):
        def shapes(*options):
            args = k.parser().parse_args(["--legend", "I", "--shift-legend", "I",
                                          "-o", "dummy.3mf", *options])
            geom = k.make_legend(args)
            # Installed left is positive X in the face-down mesh.
            return sorted(geom.geoms, key=lambda g: g.bounds[0])

        def dimensions(shape):
            x0, y0, x1, y1 = shape.bounds
            return ((x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0)

        primary, shift = shapes("--y", "2", "--shift-y", "4", "--gap", "1.5")
        self.assertAlmostEqual(dimensions(primary)[1], 2)
        self.assertAlmostEqual(dimensions(shift)[1], 4)
        self.assertAlmostEqual(shift.bounds[0] - primary.bounds[2], 1.5)
        primary, shift = shapes("--x", "2.5", "--shift-x", "-2.5", "--y", "2",
                                "--shift-y", "4", "--shift-height", "2", "--shift-rotate", "90")
        self.assertAlmostEqual(dimensions(primary)[0], -2.5)
        self.assertAlmostEqual(dimensions(shift)[0], 2.5)
        self.assertAlmostEqual(dimensions(primary)[3], 3.5)
        self.assertAlmostEqual(dimensions(shift)[2], 2)
        primary, shift = shapes("--x", "2", "--shift-x", "-2", "--max-width", "4.5")
        self.assertAlmostEqual(dimensions(primary)[0], -2)
        self.assertAlmostEqual(dimensions(shift)[0], 2)
        self.assertLessEqual(shift.bounds[2] - primary.bounds[0], 4.5 + 1e-8)
        with self.assertRaisesRegex(ValueError, "cannot fit"):
            shapes("--x", "3", "--shift-x", "-3", "--max-width", "5")

    def test_independent_pair_printable_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ("standard", "led"):
                parts, _ = self.run_generator(tmp, mode, ["--mode", mode, "--legend", "7",
                    "--shift-legend", "&", "--y", "2", "--shift-y", "3.5",
                    "--shift-height", "2.8", "--gap", "1.5", "--max-width", "10.5"])
                legend = parts["Legend - flush inlay"][0]
                if mode == "led":
                    mask = next(v[0] for n, v in parts.items() if n.startswith("Black optical mask"))
                    self.assertLess(k.projection(mask).intersection(k.projection(legend)).area, 1e-7)
            with self.assertRaisesRegex(ValueError, "require --shift-legend"):
                self.run_generator(tmp, "invalid", ["--legend", "A", "--shift-y", "4"])

    def test_legend_expand_geometry(self):
        def shape(*options):
            args = k.parser().parse_args(["--legend", "O", "--x", "1", "--y", "2",
                                          "-o", "dummy.3mf", *options])
            return k.make_legend(args)

        original = shape()
        self.assertTrue(original.equals_exact(shape("--legend-expand", "0"), 0.0))
        expanded = shape("--legend-expand", "0.05")
        self.assertTrue(expanded.covers(original))
        self.assertGreater(expanded.area, original.area)
        self.assertEqual(len(expanded.interiors), 1)
        for i, before, after in zip(range(4), original.bounds, expanded.bounds):
            self.assertAlmostEqual(after - before, -0.05 if i < 2 else 0.05, delta=0.0005)
        bounded = shape("--max-width", "2.0", "--legend-expand", "0.1")
        self.assertLessEqual(bounded.bounds[2] - bounded.bounds[0], 2.0001)

        # The paired-legend and independent-position branches also thicken both outlines.
        for pair_opts in ([], ["--shift-y", "3.5"]):
            pair = shape("--shift-legend", "I", *pair_opts)
            thick_pair = shape("--shift-legend", "I", "--legend-expand", "0.05", *pair_opts)
            self.assertTrue(thick_pair.covers(pair))
            self.assertEqual(len(thick_pair.geoms), len(pair.geoms))
        for value in ("-0.05", "nan", "inf"):
            with self.assertRaisesRegex(ValueError, "finite nonnegative"):
                shape("--legend-expand", value)
        with self.assertRaisesRegex(ValueError, "twice"):
            shape("--max-width", "0.1", "--legend-expand", "0.05")

    def test_legend_expand_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            svg = Path(tmp)/"symbol.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path fill-rule="evenodd" d="M0 0H10V10H0Z M3 3H7V7H3Z"/></svg>')
            args = k.parser().parse_args(["--svg", str(svg), "--height", "4", "--legend-expand", "0.05", "-o", "dummy.3mf"])
            geom = k.make_legend(args)
            self.assertAlmostEqual(geom.bounds[2] - geom.bounds[0], 4.1)
            self.assertEqual(len(geom.interiors), 1)
            hole = k.Polygon(geom.interiors[0])
            self.assertAlmostEqual(hole.bounds[2] - hole.bounds[0], 1.5)

    def test_legend_expand_printable_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ("standard", "led"):
                with self.subTest(mode=mode):
                    args = ["--mode", mode, "--legend", "A", "--y", "2"]
                    base, _ = self.run_generator(tmp, mode+"-base", args)
                    thick, _ = self.run_generator(tmp, mode+"-thick", args+["--legend-expand", "0.05"])
                    old = base["Legend - flush inlay"][0]
                    new = thick["Legend - flush inlay"][0]
                    self.assertGreater(new.volume, old.volume)
                    body_old = base["Body - legend pocket"][0]
                    body_new = thick["Body - legend pocket"][0]
                    self.assertAlmostEqual(old.volume+body_old.volume, new.volume+body_new.volume, delta=0.002)
                    if mode == "led":
                        mask = next(v[0] for n, v in thick.items() if n.startswith("Black optical mask"))
                        self.assertLess(k.projection(mask).intersection(k.projection(new)).area, 1e-7)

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

    def test_bootstrap_svg_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Filled paths close implicitly under SVG fill rules, even without Z.
            svg = Path(tmp) / "implicit.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" class="bi bi-test" fill="currentColor"><path d="M0 0H10V10H0"/></svg>')
            self.assertAlmostEqual(k.svg_shape(svg).area, 100.0)
            svg.write_text('<?xml-stylesheet href="external.css" type="text/css"?><svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0H10V10H0Z"/></svg>')
            with self.assertRaisesRegex(ValueError, "stylesheets"):
                k.svg_shape(svg)
        # Exercise the actual downloaded icons. Some contain extremely close
        # vertices that otherwise produce non-watertight earcut meshes.
        for svg in sorted((k.HOME / "svg").glob("*.svg")):
            with self.subTest(svg=svg.name):
                args = k.parser().parse_args(["--svg", str(svg), "--height", "5",
                    "--max-width", "8.5", "-o", "dummy.3mf"])
                geom = k.make_legend(args)
                self.assertTrue(geom.is_valid)
                mesh = k.prism(geom, 0.0, 0.8)
                self.assertTrue(mesh.is_watertight)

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
