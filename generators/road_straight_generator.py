"""Productive straight modular-road reference generator."""

import json

import bmesh
import bpy
from mathutils import Matrix

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from ..export.collision_generation import box_geometry
from ..materials.material_roles import set_material_role
from ..properties.road_straight_properties import (
    ROAD_STRAIGHT_PARAMETER_NAMES,
    ROAD_STRAIGHT_PARAMETER_SPECS,
    RoadStraightParameters,
)
from ..roads.contract import (
    CURB_LEFT_ROLE,
    CURB_RIGHT_ROLE,
    ROAD_CONTRACT,
    ROAD_MARKING_MATERIAL_ROLE,
    ROAD_MARKINGS_ROLE,
    ROAD_SURFACE_ROLE,
    SIDEWALK_LEFT_ROLE,
    SIDEWALK_RIGHT_ROLE,
    collision_specs,
    component_specs,
    connection_records,
    longitudinal_segments,
    marking_intervals,
)
from ..utils.collection_utils import remove_objects
from .base_generator import BaseGenerator


ROAD_STRAIGHT_GENERATOR_ID = "road_straight"
ROAD_STRAIGHT_ROOT_NAME = "SM_RoadStraight_Root"

_COMPONENT_NAMES = {
    ROAD_SURFACE_ROLE: "SM_RoadStraight_00_RoadSurface",
    SIDEWALK_LEFT_ROLE: "SM_RoadStraight_10_SidewalkLeft",
    SIDEWALK_RIGHT_ROLE: "SM_RoadStraight_11_SidewalkRight",
    CURB_LEFT_ROLE: "SM_RoadStraight_20_CurbLeft",
    CURB_RIGHT_ROLE: "SM_RoadStraight_21_CurbRight",
    ROAD_MARKINGS_ROLE: "SM_RoadStraight_90_RoadMarkings",
}


