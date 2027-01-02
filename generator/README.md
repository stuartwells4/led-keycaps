# LED Keycap Generator

A command-line Python tool for making printable, multicolor XDA and XDA Ultra Low keycaps from the existing blank models. It supports ordinary opaque two-color keycaps and north-LED shine-through keycaps. It preserves the reference mechanical and optical geometry rather than designing a new base cap.

## Installation

Python 3.11–3.13 is recommended (tested with 3.12). On macOS or Linux, use an explicit Python 3.12 interpreter to avoid creating a virtual environment with an older system Python. From this directory:

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
python keycap.py --version
python generate_layout.py --version
python keycap.py --help
```

The pinned `requirements-lock.txt` records the runtime versions used in release-candidate testing. Install it for a repeatable dependency environment. The range-based `requirements.txt` remains available for development and dependency upgrades. Pinning versions does not guarantee identical geometry across different platforms; consult CI results and inspect printed outputs.

Both commands report their shared version from `version.py`. The layout manifest includes a `generator_version` field in addition to its existing schema version. The software tracks the released version or current release candidate.

The default font is DejaVu Sans Bold, included under its own font license. The project uses native mesh Boolean libraries through Python.

## Standard keycaps (STL or bundled body input)

Standard mode creates a real, flush material inlay in the original keycap, not an embossed overlay. Filament 1 is the body; filament 2 is the legend. No optical mask, Y-guide, collector, spreading layer, or other LED component is added.

```bash
python keycap.py --mode standard --size 1U --legend A -o A.3mf
python keycap.py --mode standard --size 1.5U-wide \
  --stl /path/to/blank-1.5U.stl --legend ESC --max-width 10 -o ESC.3mf
