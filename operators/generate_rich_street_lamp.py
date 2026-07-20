"""Compatibility operators for the registered Rich Street Lamp asset."""

import bpy

from ..assets.catalog import RICH_STREET_LAMP_ID
from .asset_lifecycle import (
    can_generate_asset,
    generate_registered_asset,
    regenerate_registered_asset,
)
from ..utils.localization import ENGLISH, asset_label_key, log_exception, tr


class BLENDERTOOL_OT_generate_rich_street_lamp(bpy.types.Operator):
    bl_idname = "blendertool.generate_rich_street_lamp"
    bl_label = tr("operator.generate_rich.label", ENGLISH)
    bl_description = tr(
        "operator.generate_lamp.description",
        ENGLISH,
        asset=tr(asset_label_key("rich_street_lamp"), ENGLISH),
    )
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return can_generate_asset(context, RICH_STREET_LAMP_ID)

    def execute(self, context):
        try:
            root = generate_registered_asset(context, RICH_STREET_LAMP_ID)
        except Exception as exc:
            log_exception("Rich Street Lamp generation", exc)
            self.report({"ERROR"}, tr("error.generate"))
            return {"CANCELLED"}
        part_count = int(root.get("blender_tool_part_count", 0))
        self.report(
            {"INFO"},
            tr(
                "report.asset.generated",
                name=tr(asset_label_key("rich_street_lamp")),
                count=part_count,
            ),
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_rich_street_lamp(bpy.types.Operator):
    bl_idname = "blendertool.regenerate_rich_street_lamp"
    bl_label = tr("operator.regenerate_rich.label", ENGLISH)
    bl_description = tr(
        "operator.regenerate_lamp.description",
        ENGLISH,
        asset=tr(asset_label_key("rich_street_lamp"), ENGLISH),
    )
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return can_generate_asset(context, RICH_STREET_LAMP_ID)

    def execute(self, context):
        try:
            _root, removed_count = regenerate_registered_asset(context, RICH_STREET_LAMP_ID)
        except Exception as exc:
            log_exception("Rich Street Lamp regeneration", exc)
            self.report({"ERROR"}, tr("error.regenerate"))
            return {"CANCELLED"}
        self.report(
            {"INFO"},
            tr("report.asset.regenerated", count=removed_count),
        )
        return {"FINISHED"}
