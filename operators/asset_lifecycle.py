"""Shared operator adapter for registered asset generator lifecycles."""

from ..assets.metadata import (
    INSTANCE_ID_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    LOD_INDEX_PROPERTY,
    migrate_legacy_hierarchy,
    object_asset_id,
)
from ..assets.registry import get_asset_registry
from ..utils.collection_utils import get_generated_objects


def can_generate_asset(context, asset_id):
    scene = getattr(context, "scene", None)
    tool_properties = getattr(scene, "blender_tool", None)
    if getattr(tool_properties, "style", None) is None:
        return False
    try:
        definition = get_asset_registry().get(asset_id)
    except RuntimeError:
        return False
    return getattr(tool_properties, definition.ui.property_group_name, None) is not None


def generate_registered_asset(context, asset_id, *, variant=None):
    """Instantiate and run the generator factory registered for an asset."""
    definition = get_asset_registry().get(asset_id)
    generator = definition.create_generator(variant=variant)
    return generator.generate(context, variant=variant)


def _selected_instance_id(context, definition):
    active = getattr(getattr(context, "view_layer", None), "objects", None)
    active = getattr(active, "active", None)
    candidate = active
    while candidate is not None:
        if object_asset_id(candidate) == definition.asset_id:
            instance_id = candidate.get(INSTANCE_ID_PROPERTY)
            if instance_id:
                return instance_id
        candidate = getattr(candidate, "parent", None)

    roots = [
        obj
        for obj in get_generated_objects(definition.asset_id)
        if obj.type == "EMPTY"
        and obj.get(COMPONENT_ROLE_PROPERTY) == "ROOT"
        and int(obj.get(LOD_INDEX_PROPERTY, 0)) == 0
    ]
    if not roots:
        return None
    for root in roots:
        migrate_legacy_hierarchy(
            root,
            asset_id=definition.asset_id,
            default_variant=definition.default_variant,
        )
    if len(roots) == 1:
        return roots[0][INSTANCE_ID_PROPERTY]
    raise RuntimeError(
        f"Mehrere {definition.display_name}-Instanzen vorhanden; bitte die "
        "zu regenerierende Instanz im Viewport auswählen."
    )


def regenerate_registered_asset(context, asset_id):
    """Replace the selected or only instance without affecting its peers."""
    definition = get_asset_registry().get(asset_id)
    instance_id = _selected_instance_id(context, definition)
    generator = definition.create_generator()
    return generator.regenerate(context, instance_id=instance_id)


def delete_registered_asset(context, asset_id, *, instance_id=None):
    """Delete one registered asset type or one explicit instance."""
    definition = get_asset_registry().get(asset_id)
    return definition.create_generator().delete(context, instance_id=instance_id)
