# LED Keycaps

Experimental 3D-printed shine-through keycaps designed to improve legend illumination, light distribution, and printing efficiency on multi-material FDM printers.

The project uses transparent internal optical structures and an optional opaque mask to direct light from keyboard LEDs toward the legends while reducing unwanted glow through the keycap body.

## Project Objectives

- Improve legend brightness and uniformity, including large or complex legends.
- Support north-facing keyboard LEDs.
- Reduce light leakage through the body and rounded corners.
- Reduce filament changes, purge waste, and printing time.
- Maintain consistent stem fit across keycap sizes.

## Optical Architecture

![Installed keycap cross-section showing the transparent legend, optical mask, light-spreading layer, light guide, and LED collector](docs/images/optical-architecture.png)

*Figure 1. Conceptual cross-section in installed orientation. Optical components and light paths are simplified and not drawn to scale.*

### Y-Shaped Light Guide

A transparent Y-shaped internal guide distributes light from the LED collector into the light-spreading layer and toward the legend. A north-facing collector is offset 6 mm from the stem center in the north-LED reference designs.

### Light-Spreading Layer

A 1.2 mm transparent internal layer distributes light across the keycap face so that legends outside the direct LED path can receive illumination. Its footprint is adapted to the keycap size and is inset from the perimeter.

### Optical Masking

An optional 0.2 mm opaque internal layer is intended to reduce surface glow when printing with lighter-colored body filaments. Transparent paths through the mask preserve the optical connection to the legends.

The revised design moves the mask farther beneath the visible face, from nominal print layers 3–4 to layers 5–6 (Z = 0.4–0.6 mm at a 0.1 mm layer height). The light-spreading layer and Y-shaped guide are repositioned to accommodate the mask while retaining their optical connection.

![Comparison of the original mask location at layers 3–4 and the revised location at layers 5–6](docs/images/optical-mask-placement.png)

*Figure 2. Nominal optical-mask placement in face-down print orientation. The revised mask remains 0.2 mm thick. The light-spreading layer occupies Z = 0.6–1.8 mm in the revised configuration.*

Black filament is the reference mask material. Sufficiently opaque dark body filaments may not require a separate mask. Actual performance depends on the optical properties of the chosen filaments and the LED.

### Layer 30 Optimization

The stem transitions to body-colored filament beyond a nominal build height of 3.0 mm (layer 30 at 0.1 mm). This retains transparent material where it is useful for light transmission and reduces unnecessary filament changes in the remaining stem region.

### Opaque Corners

The clear spreading region is restricted around the legend to keep the rounded left and right corners in body filament (filament 1). This prevents the clear material from extending into areas that should remain opaque.

### Stem Fit

The reference designs use a slightly relaxed cross-slot tolerance to improve installation and removal from compatible switch stems. Stem geometry is retained when modifying optical components, and solid variants use the same reference fit where applicable.

## Reference Design Parameters

| Parameter | Reference value |
|---|---|
| Light-spreading layer thickness | 1.2 mm |
| 1U spreading area | 11.5 × 12 mm |
| 1.5U spreading area | 11.5 × 22 mm |
| 2U spreading area | 29.5 × 12 mm |
| Y-guide width | 2.0 mm |
| Y-guide nominal extension | 0.4 mm |
| North LED collector offset | 6.0 mm |
| Optical mask thickness | 0.2 mm |
| Revised mask layers | 5–6 |
| Revised optical mask Z range | 0.4–0.6 mm |
| Revised light-spreading Z range | 0.6–1.8 mm |
| Clear stem cutoff | 3.0 mm |
| Reference stem socket depth | 5.0 mm |
| Reference cross-slot width | Approximately 1.30 mm |
| Transparent region infill | 100% |

Dimensions are in millimeters. Spreading-area orientation follows the individual model. The mask placement and revised spreading Z values apply to the latest mask variants, not every historical file. Layer numbers assume a face-down print with a uniform 0.1 mm layer height, including the first layer; consult the slicer preview for the actual layer numbering.

## Model Variants

| Variant | Description |
|---|---|
| Shine-through | Transparent legend, Y-shaped light guide, spreading layer, opaque corners, and layer 30 optimization. |
| Optical mask | Shine-through design with the additional opaque internal layer. |
| Blank | Keycap base with reference optical features but no predefined legend; collector orientation may vary by model. |
| Solid | Non-shine-through keycaps with the reference stem tolerance, without the internal optical system. |

The repository includes design iterations and printable 3MF models. Use the intended variant for the key size, switch fit, LED orientation, and body-filament opacity.

## Reference Printing Configuration

| Setting | Reference value |
|---|---|
| Printer | Bambu Lab P2S |
| Nozzle | 0.2 mm |
| Layer height | 0.1 mm |
| First layer height | 0.1 mm for the reference layer numbering |
| Orientation | Face down |
| Filament 1 | Keycap body color (opaque corners and structural portions) |
| Filament 2 | Transparent (legends and optical structures) |
| Filament 3 | Opaque black (optical-mask variants only) |
| Transparent region infill | 100% |

Use compatible filament materials for all colors. Transparent PETG and compatible opaque PETG are one candidate material combination.

### Printing and Verification

1. Open the selected 3MF project in Bambu Studio.
2. Confirm the filament assignments, nozzle, and layer settings.
3. Slice the project and inspect the legend and surrounding corners for unintended transparent regions.
4. For masked models, inspect the layer preview to confirm mask placement and transparent openings aligned with the legends.
5. Check the light-spreading layer, Y-shaped guide, and clear-to-opaque stem transition.
6. Print a small sample before producing a complete keyboard set.
7. Test illumination and stem fit on the intended keyboard.

## Experimental Testing

### Reference Test Keyboards

Physical keycap testing for this project has been performed using the following keyboard platforms:

| Keycap family | Reference keyboard | Repository files |
|---|---|---|
| ErgoDox | [ErgoDox EZ](https://ergodox-ez.com/) | [keyboard/ergodox](keyboard/ergodox/) |
| Moonlander | [ZSA Moonlander](https://www.zsa.io/moonlander) | [keyboard/moonlander](keyboard/moonlander/) |

These keyboards are the reference platforms for evaluating stem fit and legend illumination. Individual model revisions remain subject to physical print and fit testing.

Design iterations evaluate:

- Legend brightness and uniformity.
- Surface glow and leakage, especially with light-colored body filament.
- Comparison of masked and unmasked variants.
- Effect of optical-mask depth on legend illumination.
- Stem fit and mechanical durability.
- Filament consumption, purge waste, and print duration.
- Different filament colors and materials.

For meaningful optical comparisons, use the same keyboard, LED brightness and color, print settings, and observation conditions.

## Design Evolution

- North-facing LED collector.
- 1.2 mm internal light-spreading layer.
- Y-shaped transparent light guide.
- Layer 30 filament optimization.
- Opaque corner corrections.
- Standardized stem socket tolerances.
- Optional 0.2 mm internal optical mask.
- Optical mask moved to layers 5–6, with corresponding spreading-layer and Y-guide adjustments.

## Repository

- [Models](models/)
- [Keyboard files](keyboard/)
- [License](LICENSE)

## Project Status

This is an active experimental project. The models and reference settings may change as physical prints are evaluated.

The revised optical-mask placement has been checked geometrically in the latest modified alpha and number/symbol sets. Its effectiveness in reducing surface glow without reducing legend brightness remains subject to physical printing and illumination tests. The long-term objective is commercial-quality shine-through illumination using consumer multi-material FDM printers.

## License

Original project models, scripts, and documentation are released under the MIT License. See [LICENSE](LICENSE) for details.
