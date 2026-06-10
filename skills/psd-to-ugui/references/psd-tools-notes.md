# psd-tools Notes

## Dependency

Use the managed Python environment when possible. Install only if import checks fail:

```bash
python -m pip install "psd-tools[composite]" Pillow
```

The helper depends on `psd_tools.PSDImage` and PIL images returned by `PSDImage.composite()` / `Layer.composite()`. The optional `composite` extra is required for more reliable rendering of vector layers, effects, masks, and blend modes.

## Helper output

`scripts/psd_layout.py` supports:

- `--json <layout.json>`: always required; writes the layer tree and export manifest.
- `--merged <preview.png>`: writes a flattened document preview.
- `--layers <folder>`: writes visible non-text leaf layers as PNGs.
- `--groups <folder>`: writes visible group composites as PNGs.
- `--canvas WIDTHxHEIGHT`: overrides the Unity canvas/reference size in JSON.
- `--trim`: trims transparent pixels from exported PNGs and records the trimmed `image_bbox`.

The JSON contains:

- `source`: PSD path.
- `document_size`: original PSD size.
- `canvas_size`: requested Unity reference size.
- `merged_image`: preview path when exported.
- `nodes`: recursive layer tree.
- `exports`: generated PNG records with `kind`, `layer_path`, `file`, `bbox`, `image_bbox`, and `trimmed`.
- `warnings`: non-fatal parse/export issues.

## Unity workflow notes

- Use untrimmed exports for direct RectTransform matching unless the Unity builder reads `image_bbox` and offsets the RectTransform accordingly.
- Use trimmed exports when reducing transparent texture area is more important than one-to-one PSD bbox placement.
- Prefer layer exports for editable UGUI hierarchy; prefer group exports when a group contains many effects or complex blending that Unity cannot reproduce cheaply.
- Text layer content extraction is best-effort; final font, kerning, line spacing, and rich typography usually need human review.

## Known limitations

- Some PSD effects, adjustment layers, smart objects, masks, clipping groups, and advanced blend modes may not match Photoshop exactly.
- Text may be available as metadata while the visual rendered pixels are still needed for exact appearance.
- Large PSDs can be memory-intensive during compositing; export only the needed mode when possible.

## Source references

- psd-tools Usage: https://psd-tools.readthedocs.io/en/stable/usage.html
- psd-tools PSDImage API: https://psd-tools.readthedocs.io/en/stable/reference/psd_tools.html
- psd-tools composite API: https://psd-tools.readthedocs.io/en/latest/reference/psd_tools.composite.html
