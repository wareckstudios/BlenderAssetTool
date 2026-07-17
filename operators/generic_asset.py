"""Generic Blender operators used by future registry-only asset types."""

import bpy
from bpy.props import StringProperty

from .asset_lifecycle import (
    delete_registered_asset,
    generate_registered_asset,
    regenerate_registered_asset,
)


class BLENDERTOOL_OT_generate_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.generate_registered_asset"
    bl_label = "Generate Asset"
    bl_description = "Erzeugt den registrierten Asset-Typ"
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            root = generate_registered_asset(context, self.asset_id)
        except Exception as exc:
            self.report({"ERROR"}, f"Asset konnte nicht erzeugt werden: {exc}")
            return {"CANCELLED"}
        self.report(
            {"INFO"},
            f"{root.name} mit {int(root.get('blender_tool_part_count', 0))} Teilen erzeugt.",
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.regenerate_registered_asset"
    bl_label = "Regenerate Asset"
    bl_description = "Regeneriert die ausgewählte oder einzige Asset-Instanz"
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            _root, removed = regenerate_registered_asset(context, self.asset_id)
        except Exception as exc:
            self.report({"ERROR"}, f"Asset konnte nicht regeneriert werden: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Asset regeneriert; {removed} alte Objekte ersetzt.")
        return {"FINISHED"}


class BLENDERTOOL_OT_delete_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.delete_registered_asset"
    bl_label = "Delete Asset Type"
    bl_description = "Löscht alle Instanzen des registrierten Asset-Typs"
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            removed = delete_registered_asset(context, self.asset_id)
        except Exception as exc:
            self.report({"ERROR"}, f"Asset konnte nicht gelöscht werden: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{removed} Objekt(e) gelöscht.")
        return {"FINISHED"}
