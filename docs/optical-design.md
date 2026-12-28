# Keycap Optical Design

[Return to project README](../README.md) · [Keycap generator](../generator/README.md) · [Design history](design-history.md)

This document describes the reference optical architecture used by the LED keycap generator. Standard non-shine-through keycaps use the same general mechanical approach but omit the internal optical components.

## Design Objectives

- Improve legend brightness and uniformity, including for large or complex legends.
- Support north-facing keyboard LEDs.
- Reduce unwanted light leakage through the keycap body and rounded corners.
- Reduce filament changes, purge waste, and printing time.
- Maintain consistent stem fit across keycap sizes.

## Optical Architecture

![Installed keycap cross-section showing the transparent legend, optical mask, light-spreading layer, light guide, and LED collector](images/optical-architecture.png)

*Figure 1. Conceptual cross-section of the keycap in its installed orientation. The optical components and light paths are simplified and not drawn to scale.*

### North-Facing LED Collector and Y-Shaped Light Guide

The transparent LED collector is positioned 6 mm north of the stem center in the reference designs. A transparent Y-shaped guide distributes light from the collector into the light-spreading layer and toward the legend.

### Light-Spreading Layer

A 1.2 mm transparent internal layer distributes light across the keycap face, allowing legends outside the direct LED path to receive illumination. Its footprint is adapted to the keycap size and orientation, and is inset from the perimeter.

In the current masked templates, the spreading layer occupies Z = 0.6–1.8 mm in the face-down print coordinate system.

### Optical Masking

An optional 0.2 mm opaque internal mask is designed to reduce surface glow when lighter-colored body filaments are used. The reference mask occupies Z = 0.4–0.6 mm, corresponding to nominal layers 5–6 when printing at a uniform 0.1 mm layer height.

The generator creates openings that follow the legend geometry, with a default clearance of 0.10 mm. The transparent legend inlay extends into the spreading region to maintain an optical connection.

Black filament is the reference mask material. Sufficiently opaque, dark body filaments may not require a separate mask. Use `--no-mask` in the generator to omit the mask while retaining the other optical components.

