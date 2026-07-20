"""Production generator for the canonical orthogonal four-way intersection."""

import json

import bmesh
import bpy
from mathutils import Matrix

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from ..materials.material_roles import set_material_role
from ..properties.road_intersection_properties import (
    ROAD_INTERSECTION_PARAMETER_NAMES,
    ROAD_INTERSECTION_PARAMETER_SPECS,
    RoadIntersectionParameters,
)
from ..roads.contract import (
    ASPHALT_MATERIAL_ROLE,
    CONCRETE_MATERIAL_ROLE,
    CURBS_ROLE,
    ROAD_CONTRACT,
    ROAD_MARKINGS_ROLE,
    ROAD_MARKING_MATERIAL_ROLE,
    ROAD_SURFACE_ROLE,
    SIDEWALKS_ROLE,
    bounded_marking_intervals,
    intersection_connection_records,
    intersection_corner_segments,
    intersection_road_arm_segments,
    reverse_marking_phase,
)
from ..roads.intersection_contract import (
    INTERSECTION_TYPE,
    intersection_collision_records,
)
from ..roads.intersection_geometry import (
    corner_band_geometry,
    centered_square_prism_geometry,
    extrude_polygon,
    plus_prism_geometry,
    rectangle_prism_geometry,
    rotate_geometry,
)
from ..utils.collection_utils import remove_objects
from .base_generator import BaseGenerator


ROAD_INTERSECTION_GENERATOR_ID = "road_intersection"
ROAD_INTERSECTION_ROOT_NAME = "SM_RoadIntersection_Root"

_COMPONENT_NAMES = {
    ROAD_SURFACE_ROLE: "SM_RoadIntersection_00_RoadSurface",
    SIDEWALKS_ROLE: "SM_RoadIntersection_10_Sidewalks",
    CURBS_ROLE: "SM_RoadIntersection_20_Curbs",
    ROAD_MARKINGS_ROLE: "SM_RoadIntersection_90_RoadMarkings",
}


