"""Procedural radial public trash can for BlenderTool 0.13."""

from dataclasses import dataclass
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from ..export.collision_generation import component_bounds, cylinder_geometry
from ..materials.material_roles import MaterialRole, set_material_role
from ..properties.public_trash_can_properties import (
    FLARED_OPEN_TOP_VARIANT,
    PublicTrashCanParameters,
    get_public_trash_can_parameters,
)
from ..utils.collection_utils import remove_objects
from .base_generator import BaseGenerator


PUBLIC_TRASH_CAN_GENERATOR_ID = "public_trash_can"
PUBLIC_TRASH_CAN_ROOT_NAME = "SM_PublicTrashCan_Root"
PUBLIC_TRASH_CAN_BEVEL_NAME = "PublicTrashCan_EdgeSoftening"


@dataclass(frozen=True)
class ResolvedPublicTrashCanStyle:
    """Geometry decisions derived only from shared numeric style values."""

    detail_tier: int
    slat_count: int
    slat_width: float
    slat_depth: float
    ring_segments: int
    liner_segments: int
    include_liner_rim: bool
    flare_angle_degrees: float
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


def _even_count(value, minimum=12, maximum=56):
    resolved = max(minimum, min(maximum, int(round(value))))
    return resolved if resolved % 2 == 0 else resolved + 1


def resolve_public_trash_can_style(style, parameters):
    """Resolve radial density and finish without reading a preset identifier."""
    if not isinstance(parameters, PublicTrashCanParameters):
        raise TypeError("parameters must be a PublicTrashCanParameters snapshot.")
    if style.detail_level < 0.50:
        detail_tier = 0
        count_scale = 0.75
        width_scale = 1.15
        depth_scale = 1.12
        flare_scale = 0.78
        ring_segments = 16
    elif style.detail_level < 0.80:
        detail_tier = 1
        count_scale = 1.0
        width_scale = 1.0
        depth_scale = 1.0
        flare_scale = 1.0
        ring_segments = 24
    else:
        detail_tier = 2
        count_scale = 1.19
        width_scale = 0.86
        depth_scale = 0.90
        flare_scale = 1.06
        ring_segments = 32

    slat_width = parameters.slat_width * width_scale
    slat_depth = parameters.slat_depth * depth_scale
    slat_radius = parameters.body_diameter * 0.5 - slat_depth * 0.5
    upper_span = parameters.flared_height + 0.012
    available_radial_growth = (
        parameters.upper_outer_diameter * 0.5
        - 0.004
        - slat_depth * 0.5
        - slat_radius
    )
    maximum_flare = math.degrees(
        math.atan(max(0.0, available_radial_growth) / upper_span)
    )
    flare_angle = min(parameters.flare_angle * flare_scale, maximum_flare)

    bevel_width = min(
        style.bevel_width * parameters.total_height * 0.07,
        slat_width * 0.14,
        slat_depth * 0.18,
    )
    return ResolvedPublicTrashCanStyle(
        detail_tier=detail_tier,
        slat_count=_even_count(parameters.slat_count * count_scale),
        slat_width=slat_width,
        slat_depth=slat_depth,
        ring_segments=ring_segments,
        liner_segments=ring_segments,
        include_liner_rim=(
            parameters.inner_liner
            and style.detail_level >= 0.50
            and style.geometry_smoothness >= 0.55
        ),
        flare_angle_degrees=flare_angle,
        bevel_width=max(0.0, bevel_width),
        bevel_segments=(
            2
            if style.detail_level >= 0.80 and style.geometry_smoothness >= 0.75
            else 1
        ),
        bevel_profile=0.36 + (1.0 - style.edge_sharpness) * 0.24,
    )


