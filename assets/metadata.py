"""Ownership metadata shared by lifecycle, export, cleanup and tests."""

import uuid

from ..version import ADDON_VERSION_STRING
from .naming import canonical_name, component_role_from_name


GENERATED_OBJECT_TAG = "blender_tool_generated"
GENERATED_GENERATOR_TAG = "blender_tool_generator"
ASSET_ID_PROPERTY = "blender_tool_asset_id"
LEGACY_ASSET_TYPE_PROPERTY = "blender_tool_asset_type"
ASSET_VARIANT_PROPERTY = "blender_tool_asset_variant"
INSTANCE_ID_PROPERTY = "blender_tool_instance_id"
COMPONENT_ROLE_PROPERTY = "blender_tool_component_role"
GENERATOR_VERSION_PROPERTY = "blender_tool_generator_version"
EXPORT_ROLE_PROPERTY = "blender_tool_export_role"
COLLISION_ROLE_PROPERTY = "blender_tool_collision_role"
TEMPORARY_PROPERTY = "blender_tool_temporary"
CANONICAL_NAME_PROPERTY = "blender_tool_canonical_name"
PARAMETER_VALUES_PROPERTY = "blender_tool_parameter_values"
LOD_INDEX_PROPERTY = "blender_tool_lod_index"
LOD_NAME_PROPERTY = "blender_tool_lod_name"
LOD_STRATEGY_PROPERTY = "blender_tool_lod_strategy"
LOD_RESULT_PROPERTY = "blender_tool_lod_result"
LOD_CONFIGURATION_PROPERTY = "blender_tool_lod_configuration"

EXPORT_ROLE_NONE = "NONE"
EXPORT_ROLE_VISIBLE = "VISIBLE"
EXPORT_ROLE_HELPER = "HELPER"
COLLISION_ROLE_NONE = "NONE"
COLLISION_ROLE_UCX = "UCX"


def new_instance_id():
    return str(uuid.uuid4())


def _valid_instance_id(value):
    try:
        uuid.UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        return False
    return True


def apply_object_metadata(
    obj,
    *,
    asset_id,
    variant,
    instance_id,
    component_role,
    export_role,
    collision_role=COLLISION_ROLE_NONE,
    temporary=False,
    generator_version=ADDON_VERSION_STRING,
):
    """Attach the complete stable ownership record to a Blender datablock."""
    if obj is None:
        raise ValueError("Cannot tag an empty object reference.")
    if not _valid_instance_id(instance_id):
        raise ValueError(f"Invalid BlenderTool instance ID: {instance_id!r}.")
    obj[GENERATED_OBJECT_TAG] = True
    obj[GENERATED_GENERATOR_TAG] = str(asset_id)  # 0.10 compatibility
    obj[ASSET_ID_PROPERTY] = str(asset_id)
    obj[LEGACY_ASSET_TYPE_PROPERTY] = str(asset_id)
    obj[ASSET_VARIANT_PROPERTY] = str(variant)
    obj[INSTANCE_ID_PROPERTY] = str(instance_id)
    obj[COMPONENT_ROLE_PROPERTY] = str(component_role)
    obj[GENERATOR_VERSION_PROPERTY] = str(generator_version)
    obj[EXPORT_ROLE_PROPERTY] = str(export_role)
    obj[COLLISION_ROLE_PROPERTY] = str(collision_role)
    obj[TEMPORARY_PROPERTY] = bool(temporary)
    obj[CANONICAL_NAME_PROPERTY] = canonical_name(obj.name)
    return obj


def tag_asset_hierarchy(
    root,
    asset_id,
    variant,
    instance_id=None,
    *,
    generator_version=ADDON_VERSION_STRING,
):
    """Finalize ownership for a generated root and each direct component."""
    if root is None:
        raise ValueError("A generated asset must return a root object.")
    resolved_instance_id = instance_id or root.get(INSTANCE_ID_PROPERTY)
    if not _valid_instance_id(resolved_instance_id):
        resolved_instance_id = new_instance_id()
    apply_object_metadata(
        root,
        asset_id=asset_id,
        variant=variant,
        instance_id=resolved_instance_id,
        component_role="ROOT",
        export_role=EXPORT_ROLE_NONE,
        generator_version=generator_version,
    )
    for child in root.children:
        export_role = (
            EXPORT_ROLE_VISIBLE if getattr(child, "type", None) == "MESH"
            else EXPORT_ROLE_HELPER
        )
        apply_object_metadata(
            child,
            asset_id=asset_id,
            variant=variant,
            instance_id=resolved_instance_id,
            component_role=child.get(
                COMPONENT_ROLE_PROPERTY,
                component_role_from_name(child.name),
            ),
            export_role=export_role,
            generator_version=generator_version,
        )
    return resolved_instance_id


def migrate_legacy_hierarchy(root, *, asset_id=None, default_variant="default"):
    """Defensively add 0.11 metadata to a 0.10 managed hierarchy."""
    resolved_asset_id = (
        asset_id
        or root.get(ASSET_ID_PROPERTY)
        or root.get(LEGACY_ASSET_TYPE_PROPERTY)
        or root.get(GENERATED_GENERATOR_TAG)
    )
    if not resolved_asset_id:
        raise ValueError(f"Legacy root '{root.name}' has no asset identifier.")
    variant = root.get(ASSET_VARIANT_PROPERTY) or default_variant
    instance_id = root.get(INSTANCE_ID_PROPERTY)
    if not _valid_instance_id(instance_id):
        instance_id = new_instance_id()
    return tag_asset_hierarchy(
        root,
        resolved_asset_id,
        variant,
        instance_id,
        generator_version=root.get(GENERATOR_VERSION_PROPERTY, ADDON_VERSION_STRING),
    )


def object_asset_id(obj):
    if obj is None:
        return None
    return (
        obj.get(ASSET_ID_PROPERTY)
        or obj.get(LEGACY_ASSET_TYPE_PROPERTY)
        or obj.get(GENERATED_GENERATOR_TAG)
    )


def object_instance_id(obj):
    if obj is None:
        return None
    return obj.get(INSTANCE_ID_PROPERTY)


def object_lod_index(obj):
    """Return 0 for productive geometry and the explicit index for LOD copies."""
    if obj is None:
        return 0
    try:
        return int(obj.get(LOD_INDEX_PROPERTY, 0))
    except (TypeError, ValueError):
        return 0


def apply_lod_metadata(obj, index, strategy, *, temporary=False):
    """Mark an already owned object as one visual LOD; collision is rejected."""
    if obj is None:
        raise ValueError("Cannot tag an empty LOD object reference.")
    if isinstance(index, bool) or not isinstance(index, int) or not 1 <= index <= 3:
        raise ValueError(f"Invalid persistent LOD index: {index!r}.")
    if obj.get(COLLISION_ROLE_PROPERTY, COLLISION_ROLE_NONE) != COLLISION_ROLE_NONE:
        raise ValueError("Collision objects cannot be tagged as visual LOD geometry.")
    obj[LOD_INDEX_PROPERTY] = index
    obj[LOD_NAME_PROPERTY] = f"LOD{index}"
    obj[LOD_STRATEGY_PROPERTY] = str(strategy)
    obj[TEMPORARY_PROPERTY] = bool(temporary)
    return obj
