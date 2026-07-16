"""Assign profile materials to semantically tagged generated components."""

from dataclasses import dataclass

import bpy

from ..styles.style_config import StyleConfig
from .material_factory import get_or_create_material
from .material_profiles import get_material_profile
from .material_roles import (
    MATERIAL_PROFILE_PROPERTY,
    get_material_role,
)
from .material_tuning import DEFAULT_MATERIAL_TUNING, MaterialTuningConfig


MATERIAL_NAME_PROPERTY = "blender_tool_material_name"
MATERIAL_ASSIGNMENT_COUNT_PROPERTY = "blender_tool_material_assignment_count"


@dataclass(frozen=True)
class MaterialAssignmentResult:
    """Detached result useful to generators and headless tests."""

    profile_identifier: str
    assigned_object_count: int
    material_names: tuple


def assign_materials_to_objects(
    objects,
    profile_identifier,
    style,
    tuning=DEFAULT_MATERIAL_TUNING,
):
    """Assign one profile material per tagged mesh object.

    The function depends only on semantic roles, a profile identifier, and an
    immutable style snapshot. It has no UI or generator-class dependency.
    """
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(tuning, MaterialTuningConfig):
        raise TypeError("tuning must be an immutable MaterialTuningConfig snapshot.")
    profile = get_material_profile(profile_identifier)
    object_sequence = tuple(obj for obj in objects if obj is not None)
    if not object_sequence:
        raise ValueError("No objects were provided for material assignment.")

    materials_by_role = {}
    assigned_count = 0
    roots = []
    for obj in object_sequence:
        obj[MATERIAL_PROFILE_PROPERTY] = profile.identifier
        if obj.type == "EMPTY":
            roots.append(obj)
            continue
        if obj.type != "MESH" or not isinstance(obj.data, bpy.types.Mesh):
            continue

        role = get_material_role(obj, required=True)
        material = materials_by_role.get(role)
        if material is None:
            material = get_or_create_material(profile, role, style, tuning)
            materials_by_role[role] = material
        obj.data.materials.clear()
        obj.data.materials.append(material)
        obj.active_material_index = 0
        obj[MATERIAL_NAME_PROPERTY] = material.name
        assigned_count += 1

    if assigned_count == 0:
        raise ValueError("No role-tagged mesh objects were available for assignment.")
    for root in roots:
        root[MATERIAL_ASSIGNMENT_COUNT_PROPERTY] = sum(
            1
            for obj in object_sequence
            if obj.type == "MESH" and obj.parent is root
        )

    return MaterialAssignmentResult(
        profile_identifier=profile.identifier,
        assigned_object_count=assigned_count,
        material_names=tuple(
            sorted(material.name for material in materials_by_role.values())
        ),
    )
