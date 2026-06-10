# Unity Mapping Rules

## Coordinate conversion

PSD coordinates use top-left origin. UGUI RectTransform normally uses parent-centered local coordinates.

For a PSD layer bbox `[left, top, right, bottom]` inside a canvas `canvasWidth x canvasHeight`:

- width = `right - left`
- height = `bottom - top`
- anchored X = `left + width / 2 - canvasWidth / 2`
- anchored Y = `canvasHeight / 2 - top - height / 2`
- sizeDelta = `(width, height)`

Use center anchors `(0.5, 0.5)` and pivot `(0.5, 0.5)` by default for direct visual matching.

## Hierarchy

- PSD groups map to empty RectTransform containers.
- Visible raster layers map to `Image` children.
- PSD text layers map to TextMeshProUGUI or UGUI Text depending on project convention or user choice.
- Hidden layers should not generate visible UI unless the user explicitly requests debug or alternate-state output.

## Sorting

PSD layer order is visually important. Preserve the Photoshop stacking order when assigning sibling indices. If the extracted order appears inverted in Unity, verify against a test screenshot before changing the rule.

## Sprites

For UI sprites:

- Texture Type: Sprite.
- Sprite Mode: Single.
- Mesh Type: Full Rect when exact rectangular UI matching is more important than tight mesh optimization.
- Compression: None or project UI default.
- Pixels Per Unit: use project UI default; RectTransform size should carry visual dimensions.

## Known limitations

PSD features that often need manual follow-up:

- Layer effects: shadows, glows, bevels, strokes, complex gradients.
- Adjustment layers and blend modes.
- Smart objects.
- Masks and clipping groups.
- Paragraph typography and font substitution.
- 9-slice intent. The agent should ask before turning flat images into sliced sprites.
