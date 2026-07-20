"""Operator that restores the values of the selected style preset."""

import bpy

from ..properties.tool_properties import (
    apply_style_preset,
    get_style_property_group,
)
from ..styles.style_config import STYLE_PRESETS
from ..utils.localization import ENGLISH, log_exception, tr


class BLENDERTOOL_OT_reset_style_preset(bpy.types.Operator):
    """Reset all editable style values to the selected preset."""

    bl_idname = "blendertool.reset_style_preset"
    bl_label = tr("operator.reset_preset.label", ENGLISH)
    bl_description = tr("operator.reset_preset.description", ENGLISH)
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
            preset_name = tr(
                f"style.preset.{style_properties.preset.lower()}.label"
            )
        except Exception as exc:
            log_exception("style preset reset", exc)
            self.report({"ERROR"}, tr("error.reset_preset"))
            return {"CANCELLED"}

        self.report({"INFO"}, tr("report.preset_reset", preset=preset_name))
        return {"FINISHED"}