python keycap.py --mode standard --legend 7 --shift-legend '&' -o 7-and.3mf
```

The STL should be a watertight, blank keycap in millimeters, face down, north at +Y. The tool centers X/Y and moves the lowest point to Z=0. If the STL is face up instead, use `--flip-stl` to turn it 180° about Y. The script checks that a broad roof lies near the bed; unusual keycap profiles may require custom handling. The source STL is never changed.

For legacy XDA sizes (1U, 1.5U and 2U), if no STL is supplied, the corresponding included standard blank is used. For new extended sizes and Ultra Low, the body of the selected 3MF template is used instead. Standalone single-material STL blanks are also available for **all 13 size/orientation configurations in each profile**: [XDA](templates/standard/) and [XDA Ultra Low](templates/xda-ultra-low/standard/). Each STL is a face-down, body-only mesh with the reference MX socket geometry and no optical structures or legends. Import it directly into a slicer (millimeters) or supply it explicitly with `--stl`. The default standard generation path is unchanged. An original 1.5U STL from the project is also included at `templates/standard/original-1.5U-wide.stl`.

## LED keycaps (3MF template input)

```bash
python keycap.py --mode led --size 1U --legend A -o A-led.3mf
python keycap.py --mode led --size 1U --legend 7 --shift-legend '&' -o 7-and-led.3mf
python keycap.py --mode led --size 1.5U-wide --legend ESC --max-width 10 -o ESC-led.3mf
python keycap.py --mode led --size 2U-wide --legend Enter --max-width 14 -o Enter-led.3mf
python keycap.py --mode led --legend A --no-mask -o A-led-unmasked.3mf
```

LED mode requires the known blank, single-key Bambu Studio optical project format. It does not infer optical geometry from STL. An existing compatible blank 3MF can be selected with `--template path/to/blank.3mf`.

The LED templates preserve the following features:

- North-facing collector approximately 6 mm from the central stem.
- Y-shaped transparent internal light guide.
- 1.2 mm spreading layer at Z = 0.6–1.8 mm.
- Layer 30 optimization (clear stem material through Z = 3.0 mm).
- Solid opaque corners, original shell, reference stem tolerance (unless adjusted), and supported stem orientation.
- 0.2 mm optical mask at Z = 0.4–0.6 mm (nominal layers 5–6 at 0.1 mm).
- Openings in the mask follow the exact legend outline with 0.10 mm clearance.
- Reused 3-slot PETG Bambu profile, including 0.2 mm nozzle and 0.1 mm initial/regular layers.

The legend is cut from the original shell and replaced by a separate, non-overlapping part whose outside follows the original surface. The default LED inlay is 0.8 mm deep in the face-down print coordinate system, overlapping the spreading layer. The mask remains a modifier. All other optical components (including their transforms, material assignments, and geometry) are retained. With `--no-mask`, only the mask modifier is removed; the revised spreading and guide geometry is unchanged.

## Size and orientation

| `--size` | Approximate footprint | North edge | Reference design |
| --- | --- | --- | --- |
| `1U` | 18 × 18 mm | 18 mm | Matched Moonlander round stem |
| `1.25U` | 18 × 22.8 mm | Narrow | Extended 1U stem |
| `1.25U-wide` | 22.8 × 18 mm | Wide | Extended 1U stem |
| `1.5U` | 18 × 28 mm | Narrow | Moonlander thumb stem |
| `1.5U-wide` | 28 × 18 mm | Wide | Rotated east-west stem support |
| `1.75U` | 18 × 32.3 mm | Narrow | Extended 1.5U stem |
| `1.75U-wide` | 32.3 × 18 mm | Wide | Extended rotated 1.5U stem |
| `2U` | 18 × 36 mm | Narrow | Thin center support; 1U end stems |
| `2U-wide` | 36 × 18 mm | Wide | Rotated thin center; 1U end stems |
| `2.25U` | 18 × 41.8 mm | Narrow | Extended 2U; fixed reference end sockets |
| `2.25U-wide` | 41.8 × 18 mm | Wide | Extended 2U-wide; fixed reference end sockets |
| `2.75U` | 18 × 51.3 mm | Narrow | Extended 2U; fixed reference end sockets |
| `2.75U-wide` | 51.3 × 18 mm | Wide | Extended 2U-wide; fixed reference end sockets |

The new 1.25U, 1.75U, 2.25U and 2.75U sizes use nominal 19.05 mm pitch with the reference 18 mm 1U envelope; legacy dimensions are unchanged. Both orientations and profiles are supported. Only the roof and lengthwise body region extend; the original socket geometry, LED collector, Y-guide and layer settings are retained, and the spreading roof/mask extend toward the ends.

**Experimental:** The 2.25U and 2.75U templates retain the existing 2U end socket spacing, approximately ±12 mm from center. They do not claim verified compatibility with conventional stabilizers; test fit and illumination at both ends before printing a set. The wider light-spreading layer has not been photometrically validated.

A custom STL uses its own actual size and stem, not the dimensions from `--size`. The size option selects the bundled blank and profile template.

## XDA Ultra Low profile

Use `--profile xda-ultra-low` to select the experimental 6.1 mm-tall XDA Ultra Low
family (61 nominal 0.1 mm print layers, compared with 91 for the 9.1 mm XDA
reference). All 13 size and orientation configurations in the table above are supported.
The default profile remains `xda`, so existing commands and layouts are unchanged.

```bash
python keycap.py --profile xda-ultra-low --mode led --size 1U --legend 7 -o 7-low.3mf
python keycap.py --profile xda-ultra-low --mode led --size 2U-wide --legend 0 -o 0-low.3mf
python keycap.py --profile xda-ultra-low --mode standard --size 2U --legend Enter --y 0 -o enter-low.3mf
```

The Ultra Low blanks preserve the reference MX socket fit, north-facing collector
orientation, 0.2 mm optical mask, Y-guide and layer 30 optimization. The
light-spreading layer is relieved around the preserved sockets where needed.
In standard mode, the included Ultra Low template supplies its opaque body
directly; optical modifiers are removed, leaving only the body and legend.
Explicit `--template` and `--stl` inputs still take precedence over bundled paths.

The 1U prototype has been printed successfully. The larger and newly extended variants need
physical fit, clearance and illumination testing on the intended keyboard.

Generate the 26-key Ultra Low numpad example for the [Keychron K0 Max](https://www.keychron.com/) with:

```bash
python generate_layout.py layouts/numpad-ultra-low.json --output-dir out/numpad-ultra-low
```

## Generate keyboard layouts

Use `generate_layout.py` to create one 3MF project per key from a JSON layout.
The included layouts are [ErgoDox EZ QWERTY](layouts/ergodox-ez-qwerty.json)
(76 keys, mixed LED and standard) and [Ultra Low numpad](layouts/numpad-ultra-low.json)
(26 LED keys). Moonlander reference models are available in the repository,
but a Moonlander JSON example is not yet included.

```bash
# Preview a layout before generating any files.
python generate_layout.py layouts/ergodox-ez-qwerty.json --dry-run