class _RoadMeshBuilder:
    """Build closed axis-aligned road prisms without operators or transforms."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def add_segmented_box(self, minimum, maximum, segments=1):
        min_x, min_y, min_z = (float(value) for value in minimum)
        max_x, max_y, max_z = (float(value) for value in maximum)
        if not min_x < max_x or not min_y < max_y or not min_z < max_z:
            raise ValueError("Road prisms require strictly increasing bounds.")
        segments = int(segments)
        if segments < 1:
            raise ValueError("Road prisms need at least one longitudinal segment.")
        offset = len(self.vertices)
        for index in range(segments + 1):
            y_value = min_y + (max_y - min_y) * index / segments
            self.vertices.extend(
                (
                    (min_x, y_value, min_z),
                    (max_x, y_value, min_z),
                    (max_x, y_value, max_z),
                    (min_x, y_value, max_z),
                )
            )
        self.faces.append(tuple(offset + value for value in (0, 1, 2, 3)))
        final = offset + segments * 4
        self.faces.append(tuple(final + value for value in (3, 2, 1, 0)))
        for index in range(segments):
            current = offset + index * 4
            following = current + 4
            self.faces.extend(
                (
                    (current, following, following + 1, current + 1),
                    (current + 1, following + 1, following + 2, current + 2),
                    (current + 2, following + 2, following + 3, current + 3),
                    (current + 3, following + 3, following, current),
                )
            )


class RoadStraightGenerator(BaseGenerator):
    """Generate connector-stable straight two-lane road modules."""

    generator_id = ROAD_STRAIGHT_GENERATOR_ID
    native_lod_indices = frozenset({1, 2, 3})

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._active_lod_index = 0
        self._target_collection_override = None

    def validate(self, context):
        parameters = super().validate(context)
        if not isinstance(parameters, RoadStraightParameters):
            raise TypeError("Straight-road validation returned an incompatible snapshot.")
        return parameters

    def get_manifest_parameters(self, snapshot, root):
        values = super().get_manifest_parameters(snapshot, root)
        values.update(
            {
                "length": float(root["blender_tool_road_length_m"]),
                "profile_id": str(root["blender_tool_road_profile_id"]),
                "module_grid_m": ROAD_CONTRACT.module_grid_m,
            }
        )
        return values

    def build_native_lod(self, context, index, source_root, collection):
        if not self.supports_native_lod(index):
            return super().build_native_lod(context, index, source_root, collection)
        try:
            stored = json.loads(source_root.get(PARAMETER_VALUES_PROPERTY, "{}"))
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("Straight-road LOD0 has invalid stored parameters.") from exc
        values = {
            name: stored.get(name, ROAD_STRAIGHT_PARAMETER_SPECS[name].default)
            for name in ROAD_STRAIGHT_PARAMETER_NAMES
        }
        parameters = RoadStraightParameters(**values)
        previous = (
            self._active_parameters,
            self._active_variant,
            self._active_instance_id,
            self._active_lod_index,
            self._target_collection_override,
        )
        self._active_parameters = parameters
        self._active_variant = source_root.get(ASSET_VARIANT_PROPERTY, "default")
        self._active_instance_id = source_root[INSTANCE_ID_PROPERTY]
        self._active_lod_index = int(index)
        self._target_collection_override = collection
        try:
            root = self.build_asset(context)
            root.parent = source_root
            root.matrix_parent_inverse = Matrix.Identity(4)
            root.matrix_basis = Matrix.Identity(4)
            return root
        finally:
            (
                self._active_parameters,
                self._active_variant,
                self._active_instance_id,
                self._active_lod_index,
                self._target_collection_override,
            ) = previous

    def _create_root(self, collection):
        root = bpy.data.objects.new(ROAD_STRAIGHT_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "ARROWS"
        root.empty_display_size = 0.50
        root["blender_tool_asset_type"] = ROAD_STRAIGHT_GENERATOR_ID
        root["blender_tool_units"] = "meters"
        self.tag_generated_object(root)
        return root

    def _create_component(self, role, material_role, builder, collection, root):
        name = _COMPONENT_NAMES[role]
        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        obj = None
        try:
            mesh.from_pydata(builder.vertices, (), builder.faces)
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-9)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(mesh)
            finally:
                bm.free()
            if mesh.validate(clean_customdata=False):
                raise RuntimeError(f"Road mesh '{name}' contained invalid data.")
            mesh.update(calc_edges=True)
            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = root
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.matrix_basis = Matrix.Identity(4)
            set_material_role(obj, material_role)
            self.tag_generated_object(obj, component_role=role)
            return obj
        except Exception:
            if obj is not None and bpy.data.objects.get(obj.name) is obj:
                bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
            raise

    def build_asset(self, context):
        parameters = self._active_parameters
        if not isinstance(parameters, RoadStraightParameters):
            raise RuntimeError("Straight-road parameters were not validated.")
        collection = self._target_collection_override or self.get_target_collection(context)
        root = None
        created = []
        try:
            root = self._create_root(collection)
            created.append(root)
            segments = longitudinal_segments(parameters.length, self._active_lod_index)
            for spec in component_specs(parameters.length, parameters.profile_options):
                builder = _RoadMeshBuilder()
                builder.add_segmented_box(spec.minimum, spec.maximum, segments)
                created.append(
                    self._create_component(
                        spec.role,
                        spec.material_role,
                        builder,
                        collection,
                        root,
                    )
                )

            if parameters.road_markings:
                marking_builder = _RoadMeshBuilder()
                half_width = ROAD_CONTRACT.marking_width_m * 0.5
                bottom = (
                    ROAD_CONTRACT.roadway_height_m
                    + ROAD_CONTRACT.marking_surface_offset_m
                )
                top = bottom + ROAD_CONTRACT.marking_thickness_m
                for start, end in marking_intervals(
                    parameters.length,
                    self._active_lod_index,
                    parameters.marking_phase_m,
                ):
                    marking_builder.add_segmented_box(
                        (-half_width, start, bottom),
                        (half_width, end, top),
                        1,
                    )
                created.append(
                    self._create_component(
                        ROAD_MARKINGS_ROLE,
                        ROAD_MARKING_MATERIAL_ROLE,
                        marking_builder,
                        collection,
                        root,
                    )
                )

            connections = connection_records(parameters.length, parameters.profile_options)
            root["blender_tool_road_contract_version"] = 1
            root["blender_tool_road_profile_id"] = parameters.profile_options.identifier
            root["blender_tool_road_length_m"] = parameters.length
            root["blender_tool_road_module_grid_m"] = ROAD_CONTRACT.module_grid_m
            root["blender_tool_road_connections"] = json.dumps(
                [connection.as_dict() for connection in connections],
                sort_keys=True,
                separators=(",", ":"),
            )
            root["blender_tool_road_markings"] = parameters.road_markings
            root["blender_tool_road_marking_phase_m"] = parameters.marking_phase_m
            root["blender_tool_road_sidewalks"] = parameters.sidewalks
            root["blender_tool_road_curbs"] = parameters.curbs
            root["blender_tool_part_count"] = len(created) - 1
            root["blender_tool_lod_level"] = int(self._active_lod_index)
            self.assign_materials(context, created, self.get_style_settings(context))
            return root
        except Exception:
            remove_objects(created)
            raise


def road_straight_collision(prepared):
    """Return the central closed low-poly collision profile for export."""
    try:
        stored = json.loads(prepared.source_root.get(PARAMETER_VALUES_PROPERTY, "{}"))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("Straight-road source has invalid collision parameters.") from exc
    parameters = RoadStraightParameters(
        **{
            name: stored.get(name, ROAD_STRAIGHT_PARAMETER_SPECS[name].default)
            for name in ROAD_STRAIGHT_PARAMETER_NAMES
        }
    )
    return tuple(
        (box_geometry(spec.minimum, spec.maximum), spec.label)
        for spec in collision_specs(parameters.length, parameters.profile_options)
    )
