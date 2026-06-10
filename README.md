# PSD To UGUI

Locus Skill plugin for parsing Photoshop PSD files for Unity UI workflows.

## What it does

- Inspect PSD layer trees and export normalized JSON layout data.
- Export flattened previews, visible raster layers, or group composites as PNG files.
- Guide Unity UGUI prefab conversion workflows with RectTransform mapping rules.

## Usage

Install the plugin in Locus, then invoke:

```text
/psd-to-ugui <psd-file> [output-prefab-path]
```

The Skill will ask for the needed output mode and paths when they are not inferable.

## Runtime dependencies

The helper script uses Python packages `psd-tools[composite]` and `Pillow`. The Skill instructs Locus to install them into the managed Python environment when missing.

## Limitations

Photoshop masks, effects, smart objects, advanced blend modes, and exact typography may require manual review and polish after export.
