"""User-facing operators for transactional LOD generation and cleanup."""

import bpy

from ..lod.generation import generate_lods, remove_lods
from ..properties.lod_properties import (
    get_lod_configuration,
    get_lod_property_group,
)
from ..properties.tool_properties import get_selected_asset_id
from .asset_lifecycle import _selected_instance_id
from ..assets.registry import get_asset_registry


class BLENDERTOOL_OT_generate_lods(bpy.types.Operator):
    bl_idname = "blendertool.generate_lods"
    bl_label = "Generate / Update LODs"
    bl_description = "Erzeugt native oder kontrolliert reduzierte LODs transaktional"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        properties = get_lod_property_group(context)
        try:
            asset_id = get_selected_asset_id(context)
            definition = get_asset_registry().get(asset_id)
            instance_id = _selected_instance_id(context, definition)
            result = generate_lods(
                context,
                asset_id,
                get_lod_configuration(context),
                instance_id=instance_id,
            )
        except Exception as exc:
            properties.last_status = "ERROR"
            properties.last_summary = str(exc)
            self.report({"ERROR"}, f"LOD generation failed: {exc}")
            return {"CANCELLED"}
        properties.last_status = result.status
        properties.last_summary = ", ".join(
            f"{level.name}: {level.quality['result_triangles']} tris ({level.used_strategy})"
            for level in result.levels
        )
        self.report({"INFO"}, f"{len(result.levels)} LOD levels generated: {result.status}")
        return {"FINISHED"}


class BLENDERTOOL_OT_remove_lods(bpy.types.Operator):
    bl_idname = "blendertool.remove_lods"
    bl_label = "Remove LODs"
    bl_description = "Entfernt nur zusätzliche visuelle LOD-Stufen"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        properties = get_lod_property_group(context)
        try:
            asset_id = get_selected_asset_id(context)
            definition = get_asset_registry().get(asset_id)
            instance_id = _selected_instance_id(context, definition)
            removed = remove_lods(context, asset_id, instance_id=instance_id)
        except Exception as exc:
            self.report({"ERROR"}, f"LOD cleanup failed: {exc}")
            return {"CANCELLED"}
        properties.last_status = "Not generated"
        properties.last_summary = ""
        self.report({"INFO"}, f"Removed {removed} LOD object(s).")
        return {"FINISHED"}
