"""Operator that restores the values of the selected style preset."""

import bpy

from ..properties.tool_properties import (
    apply_style_preset,
    get_style_property_group,
)
from ..styles.style_config import STYLE_PRESETS


class BLENDERTOOL_OT_reset_style_preset(bpy.types.Operator):
    """Reset all editable style values to the selected preset."""

    bl_idname = "blendertool.reset_style_preset"
    bl_label = "Reset Preset"
    bl_description = "Stellt alle Style-Werte des ausgewählten Presets wieder her"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        tool_properties = getattr(scene, "blender_tool", None)
        return getattr(tool_properties, "style", None) is not None

    def execute(self, context):
        try:
            style_properties = get_style_property_group(context)
            apply_style_preset(style_properties)
            preset_name = STYLE_PRESETS[style_properties.preset].name
        except Exception as exc:
            self.report({"ERROR"}, f"Style-Preset konnte nicht zurückgesetzt werden: {exc}")
            return {"CANCELLED"}

        self.report({"INFO"}, f"Preset '{preset_name}' wurde zurückgesetzt.")
        return {"FINISHED"}

