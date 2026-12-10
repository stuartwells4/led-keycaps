# LED Keycaps

Experimental 3D-printed shine-through keycaps designed to improve LED illumination, light distribution, legend clarity, and printing efficiency.

## Project Objectives

- Improve legend brightness and uniformity.
- Support north-facing keyboard LEDs.
- Reduce unwanted light leakage through the keycap body.
- Improve illumination of large and complex legends.
- Reduce filament changes and overall printing time.
- Maintain consistent stem fit across different keycap sizes.

## Design Features

### Y-Shaped Light Guide

An internal transparent Y-shaped light guide collects light from the keyboard LED and distributes it toward the legend and upper light-spreading layer.

### Light-Spreading Layer

A 1.2 mm transparent internal layer distributes light across the keycap face, improving illumination of legends that extend beyond the LED's direct light path.

### Optical Masking

An experimental 0.2 mm black internal layer reduces unwanted illumination of lighter-colored keycap bodies while preserving transparent paths to the legends.

### Layer 30 Optimization

Transparent filament is replaced with body-colored filament in portions of the stem beyond layer 30, where transparency is no longer required. This reduces filament changes, waste, and printing time.

### Opaque Corners

The light-spreading layer is inset from the keycap perimeter to prevent unwanted illumination of the rounded corners.

## Reference Design Parameters

| Parameter | Value |
|---|---|
| Light-spreading layer | 1.2 mm |
| U1 light-spreading area | 11.5 × 12 mm |
| U1.5 light-spreading area | 11.5 × 22 mm |
| Y-shaped guide width | 2.0 mm |
| Y-guide extension | 0.4 mm |
| North LED offset | 6.0 mm |
| Optical mask thickness | 0.2 mm |
| Clear stem cutoff | 3.0 mm |
| Clear region infill | 100% |

## Reference Printing Configuration

| Setting | Value |
|---|---|
| Printer | Bambu Lab P2S |
| Nozzle | 0.2 mm |
| Layer height | 0.1 mm |
| Orientation | Face down |
| Filament 1 | Keycap body color |
| Filament 2 | Transparent |
| Filament 3 | Black optical mask |

Use compatible filament materials for all three colors.

## Experimental Testing

Successive design iterations evaluate:

- Legend brightness and uniformity
- Surface glow and light leakage
- Optical mask effectiveness
- Stem fit and mechanical durability
- Filament consumption
- Printing time
- Different filament colors and materials

## Project Status

This is an active experimental project. Designs are provided as 3MF files and are subject to revision based on physical printing and optical testing.

The goal is to achieve commercial-quality shine-through illumination using consumer multi-material FDM 3D printers.

## License

Original 3D models, design files, scripts, and documentation are released under the MIT License. See [LICENSE](LICENSE) for details.