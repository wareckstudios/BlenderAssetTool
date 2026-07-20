"""Generic Blender operators used by future registry-only asset types."""

import bpy
from bpy.props import StringProperty

from ..assets.registry import get_asset_registry
from ..properties.tool_properties import get_selected_asset_variant
from ..utils.localization import ENGLISH, log_exception, tr

from .asset_lifecycle import (
    delete_registered_asset,
    generate_registered_asset,
    regenerate_registered_asset,
)


class BLENDERTOOL_OT_generate_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.generate_registered_asset"
    bl_label = tr("operator.generate_asset.label", ENGLISH)
    bl_description = tr("operator.generate_asset.description", ENGLISH)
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
            log_exception("asset generation", exc)
            self.report({"ERROR"}, tr("error.generate"))
            return {"CANCELLED"}
        self.report(
            {"INFO"},
            tr(
                "report.asset.generated",
                name=root.name,
                count=int(root.get("blender_tool_part_count", 0)),
            ),
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.regenerate_registered_asset"
    bl_label = tr("operator.regenerate_asset.label", ENGLISH)
    bl_description = tr("operator.regenerate_asset.description", ENGLISH)
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        try:
            _root, removed = regenerate_registered_asset(context, self.asset_id)
        except Exception as exc:
            log_exception("asset regeneration", exc)
            self.report({"ERROR"}, tr("error.regenerate"))
            return {"CANCELLED"}
        self.report({"INFO"}, tr("report.asset.regenerated", count=removed))
        return {"FINISHED"}


class BLENDERTOOL_OT_delete_registered_asset(bpy.types.Operator):
    bl_idname = "blendertool.delete_registered_asset"
    bl_label = tr("operator.delete_asset.label", ENGLISH)
    bl_description = tr("operator.delete_asset.description", ENGLISH)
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
            log_exception("asset deletion", exc)
            self.report({"ERROR"}, tr("error.delete"))
            return {"CANCELLED"}
        self.report({"INFO"}, tr("report.asset.deleted", count=removed))
        return {"FINISHED"}
