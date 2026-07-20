"""Productive canonical 90-degree modular-road curve generator."""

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
from ..properties.road_curve_properties import (
    ROAD_CURVE_PARAMETER_NAMES,
    ROAD_CURVE_PARAMETER_SPECS,
    RoadCurveParameters,
)
from ..roads.arc_geometry import arc_strip_geometry
from ..roads.contract import (
    CURB_LEFT_ROLE,
    CURB_RIGHT_ROLE,
    ROAD_CONTRACT,
    ROAD_MARKING_MATERIAL_ROLE,
    ROAD_MARKINGS_ROLE,
    ROAD_SURFACE_ROLE,
    SIDEWALK_LEFT_ROLE,
    SIDEWALK_RIGHT_ROLE,
    curve_connection_records,
    curve_segments,
    marking_intervals,
    profile_bands,
)
from ..roads.curve_contract import curve_collision_records
from ..utils.collection_utils import remove_objects
from .base_generator import BaseGenerator


ROAD_CURVE_GENERATOR_ID = "road_curve"
ROAD_CURVE_ROOT_NAME = "SM_RoadCurve_Root"

_COMPONENT_NAMES = {
    ROAD_SURFACE_ROLE: "SM_RoadCurve_00_RoadSurface",
    SIDEWALK_LEFT_ROLE: "SM_RoadCurve_10_SidewalkLeft",
    SIDEWALK_RIGHT_ROLE: "SM_RoadCurve_11_SidewalkRight",
    CURB_LEFT_ROLE: "SM_RoadCurve_20_CurbLeft",
    CURB_RIGHT_ROLE: "SM_RoadCurve_21_CurbRight",
    ROAD_MARKINGS_ROLE: "SM_RoadCurve_90_RoadMarkings",
}


class _CurveMeshBuilder:
    """Combine detached analytic buffers without Blender operators."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def add(self, geometry):
        offset = len(self.vertices)
        self.vertices.extend(geometry.vertices)
        self.faces.extend(
            tuple(offset + int(index) for index in face)
            for face in geometry.faces
        )


class RoadCurveGenerator(BaseGenerator):
    """Generate one connector-stable analytic right-hand road curve."""

    generator_id = ROAD_CURVE_GENERATOR_ID
    native_lod_indices = frozenset({1, 2, 3})

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._active_lod_index = 0
        self._target_collection_override = None

    def validate(self, context):
        parameters = super().validate(context)
        if not isinstance(parameters, RoadCurveParameters):
            raise TypeError("Road-curve validation returned an incompatible snapshot.")
        return parameters

    def get_manifest_parameters(self, snapshot, root):
        values = super().get_manifest_parameters(snapshot, root)
        values.update(
            {
                "profile_id": str(root["blender_tool_road_profile_id"]),
                "curve_angle_degrees": ROAD_CONTRACT.curve_angle_degrees,
                "curve_centerline_radius_m": ROAD_CONTRACT.curve_centerline_radius_m,
                "curve_arc_length_m": ROAD_CONTRACT.curve_arc_length_m,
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
            raise RuntimeError("Road-curve LOD0 has invalid stored parameters.") from exc
        parameters = RoadCurveParameters(
            **{
                name: stored.get(name, ROAD_CURVE_PARAMETER_SPECS[name].default)
                for name in ROAD_CURVE_PARAMETER_NAMES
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
        root = bpy.data.objects.new(ROAD_CURVE_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "ARROWS"
        root.empty_display_size = 0.50
        root["blender_tool_asset_type"] = ROAD_CURVE_GENERATOR_ID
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
                raise RuntimeError(f"Road-curve mesh '{name}' contained invalid data.")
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
        if not isinstance(parameters, RoadCurveParameters):
            raise RuntimeError("Road-curve parameters were not validated.")
        collection = self._target_collection_override or self.get_target_collection(context)
        root = None
        created = []
        try:
            root = self._create_root(collection)
            created.append(root)
            segments = curve_segments(self._active_lod_index)
            for band in profile_bands(parameters.profile_options):
                builder = _CurveMeshBuilder()
                builder.add(
                    arc_strip_geometry(
                        band.lateral_min_m,
                        band.lateral_max_m,
                        band.z_min_m,
                        band.z_max_m,
                        segment_count=segments,
                    )
                )
                created.append(
                    self._create_component(
                        band.role,
                        band.material_role,
                        builder,
                        collection,
                        root,
                    )
                )

            if parameters.road_markings:
                builder = _CurveMeshBuilder()
                half_width = ROAD_CONTRACT.marking_width_m * 0.5
                bottom = (
                    ROAD_CONTRACT.roadway_height_m
                    + ROAD_CONTRACT.marking_surface_offset_m
                )
                top = bottom + ROAD_CONTRACT.marking_thickness_m
                for start, end in marking_intervals(
                    ROAD_CONTRACT.curve_arc_length_m,
                    self._active_lod_index,
                    parameters.marking_phase_m,
                ):
                    builder.add(
                        arc_strip_geometry(
                            -half_width,
                            half_width,
                            bottom,
                            top,
                            segment_count=segments,
                            start_distance_m=start,
                            end_distance_m=end,
                        )
                    )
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

            connections = curve_connection_records(parameters.profile_options)
            root["blender_tool_road_contract_version"] = 1
            root["blender_tool_road_profile_id"] = parameters.profile_options.identifier
            root["blender_tool_road_curve_angle_degrees"] = ROAD_CONTRACT.curve_angle_degrees
            root["blender_tool_road_curve_radius_m"] = ROAD_CONTRACT.curve_centerline_radius_m
            root["blender_tool_road_arc_length_m"] = ROAD_CONTRACT.curve_arc_length_m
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
            root["blender_tool_road_curve_segments"] = segments
            root["blender_tool_part_count"] = len(created) - 1
            root["blender_tool_lod_level"] = int(self._active_lod_index)
            self.assign_materials(context, created, self.get_style_settings(context))
            return root
        except Exception:
            remove_objects(created)
            raise


def road_curve_collision(prepared):
    """Return controlled closed convex prisms following the shared curve."""
    try:
        stored = json.loads(prepared.source_root.get(PARAMETER_VALUES_PROPERTY, "{}"))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("Road-curve source has invalid collision parameters.") from exc
    parameters = RoadCurveParameters(
        **{
            name: stored.get(name, ROAD_CURVE_PARAMETER_SPECS[name].default)
            for name in ROAD_CURVE_PARAMETER_NAMES
        }
    )
    definitions = []
    for record in curve_collision_records(parameters.profile_options):
        band = record["band"]
        geometry = arc_strip_geometry(
            band.lateral_min_m,
            band.lateral_max_m,
            band.z_min_m,
            band.z_max_m,
            segment_count=ROAD_CONTRACT.curve_collision_segments,
            start_distance_m=record["start_distance_m"],
            end_distance_m=record["end_distance_m"],
        )
        definitions.append(((geometry.vertices, geometry.faces), record["label"]))
    return tuple(definitions)
