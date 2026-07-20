"""User-facing operators for selected and all-asset Unreal exports."""

import bpy

from ..assets.registry import get_asset_registry
from ..export.export_config import (
    EXPORT_MODE_ALL,
    EXPORT_MODE_SELECTED,
    UnrealExportError,
)
from ..export.fbx_exporter import export_all_lamp_types, export_lamp_type
from ..properties.export_properties import (
    get_unreal_export_config,
    get_unreal_export_property_group,
)
from ..properties.tool_properties import get_selected_asset_id
from .asset_lifecycle import _selected_instance_id
from ..utils.localization import ENGLISH, log_exception, tr


class BLENDERTOOL_OT_export_selected_lamp_type(bpy.types.Operator):
    """Export only the asset selected in the generator UI."""

    bl_idname = "blendertool.export_selected_lamp_type"
    bl_label = tr("operator.export_selected.label", ENGLISH)
    bl_description = tr("operator.export_selected.description", ENGLISH)
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            properties = get_unreal_export_property_group(context)
            properties.export_mode = EXPORT_MODE_SELECTED
            config = get_unreal_export_config(context, EXPORT_MODE_SELECTED)
            generator_id = get_selected_asset_id(context)
            definition = get_asset_registry().get(generator_id)
            instance_id = _selected_instance_id(context, definition)
            result = export_lamp_type(
                context,
                generator_id,
                config,
                instance_id=instance_id,
            )
        except (UnrealExportError, OSError, RuntimeError, ValueError) as exc:
            log_exception("selected asset export", exc)
            self.report({"ERROR"}, tr("error.export"))
            return {"CANCELLED"}
        self.report({"INFO"}, tr("report.export.selected", path=result.fbx_path))
        return {"FINISHED"}


class BLENDERTOOL_OT_export_all_lamp_types(bpy.types.Operator):
    """Export all supported generated assets to separate directories."""

    bl_idname = "blendertool.export_all_lamp_types"
    bl_label = tr("operator.export_all.label", ENGLISH)
    bl_description = tr("operator.export_all.description", ENGLISH)
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            properties = get_unreal_export_property_group(context)
            properties.export_mode = EXPORT_MODE_ALL
            config = get_unreal_export_config(context, EXPORT_MODE_ALL)
            results = export_all_lamp_types(context, config)
        except (UnrealExportError, OSError, RuntimeError, ValueError) as exc:
            log_exception("all assets export", exc)
            self.report({"ERROR"}, tr("error.export"))
            return {"CANCELLED"}
        self.report({"INFO"}, tr("report.export.all", count=len(results)))
        return {"FINISHED"}
