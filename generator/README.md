# LED Keycap Generator — v0.1

A command-line Python tool for making printable, multicolor XDA keycaps from the existing blank models. It supports ordinary opaque two-color keycaps and north-LED shine-through keycaps. It preserves the reference mechanical and optical geometry rather than designing a new base cap.

## Installation

Python 3.11–3.13 is recommended (tested with 3.12). On macOS or Linux, from this directory:

```bash
deactivate

python3.12 -m venv .venv312
source .venv312/bin/activate

python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python keycap.py --help
```

The default font is DejaVu Sans Bold, included under its own font license. The project uses native mesh Boolean libraries through Python.

## Standard keycaps (STL input)

Standard mode creates a real, flush material inlay in the original keycap, not an embossed overlay. Filament 1 is the body; filament 2 is the legend. No optical mask, Y-guide, collector, spreading layer, or other LED component is added.

```bash
python keycap.py --mode standard --size 1U --legend A -o A.3mf
python keycap.py --mode standard --size 1.5U-wide \
  --stl /path/to/blank-1.5U.stl --legend ESC --max-width 10 -o ESC.3mf
python keycap.py --mode standard --legend 7 --shift-legend '&' -o 7-and.3mf
```

The STL should be a watertight, blank keycap in millimeters, face down, north at +Y. The tool centers X/Y and moves the lowest point to Z=0. If the STL is face up instead, use `--flip-stl` to turn it 180° about Y. The script checks that a broad roof lies near the bed; unusual keycap profiles may require custom handling. The source STL is never changed.

If no STL is supplied, the corresponding included standard blank is used. These are opaque body-only STL exports of the latest optical blank bodies. An original 1.5U STL from the project is also included at `templates/standard/original-1.5U-wide.stl`.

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
- Solid opaque corners, original shell, stem tolerance, and supported stem orientation.
- 0.2 mm optical mask at Z = 0.4–0.6 mm (nominal layers 5–6 at 0.1 mm).
- Openings in the mask follow the exact legend outline with 0.10 mm clearance.
- Reused 3-slot PETG Bambu profile, including 0.2 mm nozzle and 0.1 mm initial/regular layers.

The legend is cut from the original shell and replaced by a separate, non-overlapping part whose outside follows the original surface. The default LED inlay is 0.8 mm deep in the face-down print coordinate system, overlapping the spreading layer. The mask remains a modifier. All other optical components (including their transforms, material assignments, and geometry) are retained. With `--no-mask`, only the mask modifier is removed; the revised spreading and guide geometry is unchanged.

## Size and orientation

| `--size` | Approximate footprint | North edge | Reference design |
| --- | --- | --- | --- |
| `1U` | 18 × 18 mm | 18 mm | Matched Moonlander round stem |
| `1.5U` | 18 × 28 mm | Narrow | Moonlander thumb stem |
| `1.5U-wide` | 28 × 18 mm | Wide | Rotated east-west stem support |
| `2U` | 18 × 36 mm | Narrow | Thin center support; 1U end stems |
| `2U-wide` | 36 × 18 mm | Wide | Rotated thin center; 1U end stems |

A custom STL uses its own actual size and stem, not the dimensions from `--size`. The size option selects the bundled blank and profile template.

## Legend controls

| Option | Behavior |
| --- | --- |
| `--legend TEXT` | Text or Unicode supported by the chosen font |
| `--shift-legend TEXT` | Second text to the installed-view left of the main text, for example `& 7` |
| `--font PATH` | Custom TTF or OTF font |
| `--svg PATH` | Filled outline paths instead of text |
| `--height MM` | Actual outline height (default 3.5 mm) |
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

For SVGs, convert strokes and shapes to filled closed paths and flatten transforms, clips, CSS and masks before export. Only path elements in SVG/group containers are supported; SVG Y is automatically converted to upward-positive coordinates. Filled paths support nonzero/even-odd fill rules.

```bash
python keycap.py --mode led --svg symbol.svg --height 4 --y 2.5 -o symbol.3mf
```

## Bambu Studio

1. Open the generated project rather than importing it as a single merged STL.
2. Assign compatible opaque PETG to filament 1.
3. Assign filament 2 to **opaque** PETG for standard keys or **transparent** PETG for LED keys.
4. For masked LED keys, use sufficiently opaque black PETG in slot 3. The standard project carries the inherited three-slot printer configuration but only slots 1 and 2 are used.
5. Confirm the nozzle, layer heights and print orientation. Slice the object.
6. Inspect the first layers, the mask at layers 5–6, the legend openings, and the clear-to-opaque transition at layer 30. Confirm the corners remain opaque.
7. Test-print one key before printing a full set. Verify legibility, illumination, and fit.

The profile is copied from the known PETG reference project rather than guessed. Choose appropriate filament colors and process settings for your specific printer; the generator does not set physical filament opacity. The generated archives and geometry are checked automatically, but Bambu Studio slicing and physical printing must still be validated.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover all five sizes in both modes; the actual original 1.5U STL; paired text and SVG; positive closed mesh volumes; summed body/legend volume; unchanged optical components; mask opening alignment; and invalid inputs. Example output files are in `examples/`.

## Layout

- `keycap.py`: Generator CLI and geometry functions.
- `templates/standard/`: Blank body STL models, including one original source.
- `templates/led/`: Existing single-key PETG optical 3MF projects.
- `fonts/`: Default font and its redistribution license.
- `tests/`: Automated regression tests.
- `examples/`: Printable example 3MF projects.

This is the first generator version. Keep the original blank templates under version control. No repository files are modified by the script unless explicitly selected as the output, with `--force` if they already exist.
