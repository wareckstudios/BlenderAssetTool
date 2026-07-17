"""JSON metadata generation for exported BlenderTool assets."""

import json
from pathlib import Path

from ..assets.metadata import ASSET_VARIANT_PROPERTY, INSTANCE_ID_PROPERTY
from ..assets.registry import get_asset_registry
from ..properties.tool_properties import get_tool_properties
from ..styles.style_config import get_style_settings
from .export_config import BLENDER_TOOL_VERSION, FBX_EXPORT_SETTINGS


def _json_compatible_fbx_settings():
    return {
        key: list(value) if isinstance(value, tuple) else value
        for key, value in FBX_EXPORT_SETTINGS.items()
    }


def build_manifest(context, prepared, config):
    """Build a JSON-compatible documentation snapshot for one export."""
    tool_properties = get_tool_properties(context)
    style = get_style_settings(context)
    export_settings = _json_compatible_fbx_settings()
    export_settings.update(config.as_manifest_dict())
    export_settings["source_unit"] = "meter"
    export_settings["unreal_unit"] = "centimeter"
    definition = get_asset_registry().get(prepared.spec.generator_id)

    return {
        "asset_name": prepared.spec.asset_name,
        "generator_id": prepared.spec.generator_id,
        "asset_id": definition.asset_id,
        "asset_type": definition.display_name,
        "asset_category": definition.category,
        "asset_variant": prepared.source_root.get(
            ASSET_VARIANT_PROPERTY,
            definition.default_variant,
        ),
        "instance_id": prepared.source_root.get(INSTANCE_ID_PROPERTY),
        "capabilities": sorted(definition.capabilities),
        "asset_metadata": dict(definition.manifest_metadata),
        "blender_tool_version": BLENDER_TOOL_VERSION,
        "dimensions_m": {
            key: float(value) for key, value in prepared.dimensions_m.items()
        },
        "merged": bool(config.merge_components),
        "collision_generated": bool(prepared.collision_objects),
        "materials": prepared.material_entries(),
        "components": [
            component.as_manifest_dict() for component in prepared.components
        ],
        "collision_objects": [obj.name for obj in prepared.collision_objects],
        "source_style": {
            "preset": tool_properties.style.preset,
            "preset_modified": bool(tool_properties.style.preset_modified),
            "values": style.as_dict(),
        },
        "export_settings": export_settings,
    }


def write_manifest(path, manifest):
    """Write deterministic UTF-8 JSON; the caller controls final atomic replace."""
    target = Path(path)
    with target.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(
            manifest,
            stream,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        stream.write("\n")
