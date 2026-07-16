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
    """Apply selected profile tuning to existing lamps without regeneration."""

    bl_idname = "blendertool.apply_material_tuning"
    bl_label = "Apply Material Tuning"
    bl_description = (
        "Aktualisiert vorhandene Lampen des ausgewählten Typs ohne Geometrieänderung"
    )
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
            self.report({"ERROR"}, f"Material-Tuning konnte nicht angewendet werden: {exc}")
            return {"CANCELLED"}

        if result is None:
            self.report(
                {"WARNING"},
                "Für den ausgewählten Lampentyp existieren keine erzeugten Objekte.",
            )
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Material-Tuning auf {result.assigned_object_count} Objekt(e) angewendet.",
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_reset_material_defaults(bpy.types.Operator):
    """Reset selected profile tuning and update existing lamps when available."""

    bl_idname = "blendertool.reset_material_defaults"
    bl_label = "Reset Material Defaults"
    bl_description = (
        "Setzt das Material-Tuning des ausgewählten Lampentyps auf Profilstandard zurück"
    )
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
            self.report({"ERROR"}, f"Materialstandard konnte nicht geladen werden: {exc}")
            return {"CANCELLED"}

        if result is None:
            self.report(
                {"INFO"},
                "Material-Tuning zurückgesetzt; noch keine passenden Lampen vorhanden.",
            )
        else:
            self.report(
                {"INFO"},
                f"Materialstandard auf {result.assigned_object_count} Objekt(e) angewendet.",
            )
        return {"FINISHED"}