# Generate the numpad without the optical mask.
python generate_layout.py layouts/numpad-ultra-low.json --no-mask --output-dir out/numpad-no-mask
```

See [JSON keyboard layouts](layouts/README.md) for format, profile and mode
selection, selected keys, per-key overrides, and further layout customization.

## Legend controls

| Option | Behavior |
| --- | --- |
| `--legend TEXT` | Text or Unicode supported by the chosen font |
| `--shift-legend TEXT` | Second text to the installed-view left of the main text, for example `& 7` |
| `--font PATH` | Custom TTF or OTF font |
| `--svg PATH` | Filled outline paths instead of text |
| `--height MM` | Nominal outline height before expansion (default 3.5 mm) |
| `--stem-slot-adjust MM` | Signed total MX cross-slot width adjustment, -0.10 to +0.10 mm in 0.01 mm steps (default 0.0) |
| `--legend-expand MM` | Outward offset of the final outline per edge (default 0.0 mm) |
| `--legend-surface-thickness MM` | Experimental LED-only white top of legend: 0 (disabled), 0.1 (one layer) or 0.2 (two layers) |
| `--legend-surface-filament N` | White surface slot 4 (default), or slot 3 only with `--no-mask` |
| `--max-width MM` | Automatically shrink both dimensions to fit a maximum width |
| `--x MM`, `--y MM` | Installed-view placement; default (0, 3), north positive |
| `--rotate DEGREES` | Counterclockwise rotation in installed view |
| `--gap MM` | Paired legend horizontal gap, default 0.8 mm |
| `--shift-x MM` | Absolute X center of shift legend; `--x` becomes primary center |
| `--shift-y MM` | Absolute Y center of shift legend; defaults to `--y` |
| `--shift-height MM` | Shift legend outline height before width fitting; defaults to `--height` |
| `--shift-rotate DEGREES` | Shift legend rotation counterclockwise; defaults to `--rotate` |
| `--depth MM` | Absolute cut depth from the bed plane; default 0.5 mm standard, 0.8 mm LED |
| `--mask-margin MM` | Legend clearance in the optical mask, default 0.10 mm |
| `--force` | Explicitly replace an existing output file |

The tool mirrors X automatically for the face-down print orientation (north remains +Y), so letters read correctly when the cap is installed. It honors interior holes in letters such as A, O, 8, and &. Paired legends are horizontal by default. The text renderer handles basic glyph placement and advances, not complex-script shaping or kerning.

### Experimental stem-fit adjustment

Use `--stem-slot-adjust` to compensate for variation in MX switches, filament
and printing tolerances without changing the keycap's exterior or scaling its
stem. The default of `0.0` preserves the source geometry. Values from
`-0.10` to `+0.10` mm are accepted in 0.01 mm increments.

- Negative values narrow both cross-slot arms (tighter fit).
- Positive values widen both arms (looser fit).
- The adjustment is the total width change, not the change per wall. For
  example, `-0.04` moves each opposing wall inward by 0.02 mm, changing the
  reference 1.296 mm slot to approximately 1.26 mm.
- LED keycaps are adjusted only at and above Z = 3.0 mm (the layer-30
  transition in the face-down print). The deeper socket, optical structures,
  mask and legend retain their original geometry. The unmodified portion
  may still limit fit when a positive adjustment is used.
- Standard keycaps are adjusted along the full straight socket depth.
  The operation supports the straight, axis-aligned MX crosses in the
  bundled XDA and XDA Ultra Low templates, including the end sockets of
  multi-stem models. Unsupported socket geometry is rejected rather than
  guessed.

For an Ultra Low reference key with a tighter fit:

```bash
python keycap.py --mode led --profile xda-ultra-low --size 1U \
  --legend 7 --height 4 --stem-slot-adjust -0.04 -o 7-tight.3mf
