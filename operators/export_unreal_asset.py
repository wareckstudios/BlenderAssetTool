"""User-facing operators for selected and all-lamp Unreal exports."""

import bpy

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
from ..properties.tool_properties import get_selected_profile_identifier


class BLENDERTOOL_OT_export_selected_lamp_type(bpy.types.Operator):
    """Export only the lamp selected in the generator UI."""

    bl_idname = "blendertool.export_selected_lamp_type"
    bl_label = "Export Selected Lamp Type"
    bl_description = "Exportiert den ausgewählten Lampentyp nichtdestruktiv als Unreal-FBX"
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            properties = get_unreal_export_property_group(context)
            properties.export_mode = EXPORT_MODE_SELECTED
            config = get_unreal_export_config(context, EXPORT_MODE_SELECTED)
            generator_id = get_selected_profile_identifier(context)
            result = export_lamp_type(context, generator_id, config)
        except (UnrealExportError, OSError, RuntimeError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Unreal-FBX exportiert: {result.fbx_path}")
        return {"FINISHED"}


class BLENDERTOOL_OT_export_all_lamp_types(bpy.types.Operator):
    """Export all supported generated lamps to separate directories."""

    bl_idname = "blendertool.export_all_lamp_types"
    bl_label = "Export All Lamp Types"
    bl_description = "Exportiert alle erzeugten Lampentypen in getrennte Unterordner"
    bl_options = {"REGISTER"}

    def execute(self, context):
        try:
            properties = get_unreal_export_property_group(context)
            properties.export_mode = EXPORT_MODE_ALL
            config = get_unreal_export_config(context, EXPORT_MODE_ALL)
            results = export_all_lamp_types(context, config)
        except (UnrealExportError, OSError, RuntimeError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, f"{len(results)} Unreal-FBX-Dateien exportiert.")
        return {"FINISHED"}
