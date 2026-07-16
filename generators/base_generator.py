"""Base class used by all current and future BlenderTool generators."""

from ..styles.style_config import get_style_settings
from ..utils.collection_utils import (
    GENERATED_GENERATOR_TAG,
    GENERATED_OBJECT_TAG,
    get_or_create_generated_collection,
)


class BaseGenerator:
    """Provide common collection, style, and object-tagging behavior."""

    generator_id = "base"

    def generate(self, context):
        """Generate an asset and return its root object."""
        raise NotImplementedError("Generators must implement generate().")

    def get_target_collection(self, context):
        """Return the generated-assets collection for the current scene."""
        scene = getattr(context, "scene", None)
        if scene is None:
            raise RuntimeError("No active Blender scene is available.")
        return get_or_create_generated_collection(scene)

    def get_style_settings(self, context):
        """Return an immutable style snapshot shared by all generators."""
        return get_style_settings(context)

    def tag_generated_object(self, obj):
        """Mark an object as managed by BlenderTool."""
        if obj is None:
            raise ValueError("Cannot tag an empty object reference.")
        obj[GENERATED_OBJECT_TAG] = True
        obj[GENERATED_GENERATOR_TAG] = self.generator_id

    def assign_materials(self, context, objects, style):
        """Apply the generator profile through the shared material layer."""
        from ..materials.material_assignment import assign_materials_to_objects
        from ..properties.material_tuning_properties import (
            get_material_tuning_settings,
        )

        tuning = get_material_tuning_settings(context, self.generator_id)
        return assign_materials_to_objects(
            objects,
            self.generator_id,
            style,
            tuning,
        )
