# PSD To UGUI Workflow

## Required inputs

- PSD file path.
- Requested mode: inspect layer tree, export flattened preview, export individual layers, export group composites, or build a Unity UGUI Prefab.
- Output JSON path. Prefer a temp output first unless the user explicitly asks to write under `Assets/...`.
- Optional sprite/export folders:
  - Layer PNG folder for visible raster layer export.
  - Group PNG folder for visible group composite export.
  - Merged preview PNG path for flattened export.
- For Unity Prefab conversion: target Unity Prefab path, generated sprite folder, target Canvas size, and text system.
- Target Canvas size defaults to PSD document size when the user does not specify one.
- Text system: prefer the project's existing convention; otherwise ask whether to use UGUI `Text` or TextMeshPro.

## Project inspection

Before generating Unity assets, inspect the project for:

1. Existing UI prefab and sprite folders.
2. Existing Canvas scaler settings and reference resolution.
3. Whether TextMeshPro is installed and already used.
4. Naming style for generated assets.
5. Whether the target prefab path or sprite folder already exists.

Do not overwrite an existing prefab, sprite, or folder content without confirming or proving it is generated from the same source and safe to update.

## PSD extraction

Use the package helper from the package root. Install dependencies only when missing:

```bash
python -m pip install "psd-tools[composite]" Pillow
```

Inspect only:

```bash
python scripts/psd_layout.py "<source.psd>" --json "<layout.json>"
```

Export a flattened preview:

```bash
python scripts/psd_layout.py "<source.psd>" --json "<layout.json>" --merged "<preview.png>"
```

Export visible raster layers:

```bash
python scripts/psd_layout.py "<source.psd>" --json "<layout.json>" --layers "<layer-png-folder>"
```

Export group composites as independent UI images:

```bash
python scripts/psd_layout.py "<source.psd>" --json "<layout.json>" --groups "<group-png-folder>"
```

Combine modes when useful:

```bash
python scripts/psd_layout.py "<source.psd>" --json "<layout.json>" --merged "<preview.png>" --layers "<layers>" --groups "<groups>" --canvas 1920x1080 --trim
```

Prefer a temp export first. Move or copy generated PNGs into `Assets/...` only after reviewing names and target paths.

The JSON manifest records `document_size`, `canvas_size`, layer tree nodes, generated `exports`, source PSD paths, `bbox`, `image_bbox`, trim status, text values when available, and warnings.

## Unity import and prefab build

1. Import generated PNG files into Unity.
2. Set Texture Type to Sprite and Sprite Mode to Single.
3. Use transparent UI-friendly import settings; avoid compression if pixel-perfect fidelity matters.
4. Build the prefab through Unity Editor APIs using `unity_execute`; never edit prefab YAML directly.
5. Create a root GameObject with RectTransform and Canvas-compatible UI children.
6. For group nodes, create empty RectTransform containers unless the user requested group composite sprites.
7. For raster layers, create `Image` objects and assign exported sprites.
8. For text layers, create Text/TMP objects with the text content and approximate RectTransform. Font, exact style, effects, and rich typography may need manual polish.

## Validation

Agent-runnable checks:

- Run the helper and parse the JSON output summary.
- Read back the JSON manifest and confirm expected export records exist.
- Confirm every exported PNG file exists and is non-empty.
- For Unity output, read back the created prefab hierarchy with `unity_yaml_list`.
- Read target objects with `unity_yaml_read` and verify Image/Text components exist.
- Check that all exported sprite assets have valid Sprite import settings.
- Check that every visible raster layer with non-zero size has either an Image object or a documented warning.
- If available, capture the prefab or a test scene viewport and compare visually with the PSD mockup.

Manual checks that usually remain:

- Exact font matching.
- Layer effects such as shadows, strokes, gradients, masks, clipping groups, and blend modes.
- Pixel-perfect judgment and final visual polish.
