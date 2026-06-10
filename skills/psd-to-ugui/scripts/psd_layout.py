from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable


def _safe_name(name: str, fallback: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_\-.\u4e00-\u9fff]+", "_", name or fallback).strip("._")
    return value or fallback


def ensure_dependencies() -> tuple[bool, str]:
    try:
        import psd_tools  # noqa: F401
        from PIL import Image  # noqa: F401
        return True, "psd-tools and Pillow are available"
    except Exception as exc:
        return False, f"Missing PSD dependencies: {exc}. Install with: python -m pip install 'psd-tools[composite]' Pillow"


@dataclass
class PsdExport:
    kind: str
    layer_path: str
    file: str
    bbox: list[int]
    image_bbox: list[int]
    trimmed: bool


@dataclass
class PsdLayerNode:
    name: str
    path: str
    kind: str
    visible: bool
    opacity: float
    blend_mode: str
    bbox: list[int]
    size: list[int]
    text: str | None = None
    sprite: str | None = None
    group_sprite: str | None = None
    image_bbox: list[int] | None = None
    children: list["PsdLayerNode"] = field(default_factory=list)


@dataclass
class PsdLayout:
    source: str
    document_size: list[int]
    canvas_size: list[int]
    merged_image: str | None
    nodes: list[PsdLayerNode]
    exports: list[PsdExport] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _layer_bbox(layer: Any) -> tuple[int, int, int, int]:
    bbox = getattr(layer, "bbox", None)
    if bbox is None:
        return (0, 0, 0, 0)
    return (int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))


def _layer_opacity(layer: Any) -> float:
    opacity = getattr(layer, "opacity", 255)
    try:
        return round(float(opacity) / 255.0, 4)
    except Exception:
        return 1.0


def _layer_kind(layer: Any) -> str:
    kind = getattr(layer, "kind", None)
    if kind:
        return str(kind)
    if getattr(layer, "is_group", lambda: False)():
        return "group"
    return type(layer).__name__


def _extract_text(layer: Any) -> str | None:
    engine = getattr(layer, "engine_dict", None)
    if engine is not None:
        try:
            editor = engine.get("Editor")
            if editor is not None:
                return str(editor).replace("\r", "\n")
        except Exception:
            pass
    text_data = getattr(layer, "text_data", None)
    if text_data is not None:
        try:
            return str(text_data.text)
        except Exception:
            pass
    return None


def _normalize_image(image: Any) -> Any:
    if getattr(image, "mode", None) != "RGBA":
        return image.convert("RGBA")
    return image


def _save_image(
    image: Any,
    output: Path,
    base_bbox: tuple[int, int, int, int],
    trim: bool,
) -> tuple[list[int], bool]:
    image = _normalize_image(image)
    left, top, right, bottom = base_bbox
    image_bbox = [left, top, right, bottom]
    trimmed = False
    if trim:
        alpha_bbox = image.getbbox()
        if alpha_bbox is not None:
            x0, y0, x1, y1 = alpha_bbox
            image = image.crop(alpha_bbox)
            image_bbox = [left + x0, top + y0, left + x1, top + y1]
            trimmed = True
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)
    return image_bbox, trimmed


def _export_composite(
    layer: Any,
    export_dir: Path,
    path_parts: list[str],
    kind: str,
    bbox: tuple[int, int, int, int],
    trim: bool,
    exports: list[PsdExport],
    warnings: list[str],
) -> tuple[str | None, list[int] | None]:
    if not getattr(layer, "is_visible", lambda: True)():
        return None, None
    try:
        image = layer.composite()
    except Exception as exc:
        warnings.append(f"Could not composite {kind} {'/'.join(path_parts)}: {exc}")
        return None, None
    if image is None:
        return None, None

    filename = _safe_name("__".join(path_parts), kind) + ".png"
    output = export_dir / filename
    try:
        image_bbox, trimmed = _save_image(image, output, bbox, trim)
    except Exception as exc:
        warnings.append(f"Could not save {kind} {'/'.join(path_parts)}: {exc}")
        return None, None

    output_path = str(output).replace("\\", "/")
    exports.append(PsdExport(kind=kind, layer_path="/".join(path_parts), file=output_path, bbox=list(bbox), image_bbox=image_bbox, trimmed=trimmed))
    return output_path, image_bbox


