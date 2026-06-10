# PSD To UGUI

## Instructions

Use this Skill when the user wants to parse a Photoshop PSD for Unity UI work: inspect the layer tree, export a flattened preview PNG, export visible layers or groups as PNG sprites, generate a layout manifest, or build/update a Unity UGUI Prefab from the PSD.

Default deliverable depends on the request:
- **Inspect only**: normalized JSON layer tree with document size, bbox, visibility, opacity, blend mode, text when available, and warnings.
- **Export only**: flattened preview and/or per-layer/per-group PNG files plus the JSON manifest.
- **Unity UI conversion**: a UGUI Prefab under the project, with Canvas/RectTransform hierarchy matching the PSD layout, exported sprite assets for visible raster layers/groups, and Text/TMP placeholders for PSD text layers when available.

High-level workflow:
1. Clarify the source PSD path and requested output mode: inspect, merged image, layer export, group export, or UGUI Prefab. Ask for target folders/paths only when not inferable.
2. For Unity conversion, inspect the project first: UI folders, prefab naming conventions, sprite import settings, fonts/TMP usage, and Canvas scaler patterns.
3. Parse the PSD using `scripts/psd_layout.py`; install `psd-tools[composite]` and `Pillow` into the managed Python environment only when missing.
4. Export to a temp folder first unless the user explicitly gives an `Assets/...` output folder. Do not overwrite existing project assets without checking.
5. For PNG export, preserve a JSON manifest that maps every generated file back to PSD path, bbox, trim state, and visibility.
6. For Unity import, configure generated PNGs as Sprite assets with UI-friendly settings, then build/update Prefabs through Unity Editor APIs, never by directly editing prefab YAML.
7. Validate with agent-observable checks: JSON readback, expected output file existence, Unity sprite import settings, prefab hierarchy readback, and missing reference checks.
8. Report exact generated paths, assumptions, unsupported PSD features, and manual visual checks still required.

Read `references/workflow.md` for execution steps, `references/unity-mapping.md` for UGUI mapping rules, and `references/psd-tools-notes.md` when dealing with masks, effects, smart objects, text, blend modes, trimming, or export limitations.
