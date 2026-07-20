"""Low-poly convex UCX collision primitives for supported asset profiles."""

import math

import bmesh
import bpy
from mathutils import Matrix

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    COLLISION_ROLE_UCX,
    EXPORT_ROLE_NONE,
    INSTANCE_ID_PROPERTY,
    apply_object_metadata,
)
from .export_preparation import EXPORT_COLLISION_PROPERTY


def _coordinates(components, vertex_filter=None):
    values = []
    for component in components:
        obj = component.export_object
        if obj is None:
            continue
        for vertex in obj.data.vertices:
            coordinate = vertex.co
            if vertex_filter is None or vertex_filter(coordinate):
                values.append(tuple(float(value) for value in coordinate))
    return values


def _bounds(components, vertex_filter=None):
    values = _coordinates(components, vertex_filter)
    if not values:
        raise RuntimeError("Collision-Gruppe enthält keine Geometrie.")
    minimum = tuple(min(value[axis] for value in values) for axis in range(3))
    maximum = tuple(max(value[axis] for value in values) for axis in range(3))
    return minimum, maximum


def _matching(components, *tokens):
    normalized_tokens = tuple(token.strip("_").upper() for token in tokens)
    return [
        component
        for component in components
        if any(
            token in component.component_role.upper()
            for token in normalized_tokens
        )
    ]


def _excluding(components, excluded):
    excluded_ids = {id(component) for component in excluded}
    return [component for component in components if id(component) not in excluded_ids]


def _padded_bounds(minimum, maximum, padding=0.006):
    output_minimum = []
    output_maximum = []
    for low, high in zip(minimum, maximum):
        if high - low < padding * 2.0:
            center = (low + high) * 0.5
            low = center - padding
            high = center + padding
        output_minimum.append(low)
        output_maximum.append(high)
    return tuple(output_minimum), tuple(output_maximum)


def _box_geometry(minimum, maximum):
    minimum, maximum = _padded_bounds(minimum, maximum)
    min_x, min_y, min_z = minimum
    max_x, max_y, max_z = maximum
    vertices = (
        (min_x, min_y, min_z),
        (max_x, min_y, min_z),
        (max_x, max_y, min_z),
        (min_x, max_y, min_z),
        (min_x, min_y, max_z),
        (max_x, min_y, max_z),
        (max_x, max_y, max_z),
        (min_x, max_y, max_z),
    )
    faces = (
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    )
    return vertices, faces


def component_bounds(components, vertex_filter=None):
    """Public role-based bounds helper for locally registered strategies."""
    return _bounds(tuple(components), vertex_filter)


def box_geometry(minimum, maximum):
    """Public closed box primitive for locally registered strategies."""
    return _box_geometry(minimum, maximum)


def _cylinder_geometry(minimum, maximum, sides=8):
    minimum, maximum = _padded_bounds(minimum, maximum)
    center_x = (minimum[0] + maximum[0]) * 0.5
    center_y = (minimum[1] + maximum[1]) * 0.5
    radius = max(
        (maximum[0] - minimum[0]) * 0.5,
        (maximum[1] - minimum[1]) * 0.5,
        0.008,
    )
    vertices = []
    for z_value in (minimum[2], maximum[2]):
        for index in range(sides):
            angle = math.tau * index / sides
            vertices.append(
                (
                    center_x + math.cos(angle) * radius,
                    center_y + math.sin(angle) * radius,
                    z_value,
                )
            )
    faces = [tuple(reversed(range(sides))), tuple(sides + i for i in range(sides))]
    for index in range(sides):
        following = (index + 1) % sides
        faces.append((index, following, sides + following, sides + index))
    return tuple(vertices), tuple(faces)


def cylinder_geometry(minimum, maximum, sides=8):
    """Public closed convex cylinder for locally registered strategies."""
    if isinstance(sides, bool) or not isinstance(sides, int) or sides < 6:
        raise ValueError("Collision cylinders need at least six integer sides.")
    return _cylinder_geometry(minimum, maximum, sides=sides)


