# JSON keyboard layouts

The layout interface generates an entire keyboard, a selected section, or a few
test keys using the existing `keycap.py` geometry engine. It does not duplicate
or change the optical architecture. A layout describes physical keycap positions
and their printed legends, not a firmware keymap.

## Quick start

| Bundled layout | Keys | Default profile | Default modes |
|---|---:|---|---|
| [ErgoDox EZ QWERTY](ergodox-ez-qwerty.json) | 76 | XDA | 48 LED, 28 standard |
| [Ultra Low numpad](numpad-ultra-low.json) ([Keychron K0 Max](https://www.keychron.com/)) | 26 | XDA Ultra Low | 26 masked LED |
| [Experimental white legend comparison](legend-surface-test.json) | 3 | XDA | 3 masked LED (control and 1/2 white layers) |

The [Moonlander reference models](../../keyboard/moonlander/) are available,
but a Moonlander JSON layout is not yet included. Copy an example and edit
its sections and key definitions to describe a different keyboard.

Use the existing Python 3.12 virtual environment and the pinned runtime requirements from the [generator installation guide](../README.md#installation).
From the repository's `generator/` directory:

```bash
# Preview all 76 keys and check paths, defaults, and selected template files.
python generate_layout.py layouts/ergodox-ez-qwerty.json --dry-run

# Generate the complete sample layout.
python generate_layout.py layouts/ergodox-ez-qwerty.json \
  --output-dir generated/ergodox \
  --manifest generated/ergodox/manifest.json
```

The example is a **76-position ErgoDox EZ QWERTY layout**:
32 main keys and six thumb keys on each half. It contains 48 LED and 28 standard
keycaps. It is a customizable example, not a claim to reproduce an exact
factory layout or any particular firmware configuration. The bundled 1U,
1.5U and 2U templates include the established Moonlander stem and support
variants; confirm physical fit and LED orientation on your own ErgoDox
switches, particularly the wide, vertical, and 2U thumb keys.

The example uses a 4.0 mm default legend height and a 0.25 mm outward
`legend_expand` offset on each SVG icon for improved stroke thickness.
Individual legend heights and placement overrides are retained.

The generator writes individual, complete 3MF projects, **one per physical key
ID**, not one large combined print plate. This lets you inspect each print
project and arrange keys on a plate in Bambu Studio as appropriate.

## Ultra Low numpad example

[numpad-ultra-low.json](numpad-ultra-low.json) describes a 26-key layout for
the [Keychron K0 Max](https://www.keychron.com/) mechanical numpad, with five
macro keys, four top-row SVG symbols, and masked LED XDA Ultra Low keycaps
(6.1 mm tall).

```text
          ┌───────┬───────┬───────┬───────┐
          │   ○   │   △   │   □   │   ×   │
  ┌───────┼───────┼───────┼───────┼───────┤
  │  M1   │  num  │   /   │   *   │   -   │
  ├───────┼───────┼───────┼───────┼───────┤
  │  M2   │   7   │   8   │   9   │       │
  ├───────┼───────┼───────┼───────┤   +   │
  │  M3   │   4   │   5   │   6   │       │
  ├───────┼───────┼───────┼───────┼───────┤
  │  M4   │   1   │   2   │   3   │       │
  ├───────┼───────┴───────┼───────┤   ↵   │
  │  M5   │       0       │   .   │       │
  └───────┴───────────────┴───────┴───────┘
```

| Legends | Quantity | Size | Orientation |
|---|---:|---|---|
| 1–9, M1–M5, num, /, *, -, decimal, ○, △, □, × | 23 | 1U | Square |
| 0 | 1 | 2U-wide | Wide edge faces north |
| +, return arrow | 2 | 2U | Narrow edge faces north |

The diagram shows the four-symbol row above the numeric block. Plus and the
return-arrow Enter key span two physical rows; the JSON groups starting positions
only. The symbols and return arrow use SVG legends from the bundled Bootstrap
Icons collection. Edit or add keys to match your keyboard.

```bash
python generate_layout.py layouts/numpad-ultra-low.json --dry-run
python generate_layout.py layouts/numpad-ultra-low.json --output-dir out/numpad-ultra-low

# Print the same layout without optical components.
python generate_layout.py layouts/numpad-ultra-low.json --mode standard --output-dir out/numpad-standard

# Use the regular-height XDA profile instead.
python generate_layout.py layouts/numpad-ultra-low.json --profile xda --output-dir out/numpad-xda
```

Set `"profile": "xda-ultra-low"` in layout defaults or on individual keys.
Existing layouts default to `xda`. The command-line `--profile` overrides
the profile for all selected keys; explicit template and STL paths still take
precedence. Masked LED mode is the numpad default; use `--no-mask` for
unmasked LED output.

## Generate a small sample

```bash
# !/1, &/7, and a standard 1.5U-wide key.
python generate_layout.py layouts/ergodox-ez-qwerty.json \
  --only L-r1-c2 R-r1-c3 R-r3-c7 \
  --output-dir generated/test

# A single section; all LED keys have their original optics but no mask.
python generate_layout.py layouts/ergodox-ez-qwerty.json \
  --section left-main --no-mask --output-dir generated/left-no-mask
```

You can override the mode of every selected key without modifying the JSON:

```bash
python generate_layout.py layouts/ergodox-ez-qwerty.json \
  --mode standard --output-dir generated/standard

python generate_layout.py layouts/ergodox-ez-qwerty.json \
  --mode led --no-mask --output-dir generated/led-no-mask
```

A mode override does not magically convert a custom STL into optical geometry.
A key with an explicit STL must use standard mode; LED mode uses a compatible
blank optical 3MF template. The LED mask override retains all other optical
components.

## Layout format

Copy `ergodox-ez-qwerty.json` to your own layout and edit its legends as needed.
Use a distinct `name`. The accompanying `layout.schema.json` provides editor
validation and completion in compatible JSON editors.

A minimal layout with a global default and three per-key overrides:

```json
{
  "$schema": "layout.schema.json",
  "schema_version": 1,
  "name": "my-keyboard",
  "expected_keys": 3,
  "defaults": {
    "mode": "led",
    "size": "1U",
    "optical_mask": true,
    "height": 3.5,
    "max_width": 10.5,
    "y": 3.0
  },
  "sections": [
    {
      "id": "sample",
      "rows": [
        [
          {"id": "key-01", "legend": "A"},
          {"id": "key-02", "legend": "7", "shift_legend": "&", "optical_mask": false},
          {"id": "key-03", "legend": "ESC", "size": "1.5U-wide", "mode": "standard", "y": 0}
        ]
      ]
    }
  ]
}
```

Global defaults are inherited by every key. Per-key values take precedence;
command-line `--profile`, `--mode` and `--no-mask` are applied last. The mask is always
disabled for standard keys, regardless of a shared default.

Each row lists keys in reading order, with taller keys entered once at the row
where they begin. Thumb clusters are separate sections. Rows are organizational
only: they do not control the print plate position, switch spacing, or firmware.
The key size specifies which model template to use. Section names and IDs can be
changed to describe any keyboard arrangement. Key IDs should remain stable when
you change legends so that the output names stay predictable. IDs are unique
across all sections, including on case-insensitive filesystems.

### Layout-level fields

| Field | Meaning |
|---|---|
| `schema_version` | Required version number, currently `1`. |
| `name` | A filesystem-safe layout name used for the default output directory. |
| `description` | Optional descriptive text. |
| `expected_keys` | Optional physical position count; an error is reported when it differs. Change or remove it when changing the key count. |
| `defaults` | Shared generator settings. |
| `sections` | An array of named keyboard sections, each containing rows of key objects. |

### Key fields

| Field | Meaning |
|---|---|
| `id` | Required unique physical position ID; becomes the output filename. |
| `legend` | Text or Unicode legend required unless using an SVG or disabling a key. |
| `shift_legend` | Optional second legend, positioned to the installed-view left of the primary legend. |
| `svg` | Path to a closed, filled SVG outline instead of text. |
| `enabled` | Default `true`; set `false` to skip a position while preserving its ID in the layout. |
| `mode` | `led` or `standard`. |
| `profile` | `xda` (default, 9.1 mm) or `xda-ultra-low` (6.1 mm); selects bundled templates. |
| `size` | `1U`, or `1.25U`, `1.5U`, `1.75U`, `2U`, `2.25U`, `2.75U` with optional `-wide` suffix. |
| `optical_mask` | Boolean; only relevant to LED keys. |
| `font` | Custom TTF/OTF file. |
| `stl` | Custom face-down STL for a standard key. |
| `template` | Custom compatible blank 3MF; also supplies the printing profile. |
| `flip_stl` | Boolean to flip an upside-up STL 180° about Y. |
| `height` | Nominal legend height in millimeters, before expansion. |
| `stem_slot_adjust` | Signed total MX cross-slot width change (mm), -0.10 to +0.10 in 0.01 increments; default 0.0. |
| `legend_expand` | Nonnegative outward offset of the final outline per edge (mm); default 0.0. |
| `legend_surface_thickness` | Experimental LED-only legend surface in mm: 0 (disabled), 0.1, or 0.2. |
| `legend_surface_filament` | White surface slot 4 (default) or 3 only when the LED mask is omitted. |
| `max_width` | Maximum width in millimeters; shrinks the legend uniformly. |
| `x`, `y` | Installed-view offset in millimeters (north is +Y). |
| `rotate` | Counterclockwise installed-view rotation in degrees. |
| `gap` | Gap between text legends in millimeters. |
| `shift_x` | Absolute X center of shift legend (mm); `x` becomes primary center. |
| `shift_y` | Absolute Y center of shift legend (mm); defaults to `y`. |
| `shift_height` | Shift outline height (mm) before width fitting; defaults to `height`. |
| `shift_rotate` | Shift rotation in degrees counterclockwise; defaults to `rotate`. |
| `depth` | Inlay depth; default depends on mode. |
| `mask_margin` | Optical-mask opening clearance in millimeters. |

All generator settings from `mode` onward may be used in the global
`defaults` or overridden on a key. For optional inherited fields such as
`stl`, `template`, `font`, `max_width`, `depth` and the four shift controls, set the per-key value to
`null` to clear the inherited value and use the engine default. The special
`id`, `legend`, `shift_legend`, `svg`, and `enabled` fields are per-key only.

### Experimental stem-fit adjustment

All bundled layouts default to `"stem_slot_adjust": 0.0` to preserve the
reference stem fit. Set the field in the layout's `defaults` to change the
fit of all keys, or override it on individual keys. For example, add this
field to the existing numpad 7 key:

```json
{
  "id": "num-7",
  "legend": "7",
  "stem_slot_adjust": -0.04
}
```

Negative values tighten the socket; positive values loosen it. The value is
the total width change in millimeters, accepted in 0.01 mm steps from
-0.10 to +0.10. A value of -0.04 changes a 1.296 mm reference slot to
1.256 mm (approximately 1.26 mm), moving each wall inward by 0.02 mm.
LED keys are adjusted only at and above Z = 3.0 mm (layer 30); standard
keys are adjusted throughout the straight socket. The optical structures
and external stem dimensions are preserved.

Alternatively, override the setting for only the selected keys at generation
time (this does not edit the JSON):

```bash
python generate_layout.py layouts/numpad-ultra-low.json \
  --only num-7 num-8 --stem-slot-adjust -0.04 --output-dir out/stem-fit
```

The [stem-fit comparison layout](ultra-low-1u-stem-fit-test.json) includes
a baseline and a -0.04 mm comparison key. Check fit with a small printed
sample before changing an entire layout.

### Experimental white legend surface

For improved visibility when LEDs are off, optionally put one or two white
PETG layers on the visible surface of an LED legend, keeping the underlying
legend and optical path clear. This is an unvalidated physical experiment;
white pigment may reduce illumination.

Add these fields to existing layout defaults or to an individual key:

```json
"legend_surface_thickness": 0.1,
"legend_surface_filament": 4
```

Thickness 0 disables the feature, 0.1 selects the first nominal layer,
and 0.2 selects the first two nominal layers. Standard-mode keys ignore the
surface thickness, allowing mixed layouts to inherit LED defaults. Slot 4
preserves the mask slot (3); slot 3 can be reused only with
`"optical_mask": false` or `--no-mask`. Both fields may also be overridden
for selected keys using `--legend-surface-thickness` and
`--legend-surface-filament` on the layout command.

```bash
python generate_layout.py layouts/numpad-ultra-low.json --no-mask \
  --legend-surface-thickness 0.1 --legend-surface-filament 3 --output-dir out/numpad-white

python generate_layout.py layouts/legend-surface-test.json --output-dir out/white-comparison
```

The comparison layout generates three identical 1U A keys except for the
legend surface thickness. The manifest records the effective surface
thickness and slot (null when disabled). Map the selected slot to white
or translucent-white PETG and confirm the first layers and optical path
in Bambu Studio; see [generator documentation](../README.md#experimental-white-legend-surface-led-onoff-visibility).

### Legend expansion for print appearance

Face-down printing on an Engineering Plate or another smoother build surface
may make legends look thinner or sharper than on textured PEI. This can also
depend on the first-layer extrusion and plate calibration. After checking the
print profile, use `legend_expand` to adjust the modeled stroke thickness
instead of changing the font size or compensating the entire keycap.

To apply the same expansion across the keyboard, add the following field to
the existing `defaults` object (preserve all other defaults):

```json
"legend_expand": 0.05
```

To override it for an individual key:

```json
{
  "id": "L-r3-c2",
  "legend": "A",
  "legend_expand": 0.075
}
```

The value is an outward offset per edge in millimeters: 0.05 mm adds about
0.10 mm to the width of a straight stroke. A value of 0.0 disables expansion,
including when overriding a global default. Existing layouts that omit the
field retain their previous legend geometry.

It works with text, paired shift legends and SVG files, both standard and LED.
The geometry engine reserves room for the offset during width fitting, and
recalculates the inlay pocket and optical-mask openings from the expanded
outline. The nominal character height can grow by twice the offset and gaps can
shrink. Too much expansion may close small holes, merge characters or exceed
the printable/optical area. For a 0.2 mm nozzle, start with 0.025–0.05 mm and
test a few keys before generating a complete set. See
[legend stroke thickness](../README.md#legend-stroke-thickness-build-plate-compensation)
for more details.

### Independently positioned shift legends

For example, replace the entry for the 7/& key with:

```json
{
  "id": "R-r1-c3",
  "legend": "7",
  "shift_legend": "&",
  "y": 2.0,
  "shift_y": 4.0,
  "shift_height": 3.0,
  "gap": 1.5
}
```

`shift_y` is an absolute center coordinate, not an offset from `y`. Use
positive Y for north. To place both legends at explicit X centers, set
`x` and `shift_x` (e.g. `2.5` and `-2.5`). Otherwise `x` remains the center
of the automatic horizontal pair, with `gap` separating the outlines.
With explicit X centers, `gap` is ignored.

If any of the new fields is supplied, `rotate` rotates the primary outline
individually, and `shift_rotate` rotates the shift outline independently
(defaults to `rotate`). With none supplied, the old whole-pair rotation and
placement are unchanged. `max_width` can shrink both outlines uniformly;
explicit centers remain fixed. Values outside the printable surface or the
LED spreading region are rejected by the geometry engine.

All four fields can be placed in `defaults`; they only apply to keys with
`shift_legend`. Per-key overrides take precedence, and `null` clears an
inherited shift setting. The original ErgoDox example is unchanged.

Paths explicitly specified in JSON (STL, 3MF, font, SVG) resolve relative to
the **JSON file's directory**, not the shell's current working directory.
Absolute paths work too. Omit model paths to use the bundled templates.
All dimensions are in millimeters.

### Printing and validation

`--dry-run` is dependency-free and checks JSON structure, duplicate keys,
selection, file paths, basic generator options, and output collisions.
It is not a geometry or slicing test. Actual generation calls the established
single-key generator and its mesh validation for each key. It refuses to
overwrite existing 3MFs unless `--force` is provided. By default a geometry
failure stops the batch; `--keep-going` attempts other keys and exits nonzero
if any fail. The optional `--manifest` JSON records the result per key, including
failed or not-run positions. It also includes the software's `generator_version`
for release traceability; the JSON layout format's `schema_version` remains 1.

The existing generator scales text outlines by their actual height (not
typographic font size), so punctuation may require smaller heights or an SVG
outline for more consistent appearance. This is particularly important for
periods, commas, underscores, and paired symbols. Verify small strokes at the
target nozzle diameter. For example, a period can use `"height": 1.2` and a
hyphen `"height": 0.8` instead of the normal 3.5 mm text height. Fine-tune
`legend_expand` separately; negative values are not supported. The numpad
example includes per-key height and expansion overrides.

Inspect all newly generated keycaps in Bambu Studio. Confirm material
assignments, mask openings, optical paths and stem fit; print a small sample
before generating and printing the complete set.

## Tests

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -p 'test_layout.py' -v
```

The layout parser and planner tests do not require native geometry packages.
The optional schema test checks the bundled JSON examples using `jsonschema`.
An integration smoke test invokes the actual engine if its dependencies are
installed. GitHub Actions installs both dependency sets before running the
complete suite.
