"""Procedural two-variant park-bench family for BlenderTool 0.12."""

from dataclasses import dataclass, replace
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from ..export.collision_generation import box_geometry, component_bounds
from ..materials.material_roles import MaterialRole, set_material_role
from ..properties.park_bench_properties import (
    BACKLESS_VARIANT,
    BACKREST_HEIGHT,
    ParkBenchParameters,
    PARK_BENCH_PARAMETER_NAMES,
    PARK_BENCH_PARAMETER_SPECS,
    SLATTED_BACK_VARIANT,
    get_park_bench_parameters,
)
from ..utils.collection_utils import remove_objects
from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from .base_generator import BaseGenerator


PARK_BENCH_GENERATOR_ID = "park_bench"
PARK_BENCH_ROOT_NAME = "SM_ParkBench_Root"
PARK_BENCH_BEVEL_NAME = "ParkBench_EdgeSoftening"


@dataclass(frozen=True)
class ResolvedParkBenchStyle:
    """Geometry decisions derived only from shared numeric style values."""

    detail_tier: int
    support_scale: float
    support_inset_factor: float
    include_center_support: bool
    include_armrests: bool
    include_side_scroll: bool
    side_profile_segments: int
    side_curve_steps: int
    armrest_curve_strength: float
    include_fasteners: bool
    fastener_stride: int
    fastener_segments: int
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


@dataclass(frozen=True)
class _SlattedFrameLayout:
    """Shared backrest and side-frame reference geometry."""

    angle: float
    tube_radius: float
    top_slat_center_y: float
    top_slat_center_z: float
    top_support_center_y: float
    top_support_center_z: float


def _cubic_bezier_points(start, control_a, control_b, end, steps):
    """Sample a cubic Bezier including both endpoints."""
    if steps < 1:
        raise ValueError("A Bezier curve needs at least one step.")
    points = tuple(Vector(value) for value in (start, control_a, control_b, end))
    sampled = []
    for index in range(steps + 1):
        factor = index / steps
        inverse = 1.0 - factor
        sampled.append(
            points[0] * (inverse ** 3)
            + points[1] * (3.0 * inverse * inverse * factor)
            + points[2] * (3.0 * inverse * factor * factor)
            + points[3] * (factor ** 3)
        )
    return tuple(sampled)


def _slatted_frame_layout(parameters, dimensions, profile):
    """Keep the inclined wood in front of its parallel metal support."""
    angle = math.radians(parameters.backrest_angle)
    tube_radius = profile * 0.34
    vertical_extent = (
        parameters.slat_width * 0.5 * math.cos(angle)
        + parameters.slat_thickness * 0.5 * math.sin(angle)
    )
    depth_extent = (
        parameters.slat_width * 0.5 * math.sin(angle)
        + parameters.slat_thickness * 0.5 * math.cos(angle)
    )
    support_radial_y = tube_radius * math.cos(angle)
    support_radial_z = tube_radius * math.sin(angle)
    top_support_center_y = dimensions["depth"] * 0.5 - support_radial_y
    top_support_center_z = dimensions["height"] - support_radial_z
    clearance = max(0.004, profile * 0.06)
    return _SlattedFrameLayout(
        angle=angle,
        tube_radius=tube_radius,
        top_slat_center_y=(
            top_support_center_y - support_radial_y - depth_extent - clearance
        ),
        top_slat_center_z=dimensions["height"] - vertical_extent,
        top_support_center_y=top_support_center_y,
        top_support_center_z=top_support_center_z,
    )