class _TrashCanMeshBuilder:
    """Deterministic builder for radial closed solids and hollow vessels."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def _append(self, vertices, faces):
        offset = len(self.vertices)
        self.vertices.extend(tuple(float(value) for value in vertex) for vertex in vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)

    @staticmethod
    def _ring(radius, z_value, segments):
        return tuple(
            (
                math.cos(math.tau * index / segments) * radius,
                math.sin(math.tau * index / segments) * radius,
                z_value,
            )
            for index in range(segments)
        )

    def add_box(self, center, size, rotation=None):
        half_x, half_y, half_z = (float(value) * 0.5 for value in size)
        vertices = (
            (-half_x, -half_y, -half_z),
            (half_x, -half_y, -half_z),
            (half_x, half_y, -half_z),
            (-half_x, half_y, -half_z),
            (-half_x, -half_y, half_z),
            (half_x, -half_y, half_z),
            (half_x, half_y, half_z),
            (-half_x, half_y, half_z),
        )
        transform = Matrix.Translation(Vector(center))
        if rotation is not None:
            transform @= rotation
        transformed = tuple(tuple(transform @ Vector(vertex)) for vertex in vertices)
        faces = (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        )
        self._append(transformed, faces)

    def add_radial_segment(
        self,
        angle,
        start_radius,
        start_z,
        end_radius,
        end_z,
        width,
        depth,
    ):
        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        tangential = Vector((-math.sin(angle), math.cos(angle), 0.0))
        start = radial * start_radius + Vector((0.0, 0.0, start_z))
        end = radial * end_radius + Vector((0.0, 0.0, end_z))
        direction = end - start
        length = direction.length
        if length <= 1e-8:
            raise ValueError("A radial slat segment needs non-zero length.")
        direction.normalize()
        profile_normal = tangential.cross(direction).normalized()
        center = (start + end) * 0.5
        half_width = width * 0.5
        half_depth = depth * 0.5
        half_length = length * 0.5
        vertices = []
        for along in (-1.0, 1.0):
            for normal in (-1.0, 1.0):
                for side in (-1.0, 1.0):
                    vertices.append(
                        tuple(
                            center
                            + direction * (along * half_length)
                            + profile_normal * (normal * half_depth)
                            + tangential * (side * half_width)
                        )
                    )
        faces = (
            (0, 1, 3, 2),
            (4, 6, 7, 5),
            (0, 4, 5, 1),
            (2, 3, 7, 6),
            (0, 2, 6, 4),
            (1, 5, 7, 3),
        )
        self._append(vertices, faces)

    def add_cylinder(self, radius, z_bottom, z_top, segments):
        if radius <= 0.0 or z_top <= z_bottom:
            raise ValueError("Cylinder dimensions must be positive.")
        vertices = self._ring(radius, z_bottom, segments) + self._ring(
            radius, z_top, segments
        )
        faces = [tuple(reversed(range(segments)))]
        faces.append(tuple(segments + index for index in range(segments)))
        for index in range(segments):
            following = (index + 1) % segments
            faces.append((index, following, segments + following, segments + index))
        self._append(vertices, faces)

    def add_annular_prism(
        self,
        inner_radius,
        outer_radius,
        z_bottom,
        z_top,
        segments,
    ):
        if not 0.0 < inner_radius < outer_radius:
            raise ValueError("Annular radii must be positive and ordered.")
        if z_top <= z_bottom:
            raise ValueError("Annular prism height must be positive.")
        outer_bottom = self._ring(outer_radius, z_bottom, segments)
        outer_top = self._ring(outer_radius, z_top, segments)
        inner_bottom = self._ring(inner_radius, z_bottom, segments)
        inner_top = self._ring(inner_radius, z_top, segments)
        vertices = outer_bottom + outer_top + inner_bottom + inner_top
        faces = []
        for index in range(segments):
            following = (index + 1) % segments
            ob_i, ob_j = index, following
            ot_i, ot_j = segments + index, segments + following
            ib_i, ib_j = segments * 2 + index, segments * 2 + following
            it_i, it_j = segments * 3 + index, segments * 3 + following
            faces.extend(
                (
                    (ob_i, ob_j, ot_j, ot_i),
                    (ib_i, it_i, it_j, ib_j),
                    (ot_i, ot_j, it_j, it_i),
                    (ob_i, ib_i, ib_j, ob_j),
                )
            )
        self._append(vertices, faces)

    def add_hollow_vessel(
        self,
        inner_radius,
        outer_radius,
        z_bottom,
        z_top,
        wall_thickness,
        segments,
    ):
        if not 0.0 < inner_radius < outer_radius:
            raise ValueError("Vessel radii must be positive and ordered.")
        inner_bottom_z = z_bottom + wall_thickness
        if inner_bottom_z >= z_top:
            raise ValueError("Vessel bottom thickness would invert the cavity.")
        outer_bottom = self._ring(outer_radius, z_bottom, segments)
        outer_top = self._ring(outer_radius, z_top, segments)
        inner_bottom = self._ring(inner_radius, inner_bottom_z, segments)
        inner_top = self._ring(inner_radius, z_top, segments)
        vertices = outer_bottom + outer_top + inner_bottom + inner_top
        faces = [tuple(reversed(range(segments)))]
        faces.append(tuple(segments * 2 + index for index in range(segments)))
        for index in range(segments):
            following = (index + 1) % segments
            ob_i, ob_j = index, following
            ot_i, ot_j = segments + index, segments + following
            ib_i, ib_j = segments * 2 + index, segments * 2 + following
            it_i, it_j = segments * 3 + index, segments * 3 + following
            faces.extend(
                (
                    (ob_i, ob_j, ot_j, ot_i),
                    (ib_i, it_i, it_j, ib_j),
                    (ot_i, ot_j, it_j, it_i),
                )
            )
        self._append(vertices, faces)


class PublicTrashCanGenerator(BaseGenerator):
    """Build the Flared Open Top public trash can through the common lifecycle."""

    generator_id = PUBLIC_TRASH_CAN_GENERATOR_ID

    def validate(self, context):
        parameters = super().validate(context)
        if not isinstance(parameters, PublicTrashCanParameters):
            raise TypeError("Trash-can validation returned an incompatible snapshot.")
        variant = (
            self._active_variant
            or self._requested_variant
            or self.asset_definition().default_variant
        )
        return parameters.validate_for_variant(variant)

    def get_manifest_parameters(self, snapshot, root):
        """Report effective style-resolved radial values alongside user inputs."""
        values = super().get_manifest_parameters(snapshot, root)
        values.update(
            {
                "requested_slat_count": int(snapshot.slat_count),
                "slat_count": int(root["blender_tool_effective_slat_count"]),
                "requested_slat_width": float(snapshot.slat_width),
                "slat_width": float(root["blender_tool_effective_slat_width"]),
                "requested_flare_angle": float(snapshot.flare_angle),
                "flare_angle": float(root["blender_tool_effective_flare_angle"]),
                "maximum_outer_diameter": float(snapshot.upper_outer_diameter),
                "straight_body_height": float(root["blender_tool_straight_body_height"]),
                "inner_liner": bool(root["blender_tool_inner_liner_enabled"]),
            }
        )
        return values

    def _create_root(self, collection):
        root = bpy.data.objects.new(PUBLIC_TRASH_CAN_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.16
        root["blender_tool_asset_type"] = PUBLIC_TRASH_CAN_GENERATOR_ID
        root["blender_tool_units"] = "meters"
        self.tag_generated_object(root)
        return root

    def _create_mesh_object(
        self,
        name,
        component_role,
        builder,
        collection,
        root,
        material_role,
    ):
        if not builder.vertices or not builder.faces:
            raise ValueError(f"Mesh '{name}' has no geometry.")
        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        obj = None
        try:
            mesh.from_pydata(builder.vertices, (), builder.faces)
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(mesh)
            finally:
                bm.free()
            if mesh.validate(clean_customdata=False):
                raise RuntimeError(f"Mesh validation changed invalid data in '{name}'.")
            mesh.update(calc_edges=True)
            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = root
            set_material_role(obj, material_role)
            self.tag_generated_object(obj, component_role=component_role)
            return obj
        except Exception:
            if obj is not None:
                bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
            raise

    @staticmethod
    def _add_bevel(obj, resolved, width_factor=1.0):
        width = resolved.bevel_width * width_factor
        if width <= 0.0:
            return None
        modifier = obj.modifiers.new(PUBLIC_TRASH_CAN_BEVEL_NAME, "BEVEL")
        modifier.width = width
        modifier.segments = resolved.bevel_segments
        modifier.profile = resolved.bevel_profile
        modifier.limit_method = "ANGLE"
        return modifier

    def _add_component(
        self,
        created_objects,
        collection,
        root,
        name,
        role,
        builder,
        material_role,
        resolved,
        bevel_factor,
    ):
        component = self._create_mesh_object(
            name,
            role,
            builder,
            collection,
            root,
            material_role,
        )
        created_objects.append(component)
        if bevel_factor > 0.0:
            self._add_bevel(component, resolved, bevel_factor)
        return component

    def build_asset(self, context):
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)
        parameters = self._active_parameters or get_public_trash_can_parameters(context)
        parameters.validate_for_variant(self._active_variant)
        resolved = resolve_public_trash_can_style(style, parameters)

        body_radius = parameters.body_diameter * 0.5
        body_slat_radius = body_radius - resolved.slat_depth * 0.5
        top_ring_bottom = parameters.total_height - parameters.top_ring_thickness
        transition_z = top_ring_bottom - parameters.flared_height
        body_bottom_z = parameters.base_height * 0.68
        body_top_z = transition_z + 0.018
        upper_start_z = transition_z - 0.006
        upper_end_z = top_ring_bottom + 0.006
        upper_span = upper_end_z - upper_start_z
        flare_angle = math.radians(resolved.flare_angle_degrees)
        upper_slat_radius = body_slat_radius + math.tan(flare_angle) * upper_span
        ring_band_height = min(0.052, parameters.top_ring_thickness * 0.92)

        created_objects = []
        try:
            root = self._create_root(collection)
            created_objects.append(root)

            body_builder = _TrashCanMeshBuilder()
            upper_builder = _TrashCanMeshBuilder()
            for index in range(resolved.slat_count):
                angle = math.tau * index / resolved.slat_count
                rotation = Matrix.Rotation(angle, 4, "Z")
                body_builder.add_box(
                    (
                        math.cos(angle) * body_slat_radius,
                        math.sin(angle) * body_slat_radius,
                        (body_bottom_z + body_top_z) * 0.5,
                    ),
                    (
                        resolved.slat_depth,
                        resolved.slat_width,
                        body_top_z - body_bottom_z,
                    ),
                    rotation,
                )
                upper_builder.add_radial_segment(
                    angle,
                    body_slat_radius,
                    upper_start_z,
                    upper_slat_radius,
                    upper_end_z,
                    resolved.slat_width * 0.92,
                    resolved.slat_depth * 0.92,
                )

            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_BodySlats",
                "BODY_SLATS",
                body_builder,
                MaterialRole.PAINTED_METAL,
                resolved,
                0.82,
            )
            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_UpperFlaredSlats",
                "UPPER_FLARED_SLATS",
                upper_builder,
                MaterialRole.PAINTED_METAL,
                resolved,
                0.72,
            )

            base_builder = _TrashCanMeshBuilder()
            base_builder.add_cylinder(
                body_radius + 0.018,
                0.0,
                parameters.base_height * 0.45,
                resolved.ring_segments,
            )
            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_Base",
                "BASE",
                base_builder,
                MaterialRole.METAL_DECORATIVE,
                resolved,
                1.0,
            )

            bottom_ring_builder = _TrashCanMeshBuilder()
            bottom_outer_radius = body_radius + 0.012
            bottom_ring_builder.add_annular_prism(
                bottom_outer_radius - parameters.base_ring_thickness,
                bottom_outer_radius,
                parameters.base_height * 0.30,
                parameters.base_height,
                resolved.ring_segments,
            )
            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_BottomRing",
                "BOTTOM_RING",
                bottom_ring_builder,
                MaterialRole.METAL_DECORATIVE,
                resolved,
                1.0,
            )

            upper_body_ring_builder = _TrashCanMeshBuilder()
            upper_body_outer = body_radius + 0.012
            upper_body_ring_builder.add_annular_prism(
                upper_body_outer - parameters.base_ring_thickness,
                upper_body_outer,
                transition_z - ring_band_height * 0.5,
                transition_z + ring_band_height * 0.5,
                resolved.ring_segments,
            )
            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_UpperBodyRing",
                "UPPER_BODY_RING",
                upper_body_ring_builder,
                MaterialRole.METAL_DECORATIVE,
                resolved,
                0.92,
            )

            top_ring_builder = _TrashCanMeshBuilder()
            top_ring_builder.add_annular_prism(
                parameters.opening_diameter * 0.5,
                parameters.upper_outer_diameter * 0.5,
                top_ring_bottom,
                parameters.total_height,
                resolved.ring_segments,
            )
            self._add_component(
                created_objects,
                collection,
                root,
                "SM_PublicTrashCan_TopRing",
                "TOP_RING",
                top_ring_builder,
                MaterialRole.METAL_DECORATIVE,
                resolved,
                1.05,
            )

            liner_generated = False
            liner_rim_generated = False
            if parameters.inner_liner:
                liner_top = top_ring_bottom - 0.027
                liner_bottom = liner_top - parameters.liner_depth
                liner_inner_radius = parameters.opening_diameter * 0.5
                liner_outer_radius = liner_inner_radius + parameters.liner_wall_thickness
                liner_builder = _TrashCanMeshBuilder()
                liner_builder.add_hollow_vessel(
                    liner_inner_radius,
                    liner_outer_radius,
                    liner_bottom,
                    liner_top,
                    parameters.liner_wall_thickness,
                    resolved.liner_segments,
                )
                self._add_component(
                    created_objects,
                    collection,
                    root,
                    "SM_PublicTrashCan_InnerLiner",
                    "INNER_LINER",
                    liner_builder,
                    MaterialRole.METAL_PRIMARY,
                    resolved,
                    0.28,
                )
                liner_generated = True

                if resolved.include_liner_rim:
                    rim_builder = _TrashCanMeshBuilder()
                    rim_builder.add_annular_prism(
                        liner_inner_radius - 0.004,
                        liner_outer_radius + 0.006,
                        liner_top - 0.010,
                        liner_top + 0.012,
                        resolved.liner_segments,
                    )
                    self._add_component(
                        created_objects,
                        collection,
                        root,
                        "SM_PublicTrashCan_LinerRim",
                        "LINER_RIM",
                        rim_builder,
                        MaterialRole.METAL_PRIMARY,
                        resolved,
                        0.44,
                    )
                    liner_rim_generated = True

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            root["blender_tool_total_height"] = parameters.total_height
            root["blender_tool_body_diameter"] = parameters.body_diameter
            root["blender_tool_upper_outer_diameter"] = parameters.upper_outer_diameter
            root["blender_tool_opening_diameter"] = parameters.opening_diameter
            root["blender_tool_effective_slat_count"] = resolved.slat_count
            root["blender_tool_effective_slat_width"] = resolved.slat_width
            root["blender_tool_effective_slat_depth"] = resolved.slat_depth
            root["blender_tool_effective_flare_angle"] = resolved.flare_angle_degrees
            root["blender_tool_straight_body_height"] = body_top_z - body_bottom_z
            root["blender_tool_inner_liner_enabled"] = liner_generated
            root["blender_tool_liner_rim_enabled"] = liner_rim_generated
            root["blender_tool_open_top"] = True
            self.assign_materials(context, created_objects, style)
            return root
        except Exception:
            remove_objects(created_objects)
            raise


def public_trash_can_collision(prepared):
    """Return one closed convex faceted cylinder covering the complete asset."""
    minimum, maximum = component_bounds(prepared.components)
    return ((cylinder_geometry(minimum, maximum, sides=12), "BODY"),)
