# LED Keycaps

An open-source project for generating custom, 3D-printable keycaps for mechanical keyboards, including standard multicolor and LED shine-through designs.

I own two mechanical keyboards and have never been fully satisfied with the replacement keycaps available for them. I started this project to create consistent, custom keycap sets with well-illuminated legends and matching filament colors across each keyboard.

![ErgoDox EZ keyboard with animated RGB illumination showing the custom shine-through legends](docs/images/ergodox-ez.gif)

*My ErgoDox EZ with cycling RGB illumination, demonstrating the shine-through legends.*

## Custom Keycap Generator

The Python-based keycap generator creates printable, multicolor 3MF files from blank keycap models using text, Unicode symbols, and SVG legends.

- **Standard keycaps:** Generate opaque, multicolor keycaps from STL models or the bundled Ultra Low body templates, without internal optical components.
- **LED keycaps:** Generate shine-through keycaps using optimized optical 3MF templates, with or without an optical mask.
- Supports 1U, 1.5U, 1.5U-wide, 2U, and 2U-wide keycaps in the 9.1 mm XDA and experimental 6.1 mm XDA Ultra Low profiles.
- Customizable text and SVG legends, stroke expansion, positioning, rotation, and independent shift legends.
- Flush legends, preserved stem geometry, and Bambu Studio PETG printing profiles.

**[Get started with the Keycap Generator](generator/README.md)** — installation, dependencies, command-line options, and examples.

### Generate a keyboard layout

The [JSON layout guide](generator/layouts/README.md) explains how to customize and generate a complete keyboard, a section, or selected keys. Included examples:

- [ErgoDox EZ QWERTY](generator/layouts/ergodox-ez-qwerty.json): 76 positions, with mixed LED and standard keycaps.
- [Ultra Low numpad](generator/layouts/numpad-ultra-low.json): 26 LED keys using the 6.1 mm profile by default.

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

The keycap designs were developed and tested using the following mechanical keyboards:

| Keycap family | Reference keyboard | Pre-generated keycaps |
|---|---|---|
| ErgoDox | [ErgoDox EZ](https://ergodox-ez.com/) | [ErgoDox models](keyboard/ergodox/) |
| Moonlander | [ZSA Moonlander](https://www.zsa.io/moonlander) | [Moonlander models](keyboard/moonlander/) |

Both of my keyboards use north-facing LEDs and standard Cherry MX-style switch stems.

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

The project is preparing for its v1.0.0 release. See the [release validation checklist](docs/release-checklist.md) for remaining physical tests and release criteria, and the [changelog](CHANGELOG.md) for development changes.

The reference optical architecture and blank keycap models have been established. Current development focuses on automated keycap generation, usability, and continued print validation. The generator has passed geometric regression tests across the five supported size and orientation variants; slicer behavior, physical fit, and illumination should still be verified for newly generated keys.

The long-term goal is to achieve commercial-quality shine-through illumination using consumer multi-material FDM printers.

## License

The original project models, scripts, and documentation are released under the [MIT License](LICENSE). Included third-party assets retain their respective licenses.
