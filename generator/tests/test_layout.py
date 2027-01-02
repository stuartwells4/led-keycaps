"""Layout parser/planner tests; geometry smoke test runs when available."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generate_layout as gl
from profiles import EXTENDED_SIZES
from version import __version__

EXAMPLE = gl.HOME / "layouts" / "ergodox-ez-qwerty.json"


def sample(keys, defaults=None):
    return {"schema_version": 1, "name": "test-layout",
            "defaults": defaults or {}, "sections": [{"id": "test", "rows": [keys]}]}


def write_layout(root, data):
    p = Path(root) / "layout.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


class FakeEngine:
    """Test dispatch and error reporting without invoking mesh operations."""
    def __init__(self, fail=None):
        self.fail = fail
        self.calls = []

    def parser(self):
        p = argparse.ArgumentParser()
        for field in ("mode", "size", "profile", "legend", "shift-legend", "svg", "font",
                      "template", "stl", "output", "height", "max-width", "gap",
                      "x", "y", "rotate", "depth", "mask-margin",
                      "shift-x", "shift-y", "shift-height", "shift-rotate", "legend-expand",
                      "legend-surface-thickness", "legend-surface-filament", "stem-slot-adjust"):
            p.add_argument("--" + field)
        for field in ("no-mask", "force", "flip-stl"):
            p.add_argument("--" + field, action="store_true")
        return p

    def generate(self, args):
        self.calls.append(args)
        if args.legend == self.fail:
            raise ValueError("simulated generation failure")
        Path(args.output).write_bytes(b"test marker; not geometry")


class LayoutTests(unittest.TestCase):
    def test_cli_version(self):
        with redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as exit_context:
                gl.main(["--version"])
        self.assertEqual(exit_context.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), f"LED Keycap Generator {__version__}")

    @unittest.skipUnless(importlib.util.find_spec("jsonschema") is not None,
                         "Optional JSON schema test dependency not installed")
    def test_bundled_layout_json_schema(self):
        import jsonschema
        directory = gl.HOME / "layouts"
        schema = json.loads((directory / "layout.schema.json").read_text(encoding="utf-8"))
        validator_class = jsonschema.validators.validator_for(schema)
        validator_class.check_schema(schema)
        validator = validator_class(schema)
        for path in sorted(directory.glob("*.json")):
            if path.name == "layout.schema.json":
                continue
            with self.subTest(layout=path.name):
                validator.validate(json.loads(path.read_text(encoding="utf-8")))

    def test_ergodox_counts_default_modes_and_selection(self):
        layout = gl.load_layout(EXAMPLE)
        self.assertEqual(len(layout.keys), 76)
        self.assertEqual(layout.sections, ("left-main", "left-thumb", "right-main", "right-thumb"))
        self.assertEqual([sum(k.section == s for k in layout.keys) for s in layout.sections],
                         [32, 6, 32, 6])
        with tempfile.TemporaryDirectory() as tmp:
            jobs = gl.plan(layout, Path(tmp) / "generated")
            self.assertEqual(len(jobs), 76)
            self.assertEqual(sum(j.options["mode"] == "led" for j in jobs), 48)
            self.assertEqual(len({j.output.name for j in jobs}), 76)
            icons = [j for j in jobs if j.options.get("svg")]
            self.assertEqual(len(icons), 19)
            self.assertTrue(all(j.options["legend_expand"] == 0.25 for j in icons))
            self.assertEqual(next(j for j in jobs if j.key.id == "L-r3-c2").options["height"], 4.0)
            self.assertEqual(next(j for j in jobs if j.key.id == "R-r4-c4").options["height"], 2.2)
            self.assertTrue(all(j.options["x"] == 0 and j.options["y"] == 0 for j in icons))
            mute = next(j for j in icons if j.key.id == "L-r1-c7")
            self.assertEqual(mute.options["svg"].name, "volume-mute.svg")
            self.assertEqual(len(gl.plan(layout, tmp, sections=["left-thumb"])), 6)
            j = gl.plan(layout, tmp, only=["R-r1-c3"])[0]
            self.assertEqual(j.options["legend"], "7")
            self.assertEqual(j.options["shift_legend"], "&")
            self.assertIn("--shift-legend=&", j.argv)
            self.assertFalse((Path(tmp) / "generated").exists())

    def test_ultra_low_numpad_and_profile_overrides(self):
        layout = gl.load_layout(gl.HOME / "layouts" / "numpad-ultra-low.json")
        self.assertEqual(layout.name, "numpad-ultra-low")
        with tempfile.TemporaryDirectory() as tmp:
            jobs = gl.plan(layout, tmp)
            self.assertEqual(len(jobs), 26)
            self.assertEqual([sum(j.key.row == row for j in jobs) for row in range(1, 7)],
                             [4, 5, 5, 4, 5, 3])
            self.assertEqual([j.key.id for j in jobs if j.key.row == 6],
                             ["num-m5", "num-0", "num-dot"])
            self.assertEqual({j.options["legend"] for j in jobs if j.options.get("legend") is not None},
                             set("0123456789+/*-.") | {"num", "M1", "M2", "M3", "M4", "M5"})
            svg_legends = {j.key.id: j.options["svg"].name for j in jobs if j.options.get("svg")}
            self.assertEqual(svg_legends, {"num-circle": "circle.svg", "num-triangle": "triangle.svg",
                                          "num-square": "square.svg", "num-X": "x-lg.svg",
                                          "num-enter": "arrow-return-left.svg"})
            for j in jobs:
                opts = j.options
                expected = {"num-0": "2U-wide", "num-plus": "2U", "num-enter": "2U"}.get(j.key.id, "1U")
                self.assertEqual(opts["size"], expected)
                self.assertEqual(opts["profile"], "xda-ultra-low")
                self.assertEqual(opts["template"], gl.HOME / "templates" / "xda-ultra-low" / "led" / (expected + ".3mf"))
                self.assertIn("--profile=xda-ultra-low", j.argv)
                self.assertTrue(opts["optical_mask"])
                self.assertEqual(gl.manifest_row(j, "generated")["profile"], "xda-ultra-low")
            standard = gl.plan(layout, tmp, mode_override="standard")
            self.assertTrue(all(j.options["stl"] is None and not j.options["optical_mask"] for j in standard))
            self.assertTrue(all(not any(a.startswith("--stl=") for a in j.argv) for j in standard))
            unmasked = gl.plan(layout, tmp, no_mask=True)
            self.assertTrue(all("--no-mask" in j.argv for j in unmasked))
            normal = gl.plan(layout, tmp, profile_override="xda")
            self.assertTrue(all(j.options["template"].parent == gl.HOME / "templates" / "led" for j in normal))
            mixed = sample([{"id": "a", "legend": "A", "profile": "xda"},
                            {"id": "b", "legend": "B"}], {"profile": "xda-ultra-low"})
            mixed_jobs = gl.plan(gl.load_layout(write_layout(tmp, mixed)), tmp)
            self.assertEqual([j.options["profile"] for j in mixed_jobs], ["xda", "xda-ultra-low"])
            mixed["defaults"]["profile"] = "unknown"
            with self.assertRaises(gl.LayoutError):
                gl.load_layout(write_layout(tmp, mixed))

    def test_extended_sizes_plan_both_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for profile in gl.PROFILES:
                for mode in ("standard", "led"):
                    layout = gl.load_layout(write_layout(tmp, sample(
                        [{"id": f"key-{i}", "legend": "A", "size": size}
                         for i, size in enumerate(EXTENDED_SIZES)],
                        {"profile": profile, "mode": mode})))
                    jobs = gl.plan(layout, tmp)
                    self.assertEqual(len(jobs), 8)
                    for job in jobs:
                        self.assertTrue(job.options["template"].is_file())
                        self.assertIsNone(job.options.get("stl"))
                        self.assertFalse(any(a.startswith("--stl=") for a in job.argv))

    def test_independent_shift_options_and_inheritance(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = sample([
                {"id": "a", "legend": "7", "shift_legend": "&", "shift_y": 4,
                 "shift_x": -2.5, "shift_rotate": 10},
                {"id": "b", "legend": "8", "shift_legend": "*", "shift_height": None},
                {"id": "c", "legend": "A"}],
                {"shift_y": 3.5, "shift_height": 2.8, "y": 2.0})
            jobs = gl.plan(gl.load_layout(write_layout(tmp, data)), tmp)
            self.assertIn("--shift-y=4", jobs[0].argv)
            self.assertIn("--shift-x=-2.5", jobs[0].argv)
            self.assertIn("--shift-rotate=10", jobs[0].argv)
            self.assertIn("--shift-height=2.8", jobs[0].argv)
            self.assertIn("--shift-y=3.5", jobs[1].argv)
            self.assertNotIn("--shift-height=2.8", jobs[1].argv)
            self.assertFalse(any(a.startswith("--shift-") for a in jobs[2].argv))
            self.assertEqual(gl.manifest_row(jobs[0], "generated")["shift_x"], -2.5)
            with redirect_stdout(io.StringIO()):
                engine = FakeEngine()
                results = gl.run_jobs(jobs, engine)
            self.assertTrue(all(r["status"] == "generated" for r in results))
            self.assertEqual(engine.calls[0].shift_y, "4")
            self.assertIsNone(engine.calls[2].shift_y)

    def test_legend_expansion_inheritance_and_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "symbol.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0H1V1H0Z"/></svg>')
            data = sample([
                {"id": "a", "legend": "A"},
                {"id": "b", "legend": "7", "shift_legend": "&", "legend_expand": 0.0},
                {"id": "c", "svg": "symbol.svg", "legend_expand": 0.075},
            ], {"legend_expand": 0.05})
            jobs = gl.plan(gl.load_layout(write_layout(root, data)), root / "out")
            self.assertEqual([j.options["legend_expand"] for j in jobs], [0.05, 0.0, 0.075])
            self.assertIn("--legend-expand=0.05", jobs[0].argv)
            self.assertIn("--legend-expand=0.0", jobs[1].argv)
            self.assertIn("--legend-expand=0.075", jobs[2].argv)
            self.assertEqual(gl.manifest_row(jobs[0], "generated")["legend_expand"], 0.05)
            with redirect_stdout(io.StringIO()):
                engine = FakeEngine(fail="never")
                results = gl.run_jobs(jobs, engine)
            self.assertTrue(all(r["status"] == "generated" for r in results))
            self.assertEqual([a.legend_expand for a in engine.calls], ["0.05", "0.0", "0.075"])

    def test_invalid_legend_expansion(self):
        for value in (-0.1, True, None, "0.05", float("inf"), float("nan")):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                data = sample([{"id": "a", "legend": "A", "legend_expand": value}])
                with self.assertRaisesRegex(gl.LayoutError, "legend_expand"):
                    gl.load_layout(write_layout(tmp, data))
        with tempfile.TemporaryDirectory() as tmp:
            data = sample([{"id": "a", "legend": "A", "max_width": 0.1}],
                          {"legend_expand": 0.05})
            with self.assertRaisesRegex(gl.LayoutError, "max_width must exceed"):
                gl.plan(gl.load_layout(write_layout(tmp, data)), tmp)

    def test_surface_layer_inheritance_and_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = sample([
                {"id": "a", "legend": "A"},
                {"id": "b", "legend": "B", "legend_surface_thickness": 0.0},
                {"id": "c", "legend": "C", "mode": "standard"},
                {"id": "d", "legend": "D", "optical_mask": False, "legend_surface_filament": 3},
            ], {"mode": "led", "legend_surface_thickness": 0.1})
            layout = gl.load_layout(write_layout(tmp, data))
            jobs = gl.plan(layout, Path(tmp) / "out")
            self.assertEqual([j.options["legend_surface_thickness"] for j in jobs], [0.1, 0.0, 0.0, 0.1])
            self.assertIn("--legend-surface-thickness=0.1", jobs[0].argv)
            self.assertIn("--legend-surface-filament=4", jobs[0].argv)
            self.assertIn("--legend-surface-filament=3", jobs[3].argv)
            self.assertEqual(gl.manifest_row(jobs[0], "generated")["legend_surface_filament"], 4)
            self.assertIsNone(gl.manifest_row(jobs[2], "generated")["legend_surface_filament"])
            with redirect_stdout(io.StringIO()):
                engine = FakeEngine(fail="never")
                results = gl.run_jobs(jobs, engine)
            self.assertTrue(all(r["status"] == "generated" for r in results))
            self.assertEqual([a.legend_surface_thickness for a in engine.calls], ["0.1", "0.0", "0.0", "0.1"])
            overrides = gl.plan(layout, Path(tmp) / "overrides", no_mask=True,
                                surface_thickness_override=0.2, surface_filament_override=3)
            self.assertEqual([j.options["legend_surface_thickness"] for j in overrides], [0.2, 0.2, 0.0, 0.2])
            self.assertEqual(overrides[0].options["legend_surface_filament"], 3)
            with self.assertRaisesRegex(gl.LayoutError, "requires optical_mask=false"):
                gl.plan(layout, Path(tmp) / "bad", surface_filament_override=3)

    def test_stem_slot_adjust_inheritance_dispatch_and_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = sample([
                {"id": "a", "legend": "A"},
                {"id": "b", "legend": "B", "stem_slot_adjust": 0.0},
                {"id": "c", "legend": "C", "mode": "standard", "stem_slot_adjust": 0.1},
                {"id": "d", "legend": "D", "stem_slot_adjust": -0.1},
            ], {"mode": "led", "stem_slot_adjust": -0.04})
            layout = gl.load_layout(write_layout(tmp, data))
            jobs = gl.plan(layout, Path(tmp) / "out")
            self.assertEqual([j.options["stem_slot_adjust"] for j in jobs], [-0.04, 0.0, 0.1, -0.1])
            self.assertIn("--stem-slot-adjust=-0.04", jobs[0].argv)
            self.assertEqual(gl.manifest_row(jobs[2], "generated")["stem_slot_adjust"], 0.1)
            with redirect_stdout(io.StringIO()):
                engine = FakeEngine(fail="never")
                results = gl.run_jobs(jobs, engine)
            self.assertTrue(all(r["status"] == "generated" for r in results))
            self.assertEqual([a.stem_slot_adjust for a in engine.calls], ["-0.04", "0.0", "0.1", "-0.1"])
            overrides = gl.plan(layout, Path(tmp) / "overrides", stem_slot_adjust_override=0.01)
            self.assertEqual([j.options["stem_slot_adjust"] for j in overrides], [0.01]*4)
            args = gl.parser().parse_args([str(layout.path), "--stem-slot-adjust", "-0.04"])
            self.assertEqual(args.stem_slot_adjust, -0.04)
            with self.assertRaisesRegex(gl.LayoutError, "stem slot"):
                gl.plan(layout, Path(tmp) / "bad", stem_slot_adjust_override=0.015)

    def test_stem_slot_adjust_default_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = gl.load_layout(write_layout(tmp, sample([{"id": "a", "legend": "A"}])))
            self.assertEqual(gl.plan(layout, Path(tmp) / "out")[0].options["stem_slot_adjust"], 0.0)
        for val in [-0.11, 0.11, 0.005, -0.036, None, True, "0.04", float("nan")]:
            with self.subTest(value=val), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(gl.LayoutError, "stem_slot_adjust"):
                    gl.load_layout(write_layout(tmp, sample([{"id": "a", "legend": "A", "stem_slot_adjust": val}])))

    def test_invalid_legend_surface_options(self):
        for name, vals in (("legend_surface_thickness", [-0.1, 0.05, 0.3, None, True, "0.1"]),
                           ("legend_surface_filament", [1, 2, 5, 4.0, None, True, "4"])):
            for val in vals:
                with self.subTest(name=name, value=val), tempfile.TemporaryDirectory() as tmp:
                    with self.assertRaisesRegex(gl.LayoutError, name):
                        gl.load_layout(write_layout(tmp, sample([{"id": "a", "legend": "A", name: val}])))

    def test_invalid_shift_options(self):
        for fields, error in [
            ({"shift_height": 0}, "positive"),
            ({"shift_y": True}, "finite number"),
            ({"shift_x": float("inf")}, "finite number"),
            ({"shift_rotate": "90"}, "finite number"),
        ]:
            with self.subTest(fields=fields), tempfile.TemporaryDirectory() as tmp:
                data = sample([{"id": "a", "legend": "7", "shift_legend": "&", **fields}])
                with self.assertRaisesRegex(gl.LayoutError, error):
                    gl.load_layout(write_layout(tmp, data))
        with tempfile.TemporaryDirectory() as tmp:
            data = sample([{"id": "a", "legend": "A", "shift_y": 4}])
            with self.assertRaisesRegex(gl.LayoutError, "require shift_legend"):
                gl.load_layout(write_layout(tmp, data))

    def test_override_mode_and_mask_and_symbol_escaping(self):
        layout = gl.load_layout(EXAMPLE)
        with tempfile.TemporaryDirectory() as tmp:
            jobs = gl.plan(layout, tmp, mode_override="standard")
            self.assertEqual(len(jobs), 76)
            self.assertTrue(all(j.options["mode"] == "standard" and not j.options["optical_mask"] for j in jobs))
            self.assertTrue(all("--no-mask" not in j.argv for j in jobs))
            jobs = gl.plan(layout, tmp, mode_override="led", no_mask=True)
            self.assertTrue(all(j.options["mode"] == "led" and not j.options["optical_mask"] for j in jobs))
            self.assertTrue(all("--no-mask" in j.argv for j in jobs))
            dash = next(j for j in jobs if j.key.id == "R-r1-c7")
            self.assertIn("--legend=-", dash.argv)

    def test_defaults_relative_paths_and_disabled_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            custom = p / "custom.stl"
            custom.write_bytes(b"placeholder for dry-run")
            data = sample([{"id": "a", "legend": "A", "stl": "custom.stl"},
                           {"id": "b", "legend": "B", "stl": None, "height": 2.5},
                           {"id": "c", "enabled": False}],
                          {"mode": "standard", "stl": "custom.stl", "optical_mask": True})
            data["expected_keys"] = 3
            layout = gl.load_layout(write_layout(p,data))
            jobs = gl.plan(layout,p/"out")
            self.assertEqual(len(jobs),2)
            self.assertEqual(jobs[0].options["stl"],custom)
            self.assertEqual(jobs[1].options["stl"],gl.HOME/"templates/standard/1U.stl")
            self.assertFalse(jobs[0].options["optical_mask"])
            self.assertEqual(jobs[1].options["height"],2.5)
            with self.assertRaisesRegex(gl.LayoutError,"disabled"):
                gl.plan(layout,p/"out",only=["c"])
            with self.assertRaisesRegex(gl.LayoutError,"LED mode cannot use stl"):
                gl.plan(layout,p/"out",mode_override="led",only=["a"])

    def test_invalid_config_and_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=[
                (sample([{"id":"a","legend":"A"},{"id":"A","legend":"B"}]),"Duplicate key id"),
                (sample([{"id":"../escape","legend":"A"}]),"start with"),
                (sample([{"id":"a","legend":"A","heigth":3}]),"unknown field"),
                (sample([{"id":"a","legend":"A","optical_mask":"false"}]),"expected true or false"),
                (sample([{"id":"a","legend":"A","height":0}]),"positive"),
                (sample([{"id":"a","legend":"A","size":"5U"}]),"choose"),
                (sample([{"id":"a","legend":"A","svg":"b.svg"}]),"not both"),
                (sample([{"id":"a","shift_legend":"B"}]),"needs a legend"),
                ({**sample([{"id":"a","legend":"A"}]),"expected_keys":2},"expected 2"),
            ]
            for data, pattern in bad:
                with self.subTest(pattern=pattern):
                    with self.assertRaisesRegex(gl.LayoutError,pattern):
                        gl.load_layout(write_layout(tmp,data))
            p=Path(tmp)/"duplicate.json"
            p.write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaisesRegex(gl.LayoutError,"Duplicate JSON field"):
                gl.load_layout(p)
            layout=gl.load_layout(EXAMPLE)
            with self.assertRaisesRegex(gl.LayoutError,"Unknown key"):
                gl.plan(layout,tmp,only=["not-a-key"])
            with self.assertRaisesRegex(gl.LayoutError,"outside"):
                gl.plan(layout,tmp,only=["R-t1"],sections=["left-thumb"])

    def test_collision_and_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            layout=gl.load_layout(EXAMPLE)
            (p/"L-r1-c2.3mf").write_bytes(b"original")
            with self.assertRaisesRegex(gl.LayoutError,"Output already exists"):
                gl.plan(layout,p,only=["L-r1-c2"])
            jobs=gl.plan(layout,p,only=["L-r1-c2"],force=True)
            self.assertIn("--force",jobs[0].argv)
            self.assertEqual((p/"L-r1-c2.3mf").read_bytes(),b"original")

    def test_dry_run_no_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"out"
            report=root/"report.json"
            with redirect_stdout(io.StringIO()) as output:
                status=gl.main([str(EXAMPLE),"--only","L-r1-c2","R-r1-c3","--output-dir",str(root),
                                "--manifest",str(report),"--dry-run"])
            self.assertEqual(status,0)
            self.assertIn("2 selected",output.getvalue())
            self.assertFalse(root.exists())

    def test_dispatch_stop_continue_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            layout=gl.load_layout(write_layout(p,sample([{"id":"a","legend":"A"},
                                                            {"id":"b","legend":"B"},
                                                            {"id":"c","legend":"C"}])))
            jobs=gl.plan(layout,p/"stop")
            engine=FakeEngine(fail="B")
            with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
                results=gl.run_jobs(jobs,engine,keep_going=False)
            self.assertEqual([r["status"] for r in results],["generated","failed","not-run"])
            self.assertEqual(len(engine.calls),2)
            jobs=gl.plan(layout,p/"continue")
            with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
                results=gl.run_jobs(jobs,FakeEngine(fail="B"),keep_going=True)
            self.assertEqual([r["status"] for r in results],["generated","failed","generated"])
            report=p/"report.json"
            gl.write_manifest(report,layout,results)
            payload=json.loads(report.read_text())
            self.assertEqual(payload["total_positions"],3)
            self.assertEqual(payload["generator_version"], __version__)
            self.assertEqual(payload["keys"][1]["error"],"simulated generation failure")

    @unittest.skipUnless(all(importlib.util.find_spec(m) is not None for m in
                            ("manifold3d","trimesh","shapely","mapbox_earcut","fontTools","lxml")),
                         "Native geometry dependencies not installed")
    def test_real_engine_smoke(self):
        import keycap
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            layout=gl.load_layout(EXAMPLE)
            jobs=gl.plan(layout,tmp,only=["R-r1-c3","L-r2-c1"])
            with redirect_stdout(io.StringIO()):
                results=gl.run_jobs(jobs,keycap)
            self.assertTrue(all(r["status"]=="generated" for r in results),results)
            for job in jobs:
                with zipfile.ZipFile(job.output) as z:
                    self.assertIsNone(z.testzip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
