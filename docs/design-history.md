# Design History

[Return to project README](../README.md) · [Current optical design](optical-design.md) · [Keycap generator](../generator/README.md)

The project began as an experimental effort to improve the illumination and consistency of custom, 3D-printed replacement keycaps for the ErgoDox EZ and ZSA Moonlander. This document records the major design changes that led to the reference architecture now used by the generator.

## Design Evolution

| Design change | Purpose |
|---|---|
| North-facing LED collector | Capture light near the LED, approximately 6 mm from the stem center in the reference designs. |
| 1.2 mm light-spreading layer | Distribute light across the face of the keycap and improve illumination of legends beyond the direct LED path. |
| Y-shaped transparent light guide | Connect the LED collector to the spreading region. |
| Layer 30 optimization | Limit the clear stem region to the first 3.0 mm of build height, reducing unnecessary filament changes. |
| Opaque corner corrections | Keep transparent material from extending into the rounded corners beside the legend. |
| Stem tolerance adjustments | Improve keycap installation and removal while retaining a consistent switch fit. |
| Optional optical mask | Reduce unwanted surface glow through lighter-colored body filaments. |
| Relocated optical mask | Move the 0.2 mm mask to layers 5–6 and adjust the spreading layer and guide accordingly. |
| Size and orientation variants | Adapt the reference architecture to 1U, vertical/wide 1.5U, and vertical/wide 2U keycaps, including orientation-specific stem supports. |
| Python-based keycap generator | Reuse the established blank models and optical architecture to automatically generate standard and LED keycaps with custom legends. |
| JSON layout generation | Describe complete keyboard sets in editable JSON with per-key and shared defaults, including SVG and independently positioned shift legends. |
| Legend stroke expansion | Adjust modelled legend thickness for filament, nozzle, and build-plate effects while preserving the optical path. |
| XDA Ultra Low profile | Add a 6.1 mm-tall experimental family in all five size and orientation configurations while retaining the reference switch socket and optical features. |

## Optical Mask Position

The original mask was placed at nominal print layers 3–4. The revised design moved it farther beneath the visible face to layers 5–6, corresponding to Z = 0.4–0.6 mm at a 0.1 mm layer height. Its thickness remained 0.2 mm.

The light-spreading layer and Y-shaped guide were adjusted to maintain the optical path through the revised design.

![Comparison of the original mask location at layers 3–4 and the revised location at layers 5–6](images/optical-mask-placement.png)

*Figure 1. Comparison of nominal optical-mask placement in the face-down printing orientation. In the revised reference design, the spreading layer occupies Z = 0.6–1.8 mm.*

The revised optical-mask placement was verified geometrically in the modified alphabetic, numeric, and symbol keycap sets. Its effectiveness in reducing surface glow without compromising legend brightness remains dependent on the filament and lighting conditions, and should be evaluated with physical prints.

Older repository models may retain different optical dimensions, stem geometry, or mask placement. Use the current generator templates when creating new keycaps that should match the established reference architecture.

## Experimental Evaluation

Design iterations are evaluated against the following criteria:

- Legend brightness and uniformity.
- Surface glow and light leakage, particularly with light-colored body filaments.
- Differences between masked and unmasked variants.
- The effect of optical-mask depth on legend illumination.
- Stem fit and mechanical durability.
- Filament consumption, purge waste, and print duration.
- The effect of different filament colors and materials.

For meaningful optical comparisons, maintain consistent keyboard hardware, LED brightness and color, print settings, and observation conditions.

The project uses the [ErgoDox EZ](https://ergodox-ez.com/) and [ZSA Moonlander](https://www.zsa.io/moonlander) as reference keyboard platforms.

## Transition to a Generator-Based Workflow

The reference optical architecture and blank models are now reused by the Python generator instead of manually applying the same geometry and material assignments to every keycap. The generator supports standard multicolor keys using STL blanks or the bundled Ultra Low body and LED shine-through keys using optical 3MF templates. Batch generation uses [JSON layouts](../generator/layouts/README.md) to create one independently printable project per key.

New work focuses on usability, automated generation, regression testing, and validation of printed results. For current technical dimensions and printing guidance, refer to the [optical design documentation](optical-design.md).
