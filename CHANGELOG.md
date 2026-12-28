# Changelog

All notable project changes are recorded here. The version of the generator is
defined in [generator/version.py](generator/version.py); the JSON layout schema
has its own independent version.

## Unreleased — preparing v1.0.0

The current development version is `1.0.0-rc.1`. The final v1.0.0 tag and release
are pending the [release validation checklist](docs/release-checklist.md).

### Added

- Standard multicolor and LED shine-through 3MF generation from reusable blanks.
- North-facing LED collector, Y-shaped light guide, spreading layer, optional
  optical mask, layer 30 optimization, opaque corners, and reference MX socket fit.
- XDA and experimental XDA Ultra Low profiles in all five size and orientation
  configurations.
- Text, Unicode, SVG legends, independent shift positioning, and nonnegative
  legend stroke expansion.
- Version 1 JSON layouts; bundled 76-key ErgoDox and 26-key Ultra Low numpad examples,
  with selective batch generation, validation, and optional manifests.
- Version reporting via both command-line interfaces; generator version recorded
  in layout manifests.
- Regression tests and a GitHub Actions test matrix for Linux and macOS, with a
  pinned runtime dependency snapshot and test requirements.

### Known limitations

- Larger Ultra Low variants require confirmation of fit, travel, illumination,
  and durability on the actual keyboard.
- Geometry validation is not a substitute for slicer preview and sample prints.
- No Moonlander JSON preset or graphical editor is included yet.
- The generator targets the documented face-down Bambu Studio PETG workflow;
  compatibility with other slicers and hardware has not been established.

Earlier development is summarized in [the design history](docs/design-history.md).
