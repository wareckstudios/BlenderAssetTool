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
from ..utils.localization import ENGLISH, log_exception, tr


class BLENDERTOOL_OT_generate_lods(bpy.types.Operator):
    bl_idname = "blendertool.generate_lods"
    bl_label = tr("operator.generate_lods.label", ENGLISH)
    bl_description = tr("operator.generate_lods.description", ENGLISH)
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
            properties.last_summary = ""
            log_exception("LOD generation", exc)
            self.report({"ERROR"}, tr("error.lods.generate"))
            return {"CANCELLED"}
        properties.last_status = result.status
        properties.last_summary = ";".join(
            f"{level.name}|{level.quality['result_triangles']}|{level.used_strategy}"
            for level in result.levels
        )
        self.report(
            {"INFO"},
            tr(
                "report.lods.generated",
                count=len(result.levels),
                status=result.status,
            ),
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_remove_lods(bpy.types.Operator):
    bl_idname = "blendertool.remove_lods"
    bl_label = tr("operator.remove_lods.label", ENGLISH)
    bl_description = tr("operator.remove_lods.description", ENGLISH)
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        properties = get_lod_property_group(context)
        try:
            asset_id = get_selected_asset_id(context)
            definition = get_asset_registry().get(asset_id)
            instance_id = _selected_instance_id(context, definition)
            removed = remove_lods(context, asset_id, instance_id=instance_id)
        except Exception as exc:
            log_exception("LOD cleanup", exc)
            self.report({"ERROR"}, tr("error.lods.remove"))
            return {"CANCELLED"}
        properties.last_status = "NOT_GENERATED"
        properties.last_summary = ""
        self.report({"INFO"}, tr("report.lods.removed", count=removed))
        return {"FINISHED"}