```

Use the [stem-fit comparison layout](layouts/ultra-low-1u-stem-fit-test.json)
to generate baseline and adjusted keys, or set
[`stem_slot_adjust` per key](layouts/README.md#experimental-stem-fit-adjustment)
in a normal keyboard layout. The earlier static full-depth experimental
1U template is separate from the adjustment described here. Print a small
sample before applying a new tolerance to a complete keyboard: the generated
dimensions do not guarantee the actual fit after printing.

### Legend stroke thickness (build-plate compensation)

Face-down keycaps form their visible legends on the first printed layer.
A smoother Engineering Plate can make legend edges appear sharper or thinner
than a textured PEI plate. First-layer extrusion spread, surface texture,
filament flow and plate calibration also affect the result. A change of build
plate does not necessarily change the actual dimensions of the legend.

Use `--legend-expand` to thicken the modeled legend strokes without scaling the
entire character or changing the keycap, stem or printer profile. For example:

```bash
python keycap.py --mode led --legend A --height 3.5 \
  --legend-expand 0.05 -o A-thicker.3mf
```

This applies a nonnegative outward offset, in millimeters per edge, to the
final two-dimensional legend footprint after sizing and placement. A straight
stroke grows by approximately twice the offset. The default is zero, preserving
the previous geometry.

| Expansion per edge | Approximate added stroke width |
| --- | --- |
| 0.0 mm | 0.0 mm (unchanged) |
| 0.025 mm | 0.05 mm |
| 0.05 mm | 0.10 mm |
| 0.075 mm | 0.15 mm |
| 0.10 mm | 0.20 mm |

The same offset applies to text, Unicode, paired legends and SVGs, in standard
and LED modes. Negative offsets are not supported. To make a period, hyphen or
other punctuation smaller, reduce its nominal `--height` (or `height` in JSON)
and/or choose a smaller nonnegative expansion. Both the legend pocket and inlay use the expanded outline, and
LED optical-mask openings are recalculated from it. The existing optical
clearance and surface validation still apply. The inlay depth, Y-shaped guide,
light-spreading layer, layer 30 optimization, stem and opaque corners are
unchanged.

The `--max-width` fitting step reserves twice the expansion before fitting the
nominal shape, so the offset is not scaled away. As before, ordinary text
pairs are width-fitted before group rotation; independently positioned pairs
are fitted in their installed orientation. The final legend height can grow
by twice the offset. The nominal `--gap` may shrink by up to twice the offset.

Start with 0.025–0.05 mm when printing with a 0.2 mm nozzle and 0.1 mm layers.
Test the same keys on the intended plate after calibrating first-layer flow and
confirming the correct plate profile. Compare legibility and illumination with
LEDs off and on. Too much expansion can close the holes in A, O and 8, merge
nearby characters, increase exposed transparent area, or cause the legend to
exceed its printable or optical region. Reduce the offset or adjust the legend
placement if the geometry checks reject a key.

### Experimental white legend surface (LED on/off visibility)

Clear legends can be difficult to read with the keyboard LEDs off, especially
with a dark keycap body. A thin layer of white or translucent-white PETG at the
visible legend surface may increase reflected-light contrast and diffuse the
LED light. Opaque white pigments can also attenuate the LED considerably, so
this is an **experimental option**, not a confirmed optical improvement.

The reference 0.1 mm layer height supports one or two white face-down print
layers (Z = 0–0.1 or 0–0.2 mm). The generator splits only the existing legend
inlay into two separate, non-overlapping material volumes. The remaining
legend stays clear, and the body, legend outline, mask openings, Y-guide,
light-spreading layer, stems and layer-30 transition are unchanged.

```bash
# One 0.1 mm white layer, retaining the optical mask in slot 3.
python keycap.py --mode led --legend A --height 4 \
  --legend-surface-thickness 0.1 -o A-white.3mf

