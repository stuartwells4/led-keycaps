# v1.0.0 release readiness

[Project README](../README.md) · [Generator guide](../generator/README.md) · [Changelog](../CHANGELOG.md)

The release candidate is intended to stabilize the existing generator workflow,
not expand its feature set. Publish the final release only after the checks
below have been reviewed.

## Validation matrix

All five size/orientation variants of each profile are covered by geometric
regression tests. Recorded physical-print progress is not a claim that every
size and orientation has been tested on every keyboard.

| Profile | Size | Geometry tests | Physical validation |
|---|---|---|---|
| XDA | 1U, 1.5U and 2U (both extended-size orientations) | Covered | Reference designs used on ErgoDox EZ and Moonlander; complete per-variant validation not separately recorded |
| XDA Ultra Low | 1U | Covered | Prototype printed successfully |
| XDA Ultra Low | 1.5U, 1.5U-wide | Covered | Confirm fit, travel and illumination |
| XDA Ultra Low | 2U, 2U-wide | Covered | Confirm fit, travel, support stability and illumination |

## Physical and optical checks

For each newly validated size/orientation, record the keyboard and switch,
profile, size, collector orientation, legend, material and color, mask
selection, build plate, nozzle diameter, layer heights, and print outcome.
Record comparative illumination at the same LED brightness and color.

- [ ] Check MX stem fit, insertion/removal, full switch travel and clearance.
- [ ] Check stability and durability of the shortened supports, particularly 2U.
- [ ] Test representative numeric, punctuation, text and SVG legends.
- [ ] Check 1.5U and 2U orientations with the LED on the intended north edge.
- [ ] Confirm the light path, opaque corners and mask opening in the slicer.
- [ ] Evaluate brightness, uniformity and unwanted glow for masked and unmasked
  variants using compatible opaque and transparent PETG.
- [ ] Print representative keys before printing the full set.
- [ ] Add photographs or video of the completed numpad (LEDs on and off) and
  record the actual print results in the documentation.

## Software checks

Run from `generator/` using a supported Python interpreter:

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt -r requirements-test.txt
python -m pip check
python -m unittest discover -s tests -v
python keycap.py --version
python generate_layout.py --version
python generate_layout.py layouts/ergodox-ez-qwerty.json --dry-run
python generate_layout.py layouts/numpad-ultra-low.json --dry-run
```

- [ ] All geometry, version, JSON schema, and layout regression tests pass.
- [ ] Both layout dry runs succeed and example generation works.
- [ ] [Generator CI](../.github/workflows/generator-ci.yml) passes on Linux
  (Python 3.11–3.13) and macOS (Python 3.12).
- [ ] Review the dependency snapshot and current documentation; ensure no
  generated outputs or virtual environments are committed.
- [ ] Generate a small print sample from the final commit.

## Publish the final release

Only when validation is complete:

1. Set `__version__ = "1.0.0"` in `generator/version.py`; both CLIs and new
   layout manifests will use it. Keep JSON schema version 1.
2. Finalize the `CHANGELOG.md` Unreleased entry as v1.0.0 and update the
   documented physical-validation status; record any remaining limitations.
3. Rerun tests and review CI for the release commit. Merge approved changes.
4. Tag precisely the validated commit on `main` and publish the GitHub release.

```bash
git switch main
git pull --ff-only
git tag -a v1.0.0 -m "LED Keycap Generator v1.0.0"
git push origin v1.0.0
```

Create the GitHub release from that tag with the changelog, compatibility
information, installation instructions, and known limitations. Do not require
a web UI or new keyboard layout preset for this release.