def _walk(
    layer: Any,
    layer_dir: Path | None,
    group_dir: Path | None,
    parent_names: list[str],
    trim: bool,
    exports: list[PsdExport],
    warnings: list[str],
) -> PsdLayerNode:
    name = str(getattr(layer, "name", "Layer"))
    path_parts = parent_names + [_safe_name(name, "Layer")]
    layer_path = "/".join(path_parts)
    left, top, right, bottom = _layer_bbox(layer)
    bbox = (left, top, right, bottom)
    is_group = getattr(layer, "is_group", lambda: False)()
    text = _extract_text(layer)
    node = PsdLayerNode(
        name=name,
        path=layer_path,
        kind=_layer_kind(layer),
        visible=bool(getattr(layer, "is_visible", lambda: True)()),
        opacity=_layer_opacity(layer),
        blend_mode=str(getattr(layer, "blend_mode", "normal")),
        bbox=[left, top, right, bottom],
        size=[max(0, right - left), max(0, bottom - top)],
        text=text,
    )

    if is_group:
        if group_dir is not None and node.visible and node.size[0] > 0 and node.size[1] > 0:
            node.group_sprite, node.image_bbox = _export_composite(layer, group_dir, path_parts, "group", bbox, trim, exports, warnings)
        for child in layer:
            node.children.append(_walk(child, layer_dir, group_dir, path_parts, trim, exports, warnings))
    elif layer_dir is not None and node.visible and node.size[0] > 0 and node.size[1] > 0 and text is None:
        node.sprite, node.image_bbox = _export_composite(layer, layer_dir, path_parts, "layer", bbox, trim, exports, warnings)
    return node


def parse_psd(
    psd_path: str | Path,
    layer_dir: str | Path | None = None,
    group_dir: str | Path | None = None,
    merged_image: str | Path | None = None,
    canvas_size: tuple[int, int] | None = None,
    trim: bool = False,
) -> dict[str, Any]:
    ok, message = ensure_dependencies()
    if not ok:
        raise RuntimeError(message)

    from psd_tools import PSDImage

    source = Path(psd_path)
    psd = PSDImage.open(source)
    warnings: list[str] = []
    exports: list[PsdExport] = []
    document_size = [int(psd.width), int(psd.height)]
    merged_path = None

    if merged_image is not None:
        merged_output = Path(merged_image)
        try:
            image = psd.composite()
            if image is not None:
                image_bbox, trimmed = _save_image(image, merged_output, (0, 0, int(psd.width), int(psd.height)), trim,)
                merged_path = str(merged_output).replace("\\", "/")
                exports.append(PsdExport(kind="merged", layer_path="", file=merged_path, bbox=[0, 0, int(psd.width), int(psd.height)], image_bbox=image_bbox, trimmed=trimmed))
        except Exception as exc:
            warnings.append(f"Could not export merged image: {exc}")

    layout = PsdLayout(
        source=str(source).replace("\\", "/"),
        document_size=document_size,
        canvas_size=list(canvas_size) if canvas_size else document_size,
        merged_image=merged_path,
        nodes=[_walk(layer, Path(layer_dir) if layer_dir else None, Path(group_dir) if group_dir else None, [], trim, exports, warnings) for layer in psd],
        exports=exports,
        warnings=warnings,
    )
    return asdict(layout)


def save_layout_json(layout: dict[str, Any], output_json: str | Path) -> None:
    path = Path(output_json)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding="utf-8")


def iter_nodes(nodes: Iterable[dict[str, Any]]) -> Iterable[dict[str, Any]]:
    for node in nodes:
        yield node
        yield from iter_nodes(node.get("children", []))


def count_visible_exportable_layers(layout: dict[str, Any]) -> int:
    total = 0
    for node in iter_nodes(layout.get("nodes", [])):
        if node.get("visible") and not node.get("children") and not node.get("text") and node.get("size", [0, 0])[0] > 0 and node.get("size", [0, 0])[1] > 0:
            total += 1
    return total


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Inspect a PSD and export Unity-friendly JSON, layer PNGs, group PNGs, or a merged preview.")
    parser.add_argument("psd")
    parser.add_argument("--layers", help="Directory for exported visible raster layer PNGs")
    parser.add_argument("--groups", help="Directory for exported visible group composite PNGs")
    parser.add_argument("--merged", help="Output PNG path for a flattened preview")
    parser.add_argument("--json", required=True, help="Output layout JSON path")
    parser.add_argument("--canvas", help="Canvas size as WIDTHxHEIGHT, defaults to PSD size")
    parser.add_argument("--trim", action="store_true", help="Trim transparent pixels from exported PNGs and record image_bbox")
    args = parser.parse_args()

    size = None
    if args.canvas:
        width, height = args.canvas.lower().split("x", 1)
        size = (int(width), int(height))

    result = parse_psd(args.psd, args.layers, args.groups, args.merged, size, args.trim)
    save_layout_json(result, args.json)
    print(json.dumps({"json": args.json, "exports": len(result.get("exports", [])), "warnings": result.get("warnings", [])}, ensure_ascii=False))