def resolve_park_bench_style(style, parameters, lod_index=0):
    """Resolve park-bench geometry without reading a preset identifier."""
    if not isinstance(parameters, ParkBenchParameters):
        raise TypeError("parameters must be a ParkBenchParameters snapshot.")
    if style.detail_level < 0.50:
        detail_tier = 0
    elif style.detail_level < 0.80:
        detail_tier = 1
    else:
        detail_tier = 2

    profile = parameters.support_thickness
    asset_scale = max(parameters.total_width, parameters.seat_depth, 0.5)
    bevel_width = min(
        style.bevel_width * asset_scale * 0.12,
        min(parameters.slat_thickness, profile) * 0.22,
    )
    resolved = ResolvedParkBenchStyle(
        detail_tier=detail_tier,
        support_scale=(
            0.82
            + style.detail_level * 0.24
            + style.proportion_realism * 0.10
            - style.shape_exaggeration * 0.06
        ),
        support_inset_factor=(
            0.105
            + (1.0 - style.proportion_realism) * 0.025
            + style.shape_exaggeration * 0.018
        ),
        include_center_support=(
            parameters.total_width >= 1.50 and style.detail_level >= 0.82
        ),
        include_armrests=(parameters.armrests and style.detail_level >= 0.48),
        include_side_scroll=(
            parameters.armrests
            and style.detail_level >= 0.82
            and style.geometry_smoothness >= 0.78
        ),
        side_profile_segments=(
            12
            if style.polygon_density + style.geometry_smoothness >= 1.55
            else 8
        ),
        side_curve_steps=max(
            4,
            min(
                8,
                round(2 + style.polygon_density * 4 + style.geometry_smoothness * 3),
            ),
        ),
        armrest_curve_strength=(
            0.70
            + style.geometry_smoothness * 0.35
            + style.proportion_realism * 0.08
        ),
        include_fasteners=(parameters.fasteners and style.detail_level >= 0.28),
        fastener_stride=2 if detail_tier == 0 else 1,
        fastener_segments=max(
            6,
            min(
                12,
                round(6 + style.polygon_density * 4 + style.geometry_smoothness * 2),
            ),
        ),
        bevel_width=max(0.0, bevel_width),
        bevel_segments=max(
            1,
            min(
                3,
                round(style.bevel_segments * (0.72 + style.geometry_smoothness * 0.42)),
            ),
        ),
        bevel_profile=0.34 + (1.0 - style.edge_sharpness) * 0.30,
    )
    if isinstance(lod_index, bool) or not isinstance(lod_index, int):
        raise TypeError("lod_index must be an integer.")
    if not 0 <= lod_index <= 3:
        raise ValueError("lod_index must be between LOD0 and LOD3.")
    if lod_index == 0:
        return resolved
    # Native LODs preserve the load-bearing outline and all wood slats while
    # reducing circular profiles, curve sampling, bevel tessellation and small
    # silhouette-irrelevant hardware in generator space.
    return replace(
        resolved,
        include_center_support=(
            resolved.include_center_support and lod_index == 1
        ),
        include_side_scroll=False,
        side_profile_segments=(
            max(6, resolved.side_profile_segments - 2 * lod_index)
            if lod_index < 3
            else max(4, resolved.side_profile_segments - 4)
        ),
        side_curve_steps=(
            max(3, resolved.side_curve_steps - lod_index)
            if lod_index < 3
            else max(2, resolved.side_curve_steps - 3)
        ),
        include_fasteners=resolved.include_fasteners and lod_index == 1,
        fastener_stride=max(2, resolved.fastener_stride),
        fastener_segments=6,
        bevel_segments=resolved.bevel_segments if lod_index == 1 else 1,
        bevel_width=(
            resolved.bevel_width
            if lod_index == 1
            else resolved.bevel_width * 0.72
            if lod_index == 2
            else 0.0
        ),
    )


