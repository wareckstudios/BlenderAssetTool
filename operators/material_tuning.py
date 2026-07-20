"""Operators for applying and resetting profile-specific material tuning."""

import bpy

from ..materials.material_assignment import assign_materials_to_objects
from ..properties.material_tuning_properties import (
    get_material_tuning_property_group,
    get_material_tuning_settings,
    reset_material_tuning,
)
from ..properties.tool_properties import get_selected_profile_identifier
from ..styles.style_config import get_style_settings
from ..utils.collection_utils import get_generated_objects
from ..utils.localization import ENGLISH, log_exception, tr


def _can_access_tuning(context):
    scene = getattr(context, "scene", None)
    return getattr(scene, "blender_tool", None) is not None


def apply_material_tuning_to_existing(context, profile_identifier):
    """Update existing profile objects without touching their geometry."""
    objects = get_generated_objects(profile_identifier)
    if not objects:
        return None
    style = get_style_settings(context)
    tuning = get_material_tuning_settings(context, profile_identifier)
    return assign_materials_to_objects(
        objects,
        profile_identifier,
        style,
        tuning,
    )


class BLENDERTOOL_OT_apply_material_tuning(bpy.types.Operator):
    """Apply selected profile tuning to existing assets without regeneration."""

    bl_idname = "blendertool.apply_material_tuning"
    bl_label = tr("operator.apply_materials.label", ENGLISH)
    bl_description = tr("operator.apply_materials.description", ENGLISH)
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_access_tuning(context)

    def execute(self, context):
        try:
            profile_identifier = get_selected_profile_identifier(context)
            result = apply_material_tuning_to_existing(
                context,
                profile_identifier,
            )
        except Exception as exc:
            log_exception("material tuning", exc)
            self.report({"ERROR"}, tr("error.materials.apply"))
            return {"CANCELLED"}

        if result is None:
            self.report(
                {"WARNING"},
                tr("report.materials.no_assets"),
            )
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            tr("report.materials.applied", count=result.assigned_object_count),
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_reset_material_defaults(bpy.types.Operator):
    """Reset selected profile tuning and update existing assets when available."""

    bl_idname = "blendertool.reset_material_defaults"
    bl_label = tr("operator.reset_materials.label", ENGLISH)
    bl_description = tr("operator.reset_materials.description", ENGLISH)
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_access_tuning(context)

    def execute(self, context):
        try:
            profile_identifier = get_selected_profile_identifier(context)
            properties = get_material_tuning_property_group(
                context,
                profile_identifier,
            )
            reset_material_tuning(properties)
            result = apply_material_tuning_to_existing(
                context,
                profile_identifier,
            )
        except Exception as exc:
            log_exception("material reset", exc)
            self.report({"ERROR"}, tr("error.materials.reset"))
            return {"CANCELLED"}

        if result is None:
            self.report(
                {"INFO"},
                tr("report.materials.reset_empty"),
            )
        else:
            self.report(
                {"INFO"},
                tr(
                    "report.materials.reset_applied",
                    count=result.assigned_object_count,
                ),
            )
        return {"FINISHED"}
