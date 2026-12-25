# LED Keycaps

## Custom Keycap Generator

Generate custom 3D-printable keycaps with text, symbols, 
and SVG legends using the Python-based generator.

The generator supports both standard multicolor keycaps 
and LED shine-through keycaps with optimized optical architecture.

**[Get Started with the Keycap Generator](generator/README.md)**

I own two mechanical keyboards and have never been fully satisfied with the replacement keycaps available for them. I started this project to create consistent, custom keycap sets with well-illuminated legends and matching filament colors across each keyboard.

The project focuses on experimental 3D-printed shine-through keycaps designed to improve legend illumination, light distribution, and printing efficiency on multi-material FDM printers. It uses transparent internal optical structures and an optional opaque mask to direct light from the keyboard LEDs toward the legends while reducing unwanted glow through the keycap body.

## Reference Keyboards

The following keyboards are the reference platforms for development and testing:

| Keycap family | Reference keyboard | Repository files |
|---|---|---|
| ErgoDox | [ErgoDox EZ](https://ergodox-ez.com/) | [keyboard/ergodox](keyboard/ergodox/) |
| Moonlander | [ZSA Moonlander](https://www.zsa.io/moonlander) | [keyboard/moonlander](keyboard/moonlander/) |

Both of my keyboards use north-facing LEDs and standard Cherry MX-style switch stems. These characteristics inform the stem geometry, LED collector placement, and internal optical design.

![ErgoDox EZ keyboard with animated RGB illumination showing the custom shine-through legends](docs/images/ergodox-ez.gif)

*My ErgoDox EZ with cycling RGB illumination, demonstrating the shine-through legends.*

## Project Objectives

- Improve legend brightness and uniformity, including for large or complex legends.
- Support north-facing keyboard LEDs.
- Reduce unwanted light leakage through the keycap body and rounded corners.
- Reduce filament changes, purge waste, and printing time.
- Maintain a consistent stem fit across keycap sizes.

## Optical Architecture

![Installed keycap cross-section showing the transparent legend, optical mask, light-spreading layer, light guide, and LED collector](docs/images/optical-architecture.png)

*Figure 1. Conceptual cross-section of the keycap in its installed orientation. The optical components and light paths are simplified and not drawn to scale.*

### Y-Shaped Light Guide

A transparent, Y-shaped internal guide distributes light from the LED collector into the light-spreading layer and toward the legend. In the north-facing LED reference designs, the collector is offset 6 mm from the stem center.

### Light-Spreading Layer

A 1.2 mm transparent internal layer distributes light across the keycap face, allowing legends outside the direct LED path to receive illumination. Its footprint is adapted to the keycap size and inset from the perimeter.

### Optical Masking

An optional 0.2 mm opaque internal layer is designed to reduce surface glow when lighter-colored body filaments are used. Transparent openings through the mask maintain the optical connection to the legends.

The revised design places the mask farther beneath the visible face, moving it from nominal print layers 3–4 to layers 5–6 (Z = 0.4–0.6 mm at a 0.1 mm layer height). The light-spreading layer and Y-shaped guide are repositioned to accommodate the mask without interrupting the optical path.

![Comparison of the original mask location at layers 3–4 and the revised location at layers 5–6](docs/images/optical-mask-placement.png)

*Figure 2. Nominal optical-mask placement in the face-down printing orientation. The revised mask remains 0.2 mm thick, and the light-spreading layer occupies Z = 0.6–1.8 mm.*

Black filament is the reference mask material. Sufficiently opaque, dark body filaments may not require a separate mask. Actual performance depends on the optical properties of the selected filaments and the LED.

### Layer 30 Optimization

The stem transitions to body-colored filament beyond a nominal build height of 3.0 mm (layer 30 at a 0.1 mm layer height). This retains transparent material where it contributes to light transmission while reducing unnecessary filament changes in the rest of the stem.

### Opaque Corners

The transparent light-spreading region is restricted to prevent clear material from extending into the rounded left and right corners of the keycap. These corners remain opaque and are printed using the body filament (filament 1).

### Stem Fit

The reference designs use a slightly relaxed cross-slot tolerance to make installation and removal easier on compatible switch stems. Stem geometry is preserved when modifying the optical components, and solid variants use the same reference fit where applicable.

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

Dimensions are in millimeters, and the spreading-area orientation depends on the individual model. The revised mask placement and spreading-layer Z values apply to the latest masked variants, rather than every historical model.

Layer numbers assume a face-down print with a uniform 0.1 mm layer height, including the first layer. Consult the slicer preview to confirm actual layer numbering.

## Model Variants

| Variant | Description |
|---|---|
| Shine-through | Transparent legend, Y-shaped light guide, light-spreading layer, opaque corners, and layer 30 optimization. |
| Optical mask | Shine-through design with an additional opaque internal mask. |
| Blank | Keycap base with the reference optical features but no predefined legend. Collector orientation may vary by model. |
| Solid | Non-shine-through keycap with the reference stem tolerance and no internal optical system. |

The repository contains design iterations and printable 3MF models. Select the variant that matches the intended keycap size, switch fit, LED orientation, and body-filament opacity.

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

Use compatible filament materials for all colors. One candidate material combination is transparent PETG for the optical structures and compatible opaque PETG for the body and optional mask.

### Printing and Verification

1. Open the selected 3MF project in Bambu Studio.
2. Confirm the filament assignments, nozzle size, and layer settings.
3. Slice the project and inspect the legend and surrounding corners for unintended transparent regions.
4. For masked models, inspect the layer preview to confirm the mask placement and ensure the transparent openings align with the legends.
5. Check the light-spreading layer, Y-shaped guide, and clear-to-opaque stem transition.
6. Print a small sample before producing a complete keyboard set.
7. Test legend illumination and stem fit on the intended keyboard.

## Experimental Testing

Each design iteration is evaluated against the following criteria:

- Legend brightness and uniformity.
- Surface glow and light leakage, particularly with light-colored body filaments.
- Differences between masked and unmasked variants.
- The effect of optical-mask depth on legend illumination.
- Stem fit and mechanical durability.
- Filament consumption, purge waste, and print duration.
- The effect of different filament colors and materials.

For meaningful optical comparisons, maintain consistent keyboard hardware, LED brightness and color, print settings, and observation conditions.

## Design Evolution

The major design changes introduced during the project include:

- A north-facing LED collector.
- A 1.2 mm internal light-spreading layer.
- A transparent, Y-shaped light guide.
- Layer 30 filament optimization.
- Corrections to keep the rounded corners opaque.
- Standardized stem socket tolerances.
- An optional 0.2 mm internal optical mask.
- Relocation of the optical mask to layers 5–6, with corresponding adjustments to the light-spreading layer and Y-shaped guide.

## Repository

- [Models](models/)
- [Keyboard files](keyboard/)
- [License](LICENSE)

## Project Status

This is an active experimental project. Models and reference print settings may evolve as physical prints are evaluated.

The revised optical-mask placement has been verified geometrically in the latest modified alphabetic, numeric, and symbol keycap sets. Its effectiveness in reducing surface glow without compromising legend brightness still requires physical printing and illumination tests.

The long-term goal is to achieve commercial-quality shine-through illumination using consumer multi-material FDM printers.

## License

The original project models, scripts, and documentation are released under the MIT License. See [LICENSE](LICENSE) for details.
