# SVG Keycap Legends

This directory contains a curated collection of SVG icons from [Bootstrap Icons](https://icons.getbootstrap.com/), selected for use as keycap legends in the [LED Keycaps](https://github.com/stuartwells4/led-keycaps) project.

The icons can be used to generate custom standard multicolor or LED shine-through keycaps, including navigation, media, and modifier keys. Additional icons can be downloaded from the Bootstrap Icons website as needed.

## Usage

The Python keycap generator accepts SVG files as legend geometry. For example, assuming the icons are stored in `generator/svg/`:

```bash
cd generator
python keycap.py --mode standard --size 1U \
  --svg svg/volume-mute.svg --height 4.0 --y 0.0 \
  --legend-expand 0.05 -o volume-mute.3mf
```

SVG legends can also be referenced in a keyboard layout JSON file. Paths are relative to the layout file.

```json
{
  "id": "L-r1-c7",
  "svg": "../svg/volume-mute.svg",
  "mode": "standard",
  "size": "1U",
  "height": 4.0,
  "legend_expand": 0.05,
  "x": 0.0,
  "y": 0.0
}
```

Use `--legend-expand` (CLI) or `legend_expand` (JSON) to thicken a filled SVG outline without editing the source. Values are nonnegative millimeters per edge; `0.05` adds about 0.10 mm to a straight stroke. Start with 0.025–0.05 mm for a 0.2 mm nozzle and inspect the result, since oversized expansion can close small holes. For LED keys, the mask opening follows the expanded outline. See the [legend thickness guide](../README.md#legend-stroke-thickness-build-plate-compensation).

Use SVGs with filled paths rather than stroke-only geometry. The bundled Bootstrap icons work directly, including their class attributes and implicitly closed filled outlines. Convert strokes to paths and flatten transforms when necessary. Inspect the generated keycap and slicer preview to verify that fine details are printable with the selected nozzle.

## Source and License

- Icon collection: [Bootstrap Icons](https://icons.getbootstrap.com/)
- Upstream repository: [twbs/icons](https://github.com/twbs/icons)
- License: [MIT License](https://github.com/twbs/icons/blob/main/LICENSE)
- Copyright (c) 2019-2024 The Bootstrap Authors

The original icon artwork remains attributed to the Bootstrap Authors. The LED Keycaps project does not claim authorship of these third-party icons.

Retain the original Bootstrap Icons copyright and full MIT license notice alongside the redistributed SVG assets. A copy of the upstream MIT license is included in this directory as [LICENSE](LICENSE).

The keycap generator and original keycap designs are licensed separately under the [LED Keycaps project license](https://github.com/stuartwells4/led-keycaps/blob/main/LICENSE).

Thanks to the Bootstrap Authors and contributors for making their icon library available as open source.
