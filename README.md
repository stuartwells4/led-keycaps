# LED Keycaps

A source-available project for generating custom, 3D-printable keycaps for mechanical keyboards, including standard multicolor and LED shine-through designs.

I own two mechanical keyboards and have never been fully satisfied with the replacement keycaps available for them. I started this project to create consistent, custom keycap sets with well-illuminated legends and matching filament colors across each keyboard.

![ErgoDox EZ keyboard with animated RGB illumination showing the custom shine-through legends](docs/images/ergodox-ez.gif)

*My ErgoDox EZ with cycling RGB illumination, demonstrating the shine-through legends.*

## Custom Keycap Generator

The Python-based keycap generator creates printable, multicolor 3MF files from blank keycap models using text, Unicode symbols, and SVG legends.

- **Standard keycaps:** Generate opaque, multicolor keycaps from STL models or the bundled extended-size and Ultra Low body templates, without internal optical components.
- **LED keycaps:** Generate shine-through keycaps using optimized optical 3MF templates, with or without an optical mask.
- Supports 1U, 1.25U, 1.5U, 1.75U, 2U, 2.25U and 2.75U (narrow- and wide-north orientations for rectangular keys) in the 9.1 mm XDA and experimental 6.1 mm XDA Ultra Low profiles.
- Customizable text and SVG legends, stroke expansion, positioning, rotation, and independent shift legends.
- Flush legends, preserved stem geometry, and Bambu Studio PETG printing profiles.

**Print a plain blank without Python:** Download a standalone, face-down STL from [XDA standard blanks](generator/templates/standard/) or [XDA Ultra Low standard blanks](generator/templates/xda-ultra-low/standard/). All 13 size/orientation configurations are available for each profile. Import the STL into your slicer as a single-material part; it contains no optical components or legend.

**[Get started with the Keycap Generator](generator/README.md)** — installation, dependencies, command-line options, and examples.

**Experimental:** [White legend surface layer](generator/README.md#experimental-white-legend-surface-led-onoff-visibility) for LED-off visibility, with a three-key print comparison. Disabled by default; illumination and physical printing have not been validated.

### Generate a keyboard layout

The [JSON layout guide](generator/layouts/README.md) explains how to customize and generate a complete keyboard, a section, or selected keys. Included examples:

- [ErgoDox EZ QWERTY](generator/layouts/ergodox-ez-qwerty.json): 76 positions, with mixed LED and standard keycaps.
- [Ultra Low numpad](generator/layouts/numpad-ultra-low.json): 26 LED keys for the [Keychron K0 Max](https://www.keychron.com/), using the 6.1 mm profile by default.

Moonlander reference models are included; a Moonlander JSON layout is not yet bundled.

### Quick example

After installing the generator dependencies, run the following from the repository root:

```bash
cd generator
python keycap.py --mode led --size 1U --legend A --output A.3mf
```

For dark, opaque body filaments, the optical mask can be omitted:

```bash
python keycap.py --mode led --size 1U --legend A \
    --no-mask --output A-no-mask.3mf
```

For standard two-color keycaps, use `--mode standard` and either a supplied blank or your own STL.

## Optical Architecture

The LED designs use transparent internal structures to improve light distribution toward the legends, reduce unwanted light leakage, and minimize unnecessary filament changes.

![Installed keycap cross-section showing the transparent legend, optical mask, light-spreading layer, light guide, and LED collector](docs/images/optical-architecture.png)

The reference architecture includes:

- A north-facing LED collector positioned 6 mm from the stem center.
- A Y-shaped transparent light guide and 1.2 mm light-spreading layer.
- An optional 0.2 mm opaque optical mask at print layers 5–6.
- A clear-to-opaque stem transition at layer 30.
- Opaque corners and optimized stem geometry.

See the [Optical Design Documentation](docs/optical-design.md) for technical details, and the [Design History](docs/design-history.md) for the development of the reference design.

## Reference Keyboards

The keycap designs were developed and tested using the following mechanical keyboards and numpad:

| Keycap family | Reference keyboard | Repository files |
|---|---|---|
| ErgoDox | [ErgoDox EZ](https://ergodox-ez.com/) | [ErgoDox models](keyboard/ergodox/) |
| Moonlander | [ZSA Moonlander](https://www.zsa.io/moonlander) | [Moonlander models](keyboard/moonlander/) |
| Ultra Low numpad | [Keychron K0 Max](https://www.keychron.com/) | [Numpad JSON layout](generator/layouts/numpad-ultra-low.json) |

My ErgoDox EZ and Moonlander use north-facing LEDs and standard Cherry MX-style switch stems. The Keychron K0 Max is the reference platform for testing the Ultra Low numpad layout.

## Printing

The reference configuration uses a Bambu Lab P2S, a 0.2 mm nozzle, and a 0.1 mm layer height, with the keycaps printed face down. The generator uses a PETG project profile; assign compatible opaque and transparent filaments as appropriate for the selected variant.

Always inspect the generated 3MF in Bambu Studio and test-print a sample before producing a complete keyboard set.

## Repository

- [Keycap generator](generator/) — generate custom legends and printable 3MF projects.
- [JSON layouts](generator/layouts/) — example layouts, schema, and batch-generation instructions.
- [SVG legends](generator/svg/) — bundled Bootstrap Icons and usage instructions.
- [Models](models/) — blank models and reference geometry.
- [Keyboard files](keyboard/) — pre-generated keyboard-specific keycaps.
- [Optical design](docs/optical-design.md) — reference architecture, dimensions, and printing parameters.
- [Design history](docs/design-history.md) — experimental development and validation criteria.
- [Release checklist](docs/release-checklist.md) — mechanical, optical, and software validation before publishing a release.

## Project Status

The project has released v1.1.0 which adds experimental intermediate and longer keycap sizes.

The reference optical architecture and blank keycap models have been established. Current development focuses on automated keycap generation, usability, and continued print validation. The generator has passed geometric regression tests across all 13 size and orientation configurations in both profiles; slicer behavior, physical fit, and illumination should still be verified for newly generated keys.

The long-term goal is to achieve commercial-quality shine-through illumination using consumer multi-material FDM printers.

## License

New project material is offered under a [dual licensing policy](LICENSE):

- **Personal and noncommercial use:** Free for individual hobbyists, education, and noncommercial projects, including printing and sharing keycaps for noncommercial use.
- **Commercial use:** Requires a separate written commercial license from Stuart Wells. [Contact the author](https://github.com/stuartwells4) to discuss terms.

The change is prospective. Previously released MIT-licensed material retains its original [MIT License](LICENSE-MIT), including the existing main-branch and white-legend experiment versions. Included third-party assets retain their respective licenses. The new noncommercial terms are source-available, not open source.
