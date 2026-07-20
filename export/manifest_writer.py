"""JSON metadata generation for exported BlenderTool assets."""

import json
from pathlib import Path

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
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
    raw_parameters = prepared.source_root.get(PARAMETER_VALUES_PROPERTY, "{}")
    try:
        parameter_values = json.loads(raw_parameters)
    except (TypeError, ValueError, json.JSONDecodeError):
        parameter_values = {}
    component_roles = [
        component.component_role for component in prepared.components
    ]
    material_roles = sorted(
        {
            component.material_role
            for component in prepared.components
            if component.material_role
        }
    )
    exported_visible_names = (
        [prepared.spec.asset_name]
        if config.merge_components
        else [component.source_name for component in prepared.components]
    )
    collision_components = [
        {
            "name": obj.name,
            "role": obj.get("blender_tool_collision_role", "UCX"),
            "shape": obj.get("blender_tool_collision_shape", ""),
        }
        for obj in prepared.collision_objects
    ]
    source_location = tuple(
        float(value) for value in prepared.source_root.matrix_world.translation
    )

    manifest = {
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
        "generator_version": definition.generator_version,
        "parameters": parameter_values,
        "dimensions_m": {
            key: float(value) for key, value in prepared.dimensions_m.items()
        },
        "bounds": {
            "min_m": [float(value) for value in prepared.bounds_min],
            "max_m": [float(value) for value in prepared.bounds_max],
            "dimensions_m": {
                key: float(value) for key, value in prepared.dimensions_m.items()
            },
        },
        "merged": bool(config.merge_components),
        "collision_generated": bool(prepared.collision_objects),
        "materials": prepared.material_entries(),
        "material_roles": material_roles,
        "material_slots": [
            {
                "component_role": component.component_role,
                "slots": list(component.material_names),
            }
            for component in prepared.components
        ],
        "components": [
            component.as_manifest_dict() for component in prepared.components
        ],
        "component_roles": component_roles,
        "collision_objects": [obj.name for obj in prepared.collision_objects],
        "collision_components": collision_components,
        "exported_objects": [
            *exported_visible_names,
            *(obj.name for obj in prepared.collision_objects),
        ],
        "pivot": {
            "contract": definition.manifest_metadata.get(
                "pivot_contract",
                "bottom_center_ground_level",
            ),
            "source_world_location_m": list(source_location),
            "export_location_m": [0.0, 0.0, 0.0],
            "ground_z_m": float(prepared.bounds_min[2]),
            "axis_forward": export_settings["axis_forward"],
            "axis_up": export_settings["axis_up"],
        },
        "source_style": {
            "preset": tool_properties.style.preset,
            "preset_modified": bool(tool_properties.style.preset_modified),
            "values": style.as_dict(),
        },
        "export_settings": export_settings,
    }
    asset_contract = definition.build_manifest_data(parameter_values)
    if asset_contract:
        asset_contract = dict(asset_contract)
        asset_contract.update(
            {
                "asset_instance": {
                    "instance_id": manifest["instance_id"],
                    "variant": manifest["asset_variant"],
                },
                "tool_version": BLENDER_TOOL_VERSION,
                "export_mode": config.export_mode,
            }
        )
        manifest["asset_contract"] = asset_contract
    return manifest


def build_lod_manifest_entry(prepared, config, object_states, *, collision_names=()):
    """Build one additive per-file LOD record from durable generation metadata."""
    definition = get_asset_registry().get(prepared.spec.generator_id)
    triangles = 0
    for obj in prepared.visible_objects:
        obj.data.calc_loop_triangles()
        triangles += len(obj.data.loop_triangles)
    if prepared.lod_index == 0:
        metadata = {
            "index": 0,
            "name": "LOD0",
            "requested_strategy": "SOURCE",
            "used_strategy": "SOURCE",
            "native": False,
            "fallback": False,
            "fallback_status": "NOT_USED",
            "configuration": {
                "index": 0,
                "name": "LOD0",
                "strategy": "SOURCE",
                "target_ratio": 1.0,
                "target_triangles": None,
            },
            "quality": {
                "status": "PASS",
                "source_triangles": triangles,
                "result_triangles": triangles,
                "reduction_ratio": 1.0,
                "reduction_percent": 0.0,
                "failed_checks": [],
                "critical_failed_checks": [],
                "warnings": [],
            },
            "warnings": [],
            "error_status": False,
        }
    else:
        metadata = dict(prepared.lod_metadata)
    exported_names = [state.name for state in object_states if not state.collision]
    return {
        "asset_id": definition.asset_id,
        "asset_name": prepared.spec.asset_name,
        "lod_index": prepared.lod_index,
        "lod_name": f"LOD{prepared.lod_index}",
        "fbx_filename": f"{prepared.spec.asset_name}.fbx",
        "requested_strategy": metadata["requested_strategy"],
        "used_strategy": metadata["used_strategy"],
        "native": bool(metadata.get("native", False)),
        "fallback": bool(metadata.get("fallback", False)),
        "fallback_status": metadata.get("fallback_status", "NOT_USED"),
        "source_triangles": metadata["quality"]["source_triangles"],
        "result_triangles": metadata["quality"]["result_triangles"],
        "export_triangles": triangles,
        "reduction_ratio": metadata["quality"]["reduction_ratio"],
        "reduction_percent": metadata["quality"]["reduction_percent"],
        "target_budget": metadata["quality"].get("target_budget"),
        "configuration": metadata.get("configuration", {}),
        "quality": metadata["quality"],
        "checks": metadata["quality"].get("checks", []),
        "passed_checks": [
            check["name"]
            for check in metadata["quality"].get("checks", [])
            if check.get("passed")
        ],
        "failed_checks": metadata["quality"].get("failed_checks", []),
        "material_slots": [
            {
                "component_role": component.component_role,
                "slots": list(component.material_names),
            }
            for component in prepared.components
        ],
        "material_roles": sorted(
            {
                component.material_role
                for component in prepared.components
                if component.material_role
            }
        ),
        "component_roles": [
            component.component_role for component in prepared.components
        ],
        "pivot": {
            "source_world_location_m": [
                float(value) for value in prepared.source_root.matrix_world.translation
            ],
            "export_location_m": [0.0, 0.0, 0.0],
        },
        "transform": {
            "location": [0.0, 0.0, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
        },
        "bounds": {
            "min_m": list(prepared.bounds_min),
            "max_m": list(prepared.bounds_max),
            "dimensions_m": dict(prepared.dimensions_m),
        },
        "exported_objects": exported_names,
        "collision_assignment": list(collision_names),
        "collision_exported_in_this_file": prepared.lod_index == 0 and bool(collision_names),
        "warnings": list(metadata.get("warnings", [])),
        "error_status": bool(metadata.get("error_status", False)),
        "merged": bool(config.merge_components),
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