Actual performance depends on the optical properties of the selected filaments and LED. See the [design history](design-history.md#optical-mask-position) for the earlier mask placement and the rationale for relocating it.

### Layer 30 Optimization

The stem transitions to body-colored filament beyond a nominal build height of 3.0 mm (layer 30 at a 0.1 mm layer height). This retains transparent material where it contributes to light transmission while reducing unnecessary filament changes in the rest of the stem.

### Opaque Corners

The transparent light-spreading region is restricted to prevent clear material from extending into the rounded left and right corners of the keycap. These corners remain opaque and are printed using the body filament (filament 1).

### Stem Fit and Orientation

The reference designs use a slightly relaxed cross-slot tolerance to make installation and removal easier on compatible Cherry MX-style switch stems. Stem geometry is preserved when generating legends and modifying optical components.

The 1U template uses the matched Moonlander stem. The vertical and wide 1.5U and 2U variants account for the orientation of the north-facing LED and the support structure. The latest 2U Moonlander templates use a thinner central support and 1U-style end stems.

## XDA and XDA Ultra Low profiles

The generator provides two overall-height profiles in the same 13 size and
orientation configurations.

| Profile | Overall height | Nominal layers at 0.1 mm |
|---|---:|---:|
| XDA (`xda`, default) | 9.1 mm | 91 |
| XDA Ultra Low (`xda-ultra-low`, experimental) | 6.1 mm | 61 |

Ultra Low shortens the keycap body and stem support above the face while
retaining the reference MX cross-slot fit, LED collector orientation, mask
(0.4–0.6 mm), spreading layer (0.6–1.8 mm), Y-guide, opaque corners and
layer 30 transition. Its spreading geometry is relieved around the preserved
sockets where needed to avoid interference. For larger sizes, north can be
on the narrow or wide edge; choose the orientation that matches the target
switch and LED. The nominal layers are based on uniform 0.1 mm layers; confirm
actual slicing, including the first layer, in Bambu Studio.

The 1U Ultra Low prototype has been printed successfully. Physical fit,
clearance, durability and illumination of the larger 1.5U and 2U variants
remain experimental. See [profile selection in the generator guide](../generator/README.md#xda-ultra-low-profile).

## Extended sizes (experimental)

The 1.25U and 1.75U blanks extend the 1U and 1.5U reference shells, respectively. The 2.25U and 2.75U blanks extend the 2U shells, retaining their original center and end socket positions (approximately ±12 mm for the end sockets). Body stretching is confined to strips outside the protected socket region; the collector stays north at +Y with its existing 6 mm offset. The original Y-guide and clear stem modifiers are unchanged. The roof extension, spreading layer, and mask extend along the long axis while preserving their Z ranges and edge inset. Both narrow- and wide-north versions are available in both heights. Actual stabilizer compatibility, clearance, illumination uniformity, and print durability require physical tests. The added length is not achieved by scaling the switch socket.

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
| Optical mask layers | 5–6 |
| Optical mask Z range | 0.4–0.6 mm |
| Light-spreading Z range | 0.6–1.8 mm |
| Default generator mask-opening clearance | 0.10 mm |
| Default generator LED inlay depth | 0.8 mm |
| Clear stem cutoff | 3.0 mm |
| Reference stem socket depth | 5.0 mm |
| Reference cross-slot width | Approximately 1.30 mm |
| Transparent region infill | 100% |

Dimensions are in millimeters. Spreading-area dimensions are nominal reference footprints; actual orientation and socket relief depend on the template, notably for Ultra Low. The mask and spreading-layer Z ranges describe the current reference masked architecture, rather than every historical model.

Layer numbers assume a face-down print with a uniform 0.1 mm layer height, including the first layer. Consult the slicer preview to confirm actual layer numbering.

## Model Variants

| Variant | Description |
|---|---|
| Standard / solid | Non-shine-through keycap with an opaque legend and no internal optical system. |
| LED without mask | Transparent legend, Y-shaped light guide, light-spreading layer, opaque corners, and layer 30 optimization. |
| LED with mask | The LED design with an additional opaque internal mask and transparent paths aligned with the legends. |
| Blank | Keycap body or optical template without a predefined legend, intended for further customization. |

The generator accepts standard STL blanks or compatible single-key optical 3MF blanks. Standalone body-only STL exports are available for all 26 profile/size/orientation combinations in the generator's `templates/standard/` and `templates/xda-ultra-low/standard/` directories. They do not contain LED architecture or legends. In standard Ultra Low or extended-size mode it uses the body of the bundled 3MF and removes optical components. Select the profile and size matching the keycap height, stem fit, and LED orientation.

## Reference Printing Configuration

| Setting | Reference value |
|---|---|
| Printer | Bambu Lab P2S |
| Nozzle | 0.2 mm |
| Layer height | 0.1 mm |
| First layer height | 0.1 mm |
| Orientation | Face down |
| Filament 1 | Opaque keycap body, including corners and structural portions |
| Filament 2 | Transparent for LED legends and optical structures; opaque for standard legends |
| Filament 3 | Opaque black, used only for masked LED variants |
| Transparent region infill | 100% |

Use compatible filament materials for all colors. The current generator uses a PETG project profile, with transparent PETG for LED legends and optical structures and compatible opaque PETG for the body and optional mask. Standard keys use opaque filament for both the body and legend.

## Printing and Verification

1. Open the generated or pre-existing 3MF project in Bambu Studio.
2. Confirm the filament assignments, nozzle size, and layer settings.
3. Slice the project and inspect the legend and surrounding corners for unintended transparent regions.
4. For masked models, inspect layers 5–6 and confirm that the mask openings align with the legends.
5. Check the light-spreading layer, Y-shaped guide, and clear-to-opaque stem transition at layer 30.
6. Print a small sample before producing a complete keyboard set.
7. Test legend illumination and stem fit on the intended keyboard.

Geometric checks confirm the generator's mesh partition and preservation of reference optical components. They do not replace slicer inspection or physical print and illumination testing.