class _BenchMeshBuilder:
    """Small deterministic builder for closed boxes and capped cylinders."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def _append(self, vertices, faces):
        offset = len(self.vertices)
        self.vertices.extend(tuple(float(value) for value in vertex) for vertex in vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)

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

    def add_segment_box(self, start, end, thickness):
        start_vector = Vector(start)
        end_vector = Vector(end)
        direction = end_vector - start_vector
        length = direction.length
        if length <= 1e-8:
            raise ValueError("A support segment needs non-zero length.")
        rotation = direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.add_box(
            (start_vector + end_vector) * 0.5,
            (thickness, thickness, length),
            rotation,
        )

    def add_cylinder(self, center, radius, depth, segments, axis="Z"):
        rotation = Matrix.Identity(4)
        if axis == "Y":
            rotation = Matrix.Rotation(math.pi * 0.5, 4, "X")
        elif axis != "Z":
            raise ValueError(f"Unsupported cylinder axis: {axis!r}.")
        transform = Matrix.Translation(Vector(center)) @ rotation
        vertices = []
        for z_value in (-depth * 0.5, depth * 0.5):
            for index in range(segments):
                angle = math.tau * index / segments
                local = Vector(
                    (math.cos(angle) * radius, math.sin(angle) * radius, z_value)
                )
                vertices.append(tuple(transform @ local))
        faces = [tuple(reversed(range(segments)))]
        faces.append(tuple(segments + index for index in range(segments)))
        for index in range(segments):
            following = (index + 1) % segments
            faces.append((index, following, segments + following, segments + index))
        self._append(vertices, faces)

    def add_tube_path(self, points, radius, segments):
        """Sweep a capped circular profile through a deterministic 3D path."""
        centers = tuple(Vector(point) for point in points)
        if len(centers) < 2:
            raise ValueError("A tube path needs at least two points.")
        if radius <= 0.0:
            raise ValueError("A tube path needs a positive radius.")
        if segments < 3:
            raise ValueError("A tube profile needs at least three segments.")
        for previous, following in zip(centers, centers[1:]):
            if (following - previous).length <= 1e-8:
                raise ValueError("A tube path cannot contain duplicate points.")

        vertices = []
        for index, center in enumerate(centers):
            if index == 0:
                tangent = centers[1] - center
            elif index == len(centers) - 1:
                tangent = center - centers[index - 1]
            else:
                tangent = centers[index + 1] - centers[index - 1]
            tangent.normalize()
            reference = Vector((1.0, 0.0, 0.0))
            if abs(tangent.dot(reference)) > 0.95:
                reference = Vector((0.0, 1.0, 0.0))
            radial_u = reference - tangent * tangent.dot(reference)
            radial_u.normalize()
            radial_v = tangent.cross(radial_u).normalized()
            for segment in range(segments):
                angle = math.tau * segment / segments
                vertices.append(
                    tuple(
                        center
                        + radial_u * (math.cos(angle) * radius)
                        + radial_v * (math.sin(angle) * radius)
                    )
                )

        faces = [tuple(reversed(range(segments)))]
        for ring in range(len(centers) - 1):
            current = ring * segments
            following = (ring + 1) * segments
            for segment in range(segments):
                next_segment = (segment + 1) % segments
                faces.append(
                    (
                        current + segment,
                        current + next_segment,
                        following + next_segment,
                        following + segment,
                    )
                )
        final_ring = (len(centers) - 1) * segments
        faces.append(tuple(final_ring + index for index in range(segments)))
        self._append(vertices, faces)


class ParkBenchGenerator(BaseGenerator):
    """Build Slatted Back and Backless benches through the common lifecycle."""

    generator_id = PARK_BENCH_GENERATOR_ID
    native_lod_indices = frozenset({1, 2, 3})

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._active_lod_index = 0
        self._target_collection_override = None

    def build_native_lod(self, context, index, source_root, collection):
        """Regenerate a semantic low-detail bench from the stored LOD0 inputs."""
        if not self.supports_native_lod(index):
            return super().build_native_lod(
                context,
                index,
                source_root,
                collection,
            )
        try:
            stored = json.loads(source_root.get(PARAMETER_VALUES_PROPERTY, "{}"))
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("Park-bench LOD0 has invalid stored parameters.") from exc
        values = {}
        for name in PARK_BENCH_PARAMETER_NAMES:
            value = stored.get(name)
            if value is None:
                value = PARK_BENCH_PARAMETER_SPECS[name].default
            values[name] = value
        parameters = ParkBenchParameters(**values)
        variant = source_root.get(ASSET_VARIANT_PROPERTY, SLATTED_BACK_VARIANT)
        parameters.validate_for_variant(variant)

        previous = (
            self._active_parameters,
            self._active_variant,
            self._active_instance_id,
            self._active_lod_index,
            self._target_collection_override,
        )
        self._active_parameters = parameters
        self._active_variant = variant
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

    def validate(self, context):
        parameters = super().validate(context)
        if not isinstance(parameters, ParkBenchParameters):
            raise TypeError("Park-bench validation returned an incompatible snapshot.")
        variant = (
            self._active_variant
            or self._requested_variant
            or self.asset_definition().default_variant
        )
        return parameters.validate_for_variant(variant)

    def get_manifest_parameters(self, snapshot, root):
        """Report effective generated values rather than hidden variant inputs."""
        values = super().get_manifest_parameters(snapshot, root)
        values.update(
            {
                "total_depth": float(root["blender_tool_total_depth"]),
                "total_height": float(root["blender_tool_total_height"]),
                "back_slat_count": int(root["blender_tool_back_slat_count"]),
                "armrests": bool(root["blender_tool_armrests_enabled"]),
                "fasteners": bool(root["blender_tool_fasteners_enabled"]),
            }
        )
        if self._active_variant == BACKLESS_VARIANT:
            values["backrest_angle"] = None
        return values

    def _create_root(self, collection):
        root = bpy.data.objects.new(PARK_BENCH_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.22
        root["blender_tool_asset_type"] = PARK_BENCH_GENERATOR_ID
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
        modifier = obj.modifiers.new(PARK_BENCH_BEVEL_NAME, "BEVEL")
        modifier.width = width
        modifier.segments = resolved.bevel_segments
        modifier.profile = resolved.bevel_profile
        modifier.limit_method = "ANGLE"
        return modifier

    @staticmethod
    def _seat_slat_centers(parameters):
        occupied = (
            parameters.seat_slat_count * parameters.slat_width
            + (parameters.seat_slat_count - 1) * parameters.slat_gap
        )
        first = -occupied * 0.5 + parameters.slat_width * 0.5
        pitch = parameters.slat_width + parameters.slat_gap
        return tuple(first + index * pitch for index in range(parameters.seat_slat_count))

    @staticmethod
    def _support_builder(
        x_value,
        depth,
        total_height,
        parameters,
        profile,
        slatted_back,
    ):
        builder = _BenchMeshBuilder()
        under_seat = parameters.seat_height - parameters.slat_thickness
        leg_height = max(profile * 2.0, under_seat - profile * 0.32)
        front_y = -depth * 0.5 + profile * 0.5
        rear_y = depth * 0.5 - profile * 0.5
        for y_value in (front_y, rear_y):
            builder.add_box(
                (x_value, y_value, leg_height * 0.5),
                (profile, profile, leg_height),
            )
        builder.add_box(
            (x_value, 0.0, under_seat - profile * 0.48),
            (profile, max(profile, depth - profile * 0.70), profile),
        )
        if slatted_back:
            post_start = (
                x_value,
                parameters.seat_depth * 0.5 - profile * 0.35,
                under_seat - profile * 0.10,
            )
            post_end = (
                x_value,
                depth * 0.5 - profile * 0.55,
                total_height - parameters.slat_width * 0.52,
            )
            builder.add_segment_box(post_start, post_end, profile * 0.82)
        return builder

    @staticmethod
    def _slatted_side_frame_builder(
        x_value,
        depth,
        parameters,
        profile,
        layout,
        resolved,
    ):
        """Build one continuous-looking cast-metal side for Slatted Back."""
        builder = _BenchMeshBuilder()
        radius = layout.tube_radius
        curve_steps = resolved.side_curve_steps
        profile_segments = resolved.side_profile_segments
        under_seat = parameters.seat_height - parameters.slat_thickness
        front_y = -depth * 0.5 + radius
        rear_y = depth * 0.5 - radius

        transition_z = parameters.seat_height + profile * 0.38
        transition_y = layout.top_support_center_y + (
            transition_z - layout.top_support_center_z
        ) * math.tan(layout.angle)
        arm_z = parameters.seat_height + 0.17
        arm_y = layout.top_support_center_y + (
            arm_z - layout.top_support_center_z
        ) * math.tan(layout.angle)

        back_lower = _cubic_bezier_points(
            (x_value, rear_y, radius * 1.2),
            (x_value, rear_y, under_seat * 0.45),
            (
                x_value,
                transition_y - math.tan(layout.angle) * profile,
                transition_z - profile,
            ),
            (x_value, transition_y, transition_z),
            curve_steps,
        )
        back_path = (Vector((x_value, rear_y, 0.0)),) + tuple(back_lower) + (
            Vector((x_value, arm_y, arm_z)),
            Vector(
                (
                    x_value,
                    layout.top_support_center_y,
                    layout.top_support_center_z,
                )
            ),
        )
        builder.add_tube_path(back_path, radius, profile_segments)

        brace_z = under_seat - profile * 0.42
        brace_center_z = brace_z - profile * 0.22
        brace_path = _cubic_bezier_points(
            (x_value, front_y, brace_z),
            (x_value, -depth * 0.18, brace_center_z),
            (x_value, depth * 0.16, brace_center_z),
            (x_value, rear_y - profile * 0.12, brace_z),
            curve_steps,
        )
        builder.add_tube_path(
            brace_path,
            radius * 0.88,
            profile_segments,
        )

        arm_points = ()
        if resolved.include_armrests:
            arm_front = Vector(
                (x_value, front_y + radius * 0.12, parameters.seat_height + 0.115)
            )
            front_leg = _cubic_bezier_points(
                (x_value, front_y, radius * 1.2),
                (x_value, front_y, parameters.seat_height * 0.34),
                (x_value, arm_front.y, arm_front.z - profile * 0.85),
                arm_front,
                curve_steps,
            )
            crown_z = parameters.seat_height + 0.195 * resolved.armrest_curve_strength
            arm_points = _cubic_bezier_points(
                arm_front,
                (x_value, arm_front.y, arm_front.z + profile * 1.15),
                (x_value, arm_y - depth * 0.24, crown_z),
                (x_value, arm_y, arm_z),
                curve_steps + 1,
            )
            front_and_arm = (
                Vector((x_value, front_y, 0.0)),
                *front_leg,
                *arm_points[1:],
            )
            builder.add_tube_path(front_and_arm, radius, profile_segments)
        else:
            front_leg = _cubic_bezier_points(
                (x_value, front_y, radius * 1.2),
                (x_value, front_y, under_seat * 0.34),
                (x_value, front_y + radius * 0.08, under_seat * 0.72),
                (x_value, front_y + radius * 0.08, under_seat + profile * 0.08),
                curve_steps,
            )
            builder.add_tube_path(
                (Vector((x_value, front_y, 0.0)), *front_leg),
                radius,
                profile_segments,
            )

        if resolved.include_side_scroll:
            front_attach = Vector(brace_path[max(1, len(brace_path) // 4)])
            rear_attach = Vector(
                brace_path[min(len(brace_path) - 2, len(brace_path) * 3 // 4)]
            )
            scroll_mid = Vector(
                (
                    x_value,
                    0.0,
                    brace_center_z - profile * 1.28,
                )
            )
            front_scroll = _cubic_bezier_points(
                front_attach,
                (x_value, front_attach.y - profile * 0.72, front_attach.z - profile * 0.38),
                (x_value, -depth * 0.055, scroll_mid.z - profile * 0.10),
                scroll_mid,
                curve_steps,
            )
            rear_scroll = _cubic_bezier_points(
                scroll_mid,
                (x_value, depth * 0.055, scroll_mid.z + profile * 0.10),
                (x_value, rear_attach.y + profile * 0.72, rear_attach.z - profile * 0.38),
                rear_attach,
                curve_steps,
            )
            scroll_path = tuple(front_scroll) + tuple(rear_scroll[1:])
            builder.add_tube_path(
                scroll_path,
                radius * 0.48,
                max(6, profile_segments - 2),
            )
        return builder

    def build_asset(self, context):
        collection = self._target_collection_override or self.get_target_collection(context)
        style = self.get_style_settings(context)
        parameters = self._active_parameters or get_park_bench_parameters(context)
        parameters.validate_for_variant(self._active_variant)
        resolved = resolve_park_bench_style(
            style,
            parameters,
            self._active_lod_index,
        )
        dimensions = parameters.overall_dimensions(self._active_variant)
        slatted_back = self._active_variant == SLATTED_BACK_VARIANT
        profile = parameters.support_thickness * resolved.support_scale
        slatted_layout = (
            _slatted_frame_layout(parameters, dimensions, profile)
            if slatted_back
            else None
        )
        support_x = parameters.total_width * (
            0.5 - resolved.support_inset_factor
        )

        created_objects = []
        try:
            root = self._create_root(collection)
            created_objects.append(root)

            seat_builder = _BenchMeshBuilder()
            seat_centers = self._seat_slat_centers(parameters)
            for y_value in seat_centers:
                seat_builder.add_box(
                    (
                        0.0,
                        y_value,
                        parameters.seat_height - parameters.slat_thickness * 0.5,
                    ),
                    (
                        parameters.total_width,
                        parameters.slat_width,
                        parameters.slat_thickness,
                    ),
                )
            seat = self._create_mesh_object(
                "SM_ParkBench_SeatSlats",
                "SEAT_SLATS",
                seat_builder,
                collection,
                root,
                MaterialRole.WOOD,
            )
            created_objects.append(seat)
            self._add_bevel(seat, resolved, 0.78)

            if slatted_back:
                angle = slatted_layout.angle
                rotation = Matrix.Rotation(-angle, 4, "X")
                pitch = parameters.slat_width + parameters.slat_gap
                back_builder = _BenchMeshBuilder()
                for index in range(parameters.back_slat_count):
                    back_builder.add_box(
                        (
                            0.0,
                            slatted_layout.top_slat_center_y
                            - index * pitch * math.sin(angle),
                            slatted_layout.top_slat_center_z
                            - index * pitch * math.cos(angle),
                        ),
                        (
                            parameters.total_width,
                            parameters.slat_thickness,
                            parameters.slat_width,
                        ),
                        rotation,
                    )
                back = self._create_mesh_object(
                    "SM_ParkBench_BackSlats",
                    "BACK_SLATS",
                    back_builder,
                    collection,
                    root,
                    MaterialRole.WOOD,
                )
                created_objects.append(back)
                self._add_bevel(back, resolved, 0.74)

            support_roles = (
                (-support_x, "LEFT_SUPPORT", "SM_ParkBench_LeftSupport"),
                (support_x, "RIGHT_SUPPORT", "SM_ParkBench_RightSupport"),
            )
            for x_value, role, name in support_roles:
                if slatted_back:
                    support_builder = self._slatted_side_frame_builder(
                        x_value,
                        dimensions["depth"],
                        parameters,
                        profile,
                        slatted_layout,
                        resolved,
                    )
                else:
                    support_builder = self._support_builder(
                        x_value,
                        dimensions["depth"],
                        dimensions["height"],
                        parameters,
                        profile,
                        False,
                    )
                support = self._create_mesh_object(
                    name,
                    role,
                    support_builder,
                    collection,
                    root,
                    MaterialRole.PAINTED_METAL,
                )
                created_objects.append(support)
                if not slatted_back:
                    self._add_bevel(support, resolved, 0.52)

            if resolved.include_center_support:
                center_support = self._create_mesh_object(
                    "SM_ParkBench_CenterSupport",
                    "CENTER_SUPPORT",
                    self._support_builder(
                        0.0,
                        dimensions["depth"],
                        dimensions["height"],
                        parameters,
                        profile * 0.88,
                        False,
                    ),
                    collection,
                    root,
                    MaterialRole.PAINTED_METAL,
                )
                created_objects.append(center_support)
                self._add_bevel(center_support, resolved, 0.46)

            armrests_generated = slatted_back and resolved.include_armrests

            fasteners_generated = False
            if resolved.include_fasteners:
                fastener_builder = _BenchMeshBuilder()
                head_depth = max(0.004, parameters.slat_thickness * 0.16)
                head_radius = max(0.008, profile * (0.105 + style.detail_level * 0.018))
                for slat_index, y_value in enumerate(seat_centers):
                    if slat_index % resolved.fastener_stride:
                        continue
                    for x_value in (-support_x, support_x):
                        fastener_builder.add_cylinder(
                            (
                                x_value,
                                y_value,
                                parameters.seat_height - head_depth * 0.5,
                            ),
                            head_radius,
                            head_depth,
                            resolved.fastener_segments,
                        )
                fasteners = self._create_mesh_object(
                    "SM_ParkBench_Fasteners",
                    "FASTENERS",
                    fastener_builder,
                    collection,
                    root,
                    MaterialRole.FASTENER,
                )
                created_objects.append(fasteners)
                self._add_bevel(fasteners, resolved, 0.18)
                fasteners_generated = True

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            root["blender_tool_total_width"] = parameters.total_width
            root["blender_tool_total_depth"] = dimensions["depth"]
            root["blender_tool_total_height"] = dimensions["height"]
            root["blender_tool_seat_height"] = parameters.seat_height
            root["blender_tool_seat_depth"] = parameters.seat_depth
            root["blender_tool_seat_slat_count"] = parameters.seat_slat_count
            root["blender_tool_back_slat_count"] = (
                parameters.back_slat_count if slatted_back else 0
            )
            root["blender_tool_armrests_enabled"] = armrests_generated
            root["blender_tool_fasteners_enabled"] = fasteners_generated
            self.assign_materials(context, created_objects, style)
            return root
        except Exception:
            remove_objects(created_objects)
            raise


def park_bench_collision(prepared):
    """Return simple role-driven UCX boxes for the current bench variant."""
    by_role = {component.component_role: component for component in prepared.components}
    definitions = [
        (box_geometry(*component_bounds((by_role["SEAT_SLATS"],))), "SEAT")
    ]
    for role, label in (
        ("LEFT_SUPPORT", "LEFT_SUPPORT"),
        ("RIGHT_SUPPORT", "RIGHT_SUPPORT"),
        ("CENTER_SUPPORT", "CENTER_SUPPORT"),
        ("BACK_SLATS", "BACKREST"),
    ):
        component = by_role.get(role)
        if component is not None:
            definitions.append(
                (box_geometry(*component_bounds((component,))), label)
            )
    return tuple(definitions)
