"""Operators for creating and regenerating the Bad Street Lamp."""

import bpy

from ..generators.bad_street_lamp_generator import (
    BAD_STREET_LAMP_GENERATOR_ID,
    BadStreetLampGenerator,
)
from ..utils.collection_utils import get_generated_objects, remove_objects


def _can_generate(context):
    scene = getattr(context, "scene", None)
    tool_properties = getattr(scene, "blender_tool", None)
    return (
        getattr(tool_properties, "style", None) is not None
        and getattr(tool_properties, "bad_street_lamp", None) is not None
    )


def _canonicalize_asset_names(root):
    """Restore stable names after transactional regeneration."""
    objects = [root, *list(root.children)]
    for obj in objects:
        canonical_name = obj.name.rsplit(".", 1)[0]
        if canonical_name.startswith("SM_BadStreetLamp_"):
            obj.name = canonical_name
            if isinstance(obj.data, bpy.types.Mesh):
                obj.data.name = f"{canonical_name}_Mesh"


class BLENDERTOOL_OT_generate_bad_street_lamp(bpy.types.Operator):
    """Generate a new Bad Street Lamp at the world origin."""

    bl_idname = "blendertool.generate_bad_street_lamp"
    bl_label = "Generate Bad Street Lamp"
    bl_description = "Erzeugt eine neue Bad Street Lamp am Weltursprung"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_generate(context)

    def execute(self, context):
        try:
            root = BadStreetLampGenerator().generate(context)
        except Exception as exc:
            self.report(
                {"ERROR"},
                f"Bad Street Lamp konnte nicht erzeugt werden: {exc}",
            )
            return {"CANCELLED"}

        part_count = int(root.get("blender_tool_part_count", 0))
        self.report(
            {"INFO"},
            f"Bad Street Lamp mit {part_count} Teilen erzeugt.",
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_bad_street_lamp(bpy.types.Operator):
    """Replace only Bad Street Lamp assets."""

    bl_idname = "blendertool.regenerate_bad_street_lamp"
    bl_label = "Regenerate Bad Street Lamp"
    bl_description = (
        "Ersetzt nur vorhandene Bad Street Lamps durch die aktuellen Einstellungen"
    )
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_generate(context)

    def execute(self, context):
        previous_objects = get_generated_objects(BAD_STREET_LAMP_GENERATOR_ID)
        try:
            root = BadStreetLampGenerator().generate(context)
            removed_count = remove_objects(previous_objects)
            _canonicalize_asset_names(root)
        except Exception as exc:
            self.report(
                {"ERROR"},
                f"Bad Street Lamp konnte nicht neu erzeugt werden: {exc}",
            )
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Bad Street Lamp neu erzeugt; {removed_count} alte Objekte ersetzt.",
        )
        return {"FINISHED"}

