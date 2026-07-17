"""Compatibility operators for the registered Classic Street Lamp asset."""

import bpy

from ..assets.catalog import CLASSIC_STREET_LAMP_ID
from .asset_lifecycle import (
    can_generate_asset,
    generate_registered_asset,
    regenerate_registered_asset,
)


class BLENDERTOOL_OT_generate_classic_street_lamp(bpy.types.Operator):
    bl_idname = "blendertool.generate_classic_street_lamp"
    bl_label = "Generate Classic Street Lamp"
    bl_description = "Erzeugt eine neue Classic Street Lamp am Weltursprung"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return can_generate_asset(context, CLASSIC_STREET_LAMP_ID)

    def execute(self, context):
        try:
            root = generate_registered_asset(context, CLASSIC_STREET_LAMP_ID)
        except Exception as exc:
            self.report({"ERROR"}, f"Classic Street Lamp konnte nicht erzeugt werden: {exc}")
            return {"CANCELLED"}
        part_count = int(root.get("blender_tool_part_count", 0))
        self.report({"INFO"}, f"Classic Street Lamp mit {part_count} Teilen erzeugt.")
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_classic_street_lamp(bpy.types.Operator):
    bl_idname = "blendertool.regenerate_classic_street_lamp"
    bl_label = "Regenerate Classic Street Lamp"
    bl_description = "Ersetzt die ausgewählte oder einzige Classic Street Lamp"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return can_generate_asset(context, CLASSIC_STREET_LAMP_ID)

    def execute(self, context):
        try:
            _root, removed_count = regenerate_registered_asset(
                context, CLASSIC_STREET_LAMP_ID
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Classic Street Lamp konnte nicht neu erzeugt werden: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Classic Street Lamp neu erzeugt; {removed_count} alte Objekte ersetzt.")
        return {"FINISHED"}
