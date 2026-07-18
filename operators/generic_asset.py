"""Generic Blender operators used by future registry-only asset types."""

import bpy
from bpy.props import StringProperty

from ..assets.registry import get_asset_registry
from ..properties.tool_properties import get_selected_asset_variant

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
            variant = get_selected_asset_variant(context, self.asset_id)
            root = generate_registered_asset(
                context,
                self.asset_id,
                variant=variant,
            )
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
    bl_label = "Delete Asset"
    bl_description = "Löscht die ausgewählte oder einzige Asset-Instanz"
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            from .asset_lifecycle import _selected_instance_id

            definition = get_asset_registry().get(self.asset_id)
            instance_id = _selected_instance_id(context, definition)
            removed = delete_registered_asset(
                context,
                self.asset_id,
                instance_id=instance_id,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Asset konnte nicht gelöscht werden: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{removed} Objekt(e) gelöscht.")
        return {"FINISHED"}
