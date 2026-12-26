#!/usr/bin/env python3
# Copyright (c) 2026 Stuart Wells
# SPDX-License-Identifier: MIT

"""
JSON-driven keyboard layout generator for custom 3D-printable keycaps.

Supports standard multicolor and LED shine-through keycaps,
configurable legends, and complete keyboard layout generation.

Project: https://github.com/stuartwells4/led-keycaps
"""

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
        for field in ("mode", "size", "legend", "shift-legend", "svg", "font",
                      "template", "stl", "output", "height", "max-width", "gap",
                      "x", "y", "rotate", "depth", "mask-margin"):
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
            self.assertEqual(len(gl.plan(layout, tmp, sections=["left-thumb"])), 6)
            j = gl.plan(layout, tmp, only=["R-r1-c3"])[0]
            self.assertEqual(j.options["legend"], "7")
            self.assertEqual(j.options["shift_legend"], "&")
            self.assertIn("--shift-legend=&", j.argv)
            self.assertFalse((Path(tmp) / "generated").exists())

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