class _IntersectionMeshBuilder:
    """Combine detached symmetric buffers without Blender operators."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def add(self, geometry):
        offset = len(self.vertices)
        self.vertices.extend(geometry.vertices)
        self.faces.extend(
            tuple(offset + int(index) for index in face) for face in geometry.faces
        )


class RoadIntersectionGenerator(BaseGenerator):
    """Generate one centered connector-stable four-way road crossing."""

    generator_id = ROAD_INTERSECTION_GENERATOR_ID
    native_lod_indices = frozenset({1, 2, 3})

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._active_lod_index = 0
        self._target_collection_override = None

    def validate(self, context):
        parameters = super().validate(context)
        if not isinstance(parameters, RoadIntersectionParameters):
            raise TypeError(
                "Road-intersection validation returned an incompatible snapshot."
            )
        return parameters

    def get_manifest_parameters(self, snapshot, root):
        values = super().get_manifest_parameters(snapshot, root)
        values.update(
            {
                "profile_id": str(root["blender_tool_road_profile_id"]),
                "intersection_type": str(root["blender_tool_road_intersection_type"]),
                "connector_distance_m": (
                    ROAD_CONTRACT.intersection_connector_distance_m
                ),
                "corner_radius_m": ROAD_CONTRACT.intersection_corner_radius_m,
                "marking_exclusion_half_extent_m": (
                    ROAD_CONTRACT.intersection_marking_exclusion_half_extent_m
                ),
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
            raise RuntimeError(
                "Road-intersection LOD0 has invalid stored parameters."
            ) from exc
        parameters = RoadIntersectionParameters(
            **{
                name: stored.get(name, ROAD_INTERSECTION_PARAMETER_SPECS[name].default)
                for name in ROAD_INTERSECTION_PARAMETER_NAMES
            }
        )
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
        root = bpy.data.objects.new(ROAD_INTERSECTION_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "CIRCLE"
        root.empty_display_size = 0.75
        root["blender_tool_asset_type"] = ROAD_INTERSECTION_GENERATOR_ID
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
                raise RuntimeError(
                    f"Road-intersection mesh '{name}' contained invalid data."
                )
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

    def _add_fourfold(self, builder, canonical):
        for turn in range(4):
            builder.add(rotate_geometry(canonical, turn))

    def build_asset(self, context):
        parameters = self._active_parameters
        if not isinstance(parameters, RoadIntersectionParameters):
            raise RuntimeError("Road-intersection parameters were not validated.")
        collection = self._target_collection_override or self.get_target_collection(context)
        root = None
        created = []
        try:
            root = self._create_root(collection)
            created.append(root)
            road_segments = intersection_road_arm_segments(self._active_lod_index)
            corner_segments = intersection_corner_segments(self._active_lod_index)

            builder = _IntersectionMeshBuilder()
            builder.add(
                plus_prism_geometry(
                    road_segments,
                    corner_segments=corner_segments,
                )
            )
            created.append(
                self._create_component(
                    ROAD_SURFACE_ROLE,
                    ASPHALT_MATERIAL_ROLE,
                    builder,
                    collection,
                    root,
                )
            )

            if parameters.sidewalks:
                curb_width = ROAD_CONTRACT.curb_width_m if parameters.curbs else 0.0
                builder = _IntersectionMeshBuilder()
                self._add_fourfold(
                    builder,
                    corner_band_geometry(
                        curb_width,
                        curb_width + ROAD_CONTRACT.sidewalk_width_m,
                        0.0,
                        parameters.profile_options.sidewalk_top_z_m,
                        segment_count=corner_segments,
                    ),
                )
                created.append(
                    self._create_component(
                        SIDEWALKS_ROLE,
                        CONCRETE_MATERIAL_ROLE,
                        builder,
                        collection,
                        root,
                    )
                )
                if parameters.curbs:
                    builder = _IntersectionMeshBuilder()
                    self._add_fourfold(
                        builder,
                        corner_band_geometry(
                            0.0,
                            ROAD_CONTRACT.curb_width_m,
                            0.0,
                            ROAD_CONTRACT.roadway_height_m
                            + ROAD_CONTRACT.curb_height_m,
                            segment_count=corner_segments,
                        ),
                    )
                    created.append(
                        self._create_component(
                            CURBS_ROLE,
                            CONCRETE_MATERIAL_ROLE,
                            builder,
                            collection,
                            root,
                        )
                    )

            if parameters.road_markings:
                builder = _IntersectionMeshBuilder()
                distance = ROAD_CONTRACT.intersection_connector_distance_m
                half_width = ROAD_CONTRACT.marking_width_m * 0.5
                bottom = (
                    ROAD_CONTRACT.roadway_height_m
                    + ROAD_CONTRACT.marking_surface_offset_m
                )
                top = bottom + ROAD_CONTRACT.marking_thickness_m
                inward_phase = reverse_marking_phase(parameters.marking_phase_m)
                for start, end in bounded_marking_intervals(
                    ROAD_CONTRACT.intersection_marking_path_length_m,
                    self._active_lod_index,
                    inward_phase,
                ):
                    canonical = rectangle_prism_geometry(
                        -half_width,
                        half_width,
                        distance - end,
                        distance - start,
                        bottom,
                        top,
                    )
                    self._add_fourfold(builder, canonical)
                if builder.faces:
                    created.append(
                        self._create_component(
                            ROAD_MARKINGS_ROLE,
                            ROAD_MARKING_MATERIAL_ROLE,
                            builder,
                            collection,
                            root,
                        )
                    )

            connections = intersection_connection_records(parameters.profile_options)
            root["blender_tool_road_contract_version"] = 1
            root["blender_tool_road_profile_id"] = parameters.profile_options.identifier
            root["blender_tool_road_intersection_type"] = INTERSECTION_TYPE
            root["blender_tool_road_connector_distance_m"] = (
                ROAD_CONTRACT.intersection_connector_distance_m
            )
            root["blender_tool_road_corner_radius_m"] = (
                ROAD_CONTRACT.intersection_corner_radius_m
            )
            root["blender_tool_road_marking_exclusion_half_extent_m"] = (
                ROAD_CONTRACT.intersection_marking_exclusion_half_extent_m
            )
            root["blender_tool_road_module_grid_m"] = ROAD_CONTRACT.module_grid_m
            root["blender_tool_road_connections"] = json.dumps(
                [connection.as_dict() for connection in connections],
                sort_keys=True,
                separators=(",", ":"),
            )
            root["blender_tool_road_markings"] = parameters.road_markings
            root["blender_tool_road_marking_phase_m"] = parameters.marking_phase_m
            root["blender_tool_road_marking_inward_phase_m"] = reverse_marking_phase(
                parameters.marking_phase_m
            )
            root["blender_tool_road_sidewalks"] = parameters.sidewalks
            root["blender_tool_road_curbs"] = parameters.curbs
            root["blender_tool_road_intersection_corner_segments"] = corner_segments
            root["blender_tool_road_intersection_arm_segments"] = road_segments
            root["blender_tool_road_symmetry_order"] = (
                ROAD_CONTRACT.intersection_symmetry_order
            )
            root["blender_tool_part_count"] = len(created) - 1
            root["blender_tool_lod_level"] = int(self._active_lod_index)
            self.assign_materials(context, created, self.get_style_settings(context))
            return root
        except Exception:
            remove_objects(created)
            raise


def road_intersection_collision(prepared):
    """Return the stable profile-aware 9/21-body convex UCX decomposition."""
    try:
        stored = json.loads(prepared.source_root.get(PARAMETER_VALUES_PROPERTY, "{}"))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "Road-intersection source has invalid collision parameters."
        ) from exc
    parameters = RoadIntersectionParameters(
        **{
            name: stored.get(name, ROAD_INTERSECTION_PARAMETER_SPECS[name].default)
            for name in ROAD_INTERSECTION_PARAMETER_NAMES
        }
    )
    definitions = []
    for record in intersection_collision_records(parameters.profile_options):
        geometry = (
            centered_square_prism_geometry(
                ROAD_CONTRACT.roadway_width_m * 0.5,
                record["z_min_m"],
                record["z_max_m"],
            )
            if record["label"] == "ROAD_CENTER"
            else extrude_polygon(
                record["points_xy"],
                record["z_min_m"],
                record["z_max_m"],
            )
        )
        definitions.append(((geometry.vertices, geometry.faces), record["label"]))
    return tuple(definitions)