# Dark body: omit the mask and reuse slot 3 for the white surface.
python keycap.py --mode led --legend A --height 4 --no-mask \
  --legend-surface-thickness 0.1 --legend-surface-filament 3 -o A-white-3slot.3mf
```

Slot 4 is initialized as white using the clear PETG profile, with the original
three material slots preserved. Slot 3 is available instead only when the
mask is omitted. These options require the bundled/reference three-slot PETG,
face-down LED template with a 0.1 mm first and regular layer height; they do
not change standard keycap generation. Thickness 0 disables the experiment
and leaves the original project settings unchanged. The selected thickness
must remain aligned to the print-layer heights, so do not alter the layer
height or first-layer height without reevaluating the result.

Use the [three-key comparison layout](layouts/legend-surface-test.json) to
generate otherwise identical control, 0.1 mm and 0.2 mm specimens:

```bash
python generate_layout.py layouts/legend-surface-test.json --output-dir out/white-legend-test
```

For an existing mixed keyboard layout, use a command-line override without
editing its JSON:

```bash
python generate_layout.py layouts/ergodox-ez-qwerty.json --only L-r3-c2 \
  --legend-surface-thickness 0.1 --output-dir out/white-A
```

See [JSON surface-layer controls](layouts/README.md#experimental-white-legend-surface)
for per-key and default settings.

**Bambu Studio verification:** map slot 1 to opaque body PETG, slot 2 to clear
PETG, slot 3 to the opaque mask if present, and the selected surface slot to
white or translucent-white PETG. Recalculate flushing volumes for the actual
colors; the new transitions are initialized conservatively. In the slicer
preview verify the white region is only in the legend, only in the intended
first one or two nominal layers, and that the underlying clear legend and
all optical parts are assigned as expected. Check LED-on brightness and
uniformity as well as daylight readability, surface finish, and stem fit.
Geometry and archive tests are not substitutes for Bambu Studio slicing or
physical print testing.

### Independent shift legends

All four shift controls are optional and require `--shift-legend`. Without
any of them, existing layouts retain the original centered pair and group
rotation. With any of them, each legend is individually rotated around its
center. `--rotate` controls the primary legend and the shift legend unless
`--shift-rotate` is supplied; both use degrees counterclockwise. The primary
legend has Y center `--y`, and the shift legend has Y center `--shift-y` (or
`--y` when omitted). North is positive Y.

If `--shift-x` is omitted, the horizontal pair is centered on `--x`, with the
shift on the left and `--gap` between the outlines. If `--shift-x` is provided,
`--x` and `--shift-x` are the respective absolute X centers and `--gap` no
longer determines their separation. `--max-width` may shrink both shapes
uniformly (including heights); automatic gaps shrink with the pair, but
explicit centers are preserved. Explicit X centers too far apart to fit the
maximum width are rejected. The existing keycap surface and optical-spreading
region checks still apply.

```bash
python keycap.py --mode led --legend 7 --shift-legend '&' \
  --y 2 --shift-y 4 --gap 1.5 --shift-height 3 --max-width 10.5 -o 7-and.3mf
