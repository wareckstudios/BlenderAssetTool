"""Operators for creating and regenerating the Rich Street Lamp."""

import bpy

from ..generators.rich_street_lamp_generator import (
    RICH_STREET_LAMP_GENERATOR_ID,
    RichStreetLampGenerator,
)
from ..utils.collection_utils import get_generated_objects, remove_objects


def _can_generate(context):
    scene = getattr(context, "scene", None)
    tool_properties = getattr(scene, "blender_tool", None)
    return (
        getattr(tool_properties, "style", None) is not None
        and getattr(tool_properties, "rich_street_lamp", None) is not None
    )


def _canonicalize_asset_names(root):
    """Restore stable names after transactional regeneration."""
    objects = [root, *list(root.children)]
    for obj in objects:
        canonical_name = obj.name.rsplit(".", 1)[0]
        if canonical_name.startswith("SM_RichStreetLamp_"):
            obj.name = canonical_name
            if isinstance(obj.data, bpy.types.Mesh):
                obj.data.name = f"{canonical_name}_Mesh"


class BLENDERTOOL_OT_generate_rich_street_lamp(bpy.types.Operator):
    """Generate a new Rich Street Lamp at the world origin."""

    bl_idname = "blendertool.generate_rich_street_lamp"
    bl_label = "Generate Rich Street Lamp"
    bl_description = "Erzeugt eine neue Rich Street Lamp am Weltursprung"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_generate(context)

    def execute(self, context):
        try:
            root = RichStreetLampGenerator().generate(context)
        except Exception as exc:
            self.report(
                {"ERROR"},
                f"Rich Street Lamp konnte nicht erzeugt werden: {exc}",
            )
            return {"CANCELLED"}

        part_count = int(root.get("blender_tool_part_count", 0))
        self.report(
            {"INFO"},
            f"Rich Street Lamp mit {part_count} Teilen erzeugt.",
        )
        return {"FINISHED"}


class BLENDERTOOL_OT_regenerate_rich_street_lamp(bpy.types.Operator):
    """Replace only Rich Street Lamp assets."""

    bl_idname = "blendertool.regenerate_rich_street_lamp"
    bl_label = "Regenerate Rich Street Lamp"
    bl_description = (
        "Ersetzt nur vorhandene Rich Street Lamps durch die aktuellen Einstellungen"
    )
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can_generate(context)

    def execute(self, context):
        previous_objects = get_generated_objects(RICH_STREET_LAMP_GENERATOR_ID)
        try:
            root = RichStreetLampGenerator().generate(context)
            removed_count = remove_objects(previous_objects)
            _canonicalize_asset_names(root)
        except Exception as exc:
            self.report(
                {"ERROR"},
                f"Rich Street Lamp konnte nicht neu erzeugt werden: {exc}",
            )
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Rich Street Lamp neu erzeugt; {removed_count} alte Objekte ersetzt.",
        )
        return {"FINISHED"}
