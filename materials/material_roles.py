"""Stable semantic roles shared by every BlenderTool material profile."""

from enum import Enum


MATERIAL_ROLE_PROPERTY = "blender_tool_material_role"
MATERIAL_PROFILE_PROPERTY = "blender_tool_material_profile"
MANAGED_MATERIAL_PROPERTY = "blender_tool_managed_material"


class MaterialRole(str, Enum):
    """Describe a component's material purpose without naming a material."""

    METAL_PRIMARY = "METAL_PRIMARY"
    METAL_DECORATIVE = "METAL_DECORATIVE"
    GLASS = "GLASS"
    LIGHT_SOURCE = "LIGHT_SOURCE"
    WOOD = "WOOD"
    PAINTED_METAL = "PAINTED_METAL"
    FASTENER = "FASTENER"
    ASPHALT = "ASPHALT"
    CONCRETE = "CONCRETE"
    ROAD_MARKING = "ROAD_MARKING"


MATERIAL_ROLES = frozenset(role.value for role in MaterialRole)


def normalize_material_role(role):
    """Return a validated role value suitable for Blender custom properties."""
    if isinstance(role, MaterialRole):
        return role.value
    try:
        return MaterialRole(str(role)).value
    except ValueError as exc:
        raise ValueError(f"Unknown BlenderTool material role: {role!r}") from exc


def set_material_role(obj, role):
    """Attach a stable semantic role to a Blender object."""
    if obj is None:
        raise ValueError("Cannot assign a material role to an empty object.")
    value = normalize_material_role(role)
    obj[MATERIAL_ROLE_PROPERTY] = value
    return value


def get_material_role(obj, required=False):
    """Read and validate an object's semantic material role."""
    if obj is None:
        if required:
            raise ValueError("Cannot read a material role from an empty object.")
        return None
    value = obj.get(MATERIAL_ROLE_PROPERTY)
    if value is None:
        if required:
            raise ValueError(f"Object '{obj.name}' has no material role.")
        return None
    return normalize_material_role(value)