```

For SVGs, convert strokes and shapes to filled paths and flatten transforms, clips, CSS and masks before export. Only path elements in SVG/group containers are supported; SVG Y is automatically converted to upward-positive coordinates. Filled paths support nonzero/even-odd fill rules and implicit closure. Class names alone are ignored; inline and external CSS stylesheets are not supported. The bundled [Bootstrap SVG icons](svg/) can be used directly; the [example ErgoDox layout](layouts/ergodox-ez-qwerty.json) uses them for centered media, navigation, and modifier legends.

```bash
python keycap.py --mode led --svg symbol.svg --height 4 --y 2.5 -o symbol.3mf
```

## Bambu Studio

1. Open the generated project rather than importing it as a single merged STL.
2. Assign compatible opaque PETG to filament 1.
3. Assign filament 2 to **opaque** PETG for standard keys or **transparent** PETG for LED keys.
4. For masked LED keys, use sufficiently opaque black PETG in slot 3. For the optional experimental legend surface, assign compatible white/translucent-white PETG to slot 4 (or slot 3 with the mask omitted) and recalculate flushing volumes. The standard project carries the inherited three-slot printer configuration but only slots 1 and 2 are used.
5. Confirm the nozzle, layer heights and print orientation. Slice the object.
6. Inspect the first layers, the mask at layers 5–6, the legend openings, and the clear-to-opaque transition at layer 30. Confirm the corners remain opaque.
7. Test-print one key before printing a full set. Verify legibility, illumination, and fit.

The profile is copied from the known PETG reference project rather than guessed. Choose appropriate filament colors and process settings for your specific printer; the generator does not set physical filament opacity. The generated archives and geometry are checked automatically, but Bambu Studio slicing and physical printing must still be validated.

## Tests

Install the additional JSON Schema validation dependency before running the full regression suite:

```bash
python -m pip install -r requirements-lock.txt -r requirements-test.txt
python -m unittest discover -s tests -v
```

[Generator CI](../.github/workflows/generator-ci.yml) runs on pushes to `main`, pull requests, and manual dispatch. Its pinned dependency matrix covers Linux (Python 3.11, 3.12 and 3.13) and macOS (Python 3.12); check the workflow results for platform-specific verification. It also dry-runs the bundled layouts.

Tests cover all 13 size/orientation configurations in both XDA and XDA Ultra Low profiles, both standard and LED modes, unmasked output, all 26 standalone blank STLs, explicit STL inputs, the original 1.5U STL, text/SVG legends, stroke expansion, independent shift legends, closed mesh volumes, material partition, optical-mask alignment, experimental surface-layer partition and filament-profile vectors, invalid inputs, and JSON layout planning and generation. Example output files are in `examples/`. Regression tests do not replace physical print validation.

## Layout

- `keycap.py`: Single-key CLI and geometry functions.
- `generate_layout.py`: JSON layout validation and batch generation.
- `profiles.py`: Shared profile, size, and bundled-template resolution.
- `version.py`: Shared generator software version.
- `requirements.txt` and `requirements-lock.txt`: Flexible development and pinned runtime dependencies.
- `requirements-test.txt`: Optional schema-validation test dependency.
- `layouts/`: JSON examples, schema, and layout guide.
- `templates/standard/`: All 13 XDA standard blank STL models, plus one original reference STL.
- `templates/xda-ultra-low/standard/`: All 13 XDA Ultra Low standard blank STL models.
- `tools/export_standard_blanks.py`: Reproduce the body-only STL exports while preserving the existing legacy XDA files.
- `tools/extend_templates.py`: Reproducibly extend reference templates without scaling sockets or the LED collector.
- `templates/led/`: XDA single-key PETG optical 3MF templates.
- `templates/xda-ultra-low/led/`: Ultra Low 3MF templates; also supply the body for standard mode.
- `svg/`: Bootstrap Icons and their license.
- `fonts/`: Default font and its redistribution license.
- `tests/`: Automated geometry and layout regression tests.
- `examples/`: Printable example 3MF projects.

Keep the original blank templates under version control. No repository files are modified by the script unless explicitly selected as the output, with `--force` if they already exist.