def _create_collision_object(prepared, index, geometry, shape_label):
    name = f"UCX_{prepared.spec.asset_name}_{index:02d}"
    vertices, faces = geometry
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = None
    try:
        mesh.from_pydata(vertices, (), faces)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
        finally:
            bm.free()
        if mesh.validate(clean_customdata=False):
            raise RuntimeError(f"Collision-Mesh '{name}' war ungültig.")
        mesh.update(calc_edges=True)
        obj = bpy.data.objects.new(name, mesh)
        prepared.collection.objects.link(obj)
        obj.matrix_world = Matrix.Identity(4)
        apply_object_metadata(
            obj,
            asset_id=prepared.spec.generator_id,
            variant=prepared.source_root.get(ASSET_VARIANT_PROPERTY, "default"),
            instance_id=prepared.source_root[INSTANCE_ID_PROPERTY],
            component_role="COLLISION",
            export_role=EXPORT_ROLE_NONE,
            collision_role=COLLISION_ROLE_UCX,
            temporary=True,
        )
        obj[EXPORT_COLLISION_PROPERTY] = True
        obj["blender_tool_collision_shape"] = shape_label
        return obj
    except Exception:
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        raise


def classic_street_lamp_collision(prepared):
    base = _matching(prepared.components, "_Base")
    pole = _matching(prepared.components, "_Pole", "_Adapter")
    head = _excluding(prepared.components, base + pole)
    definitions = (
        (_box_geometry(*_bounds(base)), "BASE"),
        (_cylinder_geometry(*_bounds(pole)), "POLE"),
        (_box_geometry(*_bounds(head)), "HEAD"),
    )
    return definitions


def bad_street_lamp_collision(prepared):
    base = _matching(prepared.components, "_Base")
    pole = _matching(prepared.components, "_Pole")
    head = _excluding(prepared.components, base + pole)
    pole_minimum, pole_maximum = _bounds(pole)
    split_z = pole_minimum[2] + (pole_maximum[2] - pole_minimum[2]) * 0.82
    straight_bounds = _bounds(pole, lambda coordinate: coordinate.z <= split_z)
    curved_bounds = _bounds(
        pole,
        lambda coordinate: coordinate.z >= split_z - 0.03,
    )
    definitions = (
        (_box_geometry(*_bounds(base)), "BASE"),
        (_cylinder_geometry(*straight_bounds), "STRAIGHT_POLE"),
        (_box_geometry(*curved_bounds), "CURVED_POLE"),
        (_box_geometry(*_bounds(head)), "HEAD"),
    )
    return definitions


def rich_street_lamp_collision(prepared):
    base = _matching(prepared.components, "_Base")
    pole = _matching(
        prepared.components,
        "_Pole",
        "_DetailRings",
        "_UpperCrown",
    )
    arm = _matching(
        prepared.components,
        "_Arm",
        "_ArmSupport",
        "_ArmCollar",
        "_Hanger",
    )
    lantern = _excluding(prepared.components, base + pole + arm)
    definitions = (
        (_box_geometry(*_bounds(base)), "BASE"),
        (_cylinder_geometry(*_bounds(pole)), "POLE"),
        (_box_geometry(*_bounds(arm)), "ARM"),
        (_box_geometry(*_bounds(lantern)), "LANTERN"),
    )
    return definitions


def create_simple_collision(prepared):
    """Dispatch collision creation through the registered asset strategy."""
    from ..assets.registry import get_asset_registry

    asset = get_asset_registry().get(prepared.spec.generator_id)
    strategy = asset.collision_strategy
    if strategy is None:
        raise RuntimeError(
            f"Keine Collision-Definition für '{prepared.spec.generator_id}'."
        )
    definitions = strategy.builder(prepared)
    return [
        _create_collision_object(prepared, index, geometry, label)
        for index, (geometry, label) in enumerate(definitions)
    ]
