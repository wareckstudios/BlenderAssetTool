"""Procedural geometry for a premium decorative Rich Street Lamp."""

from dataclasses import dataclass
import math

import bmesh
import bpy
from mathutils import Vector

from .base_generator import BaseGenerator
from ..materials.material_roles import (
    MATERIAL_ROLE_PROPERTY,
    MATERIAL_ROLES,
    set_material_role,
)
from ..properties.rich_street_lamp_properties import (
    RichStreetLampDimensions,
    get_rich_street_lamp_dimensions,
)
from ..styles.style_config import StyleConfig
from ..utils.collection_utils import remove_objects


RICH_STREET_LAMP_GENERATOR_ID = "rich_street_lamp"
RICH_STREET_LAMP_ROOT_NAME = "SM_RichStreetLamp_Root"
RICH_STREET_LAMP_BEVEL_NAME = "BlenderTool_RichStreetLamp_Bevel"


@dataclass(frozen=True)
class ResolvedRichStreetLampStyle:
    """Construction controls derived exclusively from shared style values."""

    detail_tier: int
    base_steps: int
    detail_ring_count: int
    base_width: float
    main_shaft_diameter: float
    lower_pole_diameter: float
    upper_pole_diameter: float
    arm_length: float
    arm_thickness: float
    arm_curvature: float
    support_thickness: float
    lantern_width: float
    lantern_height: float
    lantern_depth: float
    roof_overhang: float
    frame_thickness: float
    pole_sides: int
    round_segments: int
    curve_segments: int
    include_separate_details: bool
    include_separate_hanger: bool
    include_separate_finial: bool
    include_arm_collar: bool
    include_roof_trim: bool
    lantern_mid_rail_count: int
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


def resolve_rich_street_lamp_style(style, dimensions):
    """Translate the shared style snapshot into Rich-lamp construction.

    ``detail_level`` selects base steps, ring count, rails, and separate trim
    parts. ``proportion_realism`` keeps the shaft slender and restrains
    decorative scaling. ``shape_exaggeration`` emphasizes the base, lantern,
    roof, and arm curve. ``geometry_smoothness`` and ``polygon_density`` set
    radial and curve resolution. Bevel values are scaled to the asset, while
    ``edge_sharpness`` controls the bevel profile. Preset names are never read.
    """
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(dimensions, RichStreetLampDimensions):
        raise TypeError("dimensions must be a RichStreetLampDimensions snapshot.")

    if style.detail_level < 0.50:
        detail_tier = 0
    elif style.detail_level < 0.80:
        detail_tier = 1
    else:
        detail_tier = 2

    stylization = style.shape_exaggeration * (
        1.0 - 0.55 * style.proportion_realism
    )
    realism_delta = 0.85 - style.proportion_realism
    pole_scale = 1.0 + realism_delta * 0.22 + stylization * 0.08
    base_scale = 1.0 + realism_delta * 0.08 + stylization * 0.42
    lantern_scale = 1.0 + realism_delta * 0.07 + stylization * 0.34
    curve_scale = 1.0 + realism_delta * 0.04 + stylization * 0.30
    asset_scale = dimensions.total_height / 6.20
    scaled_bevel = style.bevel_width * asset_scale * 0.38
    bevel_cap = min(dimensions.main_shaft_diameter, dimensions.arm_thickness) * 0.22

    return ResolvedRichStreetLampStyle(
        detail_tier=detail_tier,
        base_steps=max(2, min(7, dimensions.base_steps + detail_tier - 1)),
        detail_ring_count=max(
            1,
            min(9, dimensions.detail_ring_count + detail_tier - 1),
        ),
        base_width=dimensions.base_width * base_scale,
        main_shaft_diameter=dimensions.main_shaft_diameter * pole_scale,
        lower_pole_diameter=dimensions.lower_pole_diameter * pole_scale,
        upper_pole_diameter=dimensions.upper_pole_diameter * pole_scale,
        arm_length=dimensions.arm_length
        * (1.0 + realism_delta * 0.03 + stylization * 0.16),
        arm_thickness=dimensions.arm_thickness * pole_scale,
        arm_curvature=dimensions.arm_curvature * curve_scale,
        support_thickness=dimensions.support_thickness * pole_scale,
        lantern_width=dimensions.lantern_width * lantern_scale,
        lantern_height=dimensions.lantern_height
        * (1.0 + realism_delta * 0.04 + stylization * 0.24),
        lantern_depth=dimensions.lantern_depth
        * (1.0 + realism_delta * 0.05 + stylization * 0.30),
        roof_overhang=dimensions.roof_overhang
        * (1.0 + realism_delta * 0.06 + stylization * 0.52),
        frame_thickness=dimensions.glass_frame_thickness
        * (1.0 + realism_delta * 0.06 + stylization * 0.16),
        pole_sides=max(
            8,
            min(
                56,
                round(
                    dimensions.pole_sides
                    * (
                        0.68
                        + 0.58 * style.polygon_density
                        + 0.18 * style.geometry_smoothness
                    )
                ),
            ),
        ),
        round_segments=max(
            8,
            min(
                56,
                round(
                    8
                    + 11 * style.geometry_smoothness
                    + 7 * style.polygon_density
                    + detail_tier * 2
                ),
            ),
        ),
        curve_segments=max(
            5,
            min(
                32,
                round(
                    5
                    + 10 * style.geometry_smoothness
                    + 6 * style.polygon_density
                    + detail_tier * 2
                ),
            ),
        ),
        include_separate_details=detail_tier >= 1,
        include_separate_hanger=detail_tier >= 1,
        include_separate_finial=detail_tier >= 1,
        include_arm_collar=detail_tier >= 2,
        include_roof_trim=detail_tier >= 2,
        lantern_mid_rail_count=(0, 1, 2)[detail_tier],
        bevel_width=min(scaled_bevel, bevel_cap),
        bevel_segments=max(
            1,
            min(
                8,
                round(
                    style.bevel_segments
                    * (0.75 + 0.50 * style.geometry_smoothness)
                ),
            ),
        ),
        bevel_profile=0.35 + (1.0 - style.edge_sharpness) * 0.30,
    )


class _RichStreetLampMeshBuilder:
    """Accumulate closed mesh primitives using Blender's data API."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def _append(self, vertices, faces):
        offset = len(self.vertices)
        self.vertices.extend(tuple(vertex) for vertex in vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)

    def add_box(self, center, size):
        cx, cy, cz = center
        sx, sy, sz = size
        if min(sx, sy, sz) <= 0.0:
            raise ValueError("Box dimensions must be positive.")
        x0, x1 = cx - sx * 0.5, cx + sx * 0.5
        y0, y1 = cy - sy * 0.5, cy + sy * 0.5
        z0, z1 = cz - sz * 0.5, cz + sz * 0.5
        vertices = (
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1),
        )
        faces = (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        )
        self._append(vertices, faces)

    def add_revolved_profile(
        self,
        profile,
        segments,
        center_x=0.0,
        center_y=0.0,
    ):
        if len(profile) < 2 or segments < 3:
            raise ValueError("A revolved profile needs two points and three sides.")
        if any(radius <= 0.0 for radius, _z in profile):
            raise ValueError("Revolved-profile radii must be positive.")

        vertices = []
        for radius, z_value in profile:
            for segment in range(segments):
                angle = math.tau * segment / segments
                vertices.append(
                    (
                        center_x + math.cos(angle) * radius,
                        center_y + math.sin(angle) * radius,
                        z_value,
                    )
                )

        faces = []
        for ring in range(len(profile) - 1):
            lower = ring * segments
            upper = (ring + 1) * segments
            for segment in range(segments):
                following = (segment + 1) % segments
                faces.append(
                    (
                        lower + segment,
                        lower + following,
                        upper + following,
                        upper + segment,
                    )
                )
        bottom_center = len(vertices)
        vertices.append((center_x, center_y, profile[0][1]))
        top_center = len(vertices)
        vertices.append((center_x, center_y, profile[-1][1]))
        top_ring = (len(profile) - 1) * segments
        for segment in range(segments):
            following = (segment + 1) % segments
            faces.append((bottom_center, following, segment))
            faces.append((top_center, top_ring + segment, top_ring + following))
        self._append(vertices, faces)

    def add_swept_tube(self, points, radii, segments):
        """Create a closed variable-radius tube along an X/Z centerline."""
        if len(points) < 2 or len(points) != len(radii) or segments < 3:
            raise ValueError("Swept-tube path dimensions are invalid.")
        if any(radius <= 0.0 for radius in radii):
            raise ValueError("Swept-tube radii must be positive.")

        centers = [Vector(point) for point in points]
        side = Vector((0.0, 1.0, 0.0))
        vertices = []
        for index, center in enumerate(centers):
            if index == 0:
                tangent = centers[1] - center
            elif index == len(centers) - 1:
                tangent = center - centers[index - 1]
            else:
                tangent = centers[index + 1] - centers[index - 1]
            if tangent.length_squared <= 1e-12:
                raise ValueError("Swept-tube path contains coincident points.")
            tangent.normalize()
            in_plane = tangent.cross(side)
            if in_plane.length_squared <= 1e-12:
                raise ValueError("Swept-tube path has an invalid tangent.")
            in_plane.normalize()
            for segment in range(segments):
                angle = math.tau * segment / segments
                offset = (
                    in_plane * (math.cos(angle) * radii[index])
                    + side * (math.sin(angle) * radii[index])
                )
                vertices.append(tuple(center + offset))

        faces = []
        for ring in range(len(centers) - 1):
            current = ring * segments
            following_ring = (ring + 1) * segments
            for segment in range(segments):
                following = (segment + 1) % segments
                faces.append(
                    (
                        current + segment,
                        current + following,
                        following_ring + following,
                        following_ring + segment,
                    )
                )
        bottom_center = len(vertices)
        vertices.append(tuple(centers[0]))
        top_center = len(vertices)
        vertices.append(tuple(centers[-1]))
        top_ring = (len(centers) - 1) * segments
        for segment in range(segments):
            following = (segment + 1) % segments
            faces.append((bottom_center, following, segment))
            faces.append((top_center, top_ring + segment, top_ring + following))
        self._append(vertices, faces)

    def add_pyramid_frustum(
        self,
        bottom_center,
        bottom_size,
        top_center,
        top_size,
    ):
        bx, by, bz = bottom_center
        tx, ty, tz = top_center
        bsx, bsy = bottom_size
        tsx, tsy = top_size
        if min(bsx, bsy, tsx, tsy, tz - bz) <= 0.0:
            raise ValueError("Pyramid-frustum dimensions must be positive.")
        vertices = (
            (bx - bsx * 0.5, by - bsy * 0.5, bz),
            (bx + bsx * 0.5, by - bsy * 0.5, bz),
            (bx + bsx * 0.5, by + bsy * 0.5, bz),
            (bx - bsx * 0.5, by + bsy * 0.5, bz),
            (tx - tsx * 0.5, ty - tsy * 0.5, tz),
            (tx + tsx * 0.5, ty - tsy * 0.5, tz),
            (tx + tsx * 0.5, ty + tsy * 0.5, tz),
            (tx - tsx * 0.5, ty + tsy * 0.5, tz),
        )
        faces = (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        )
        self._append(vertices, faces)


class RichStreetLampGenerator(BaseGenerator):
    """Generate a premium, multi-object decorative street lamp."""

    generator_id = RICH_STREET_LAMP_GENERATOR_ID

    def _create_root(self, collection):
        root = bpy.data.objects.new(RICH_STREET_LAMP_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.32
        root["blender_tool_asset_type"] = RICH_STREET_LAMP_GENERATOR_ID
        root["blender_tool_units"] = "meters"
        self.tag_generated_object(root)
        return root

    def _create_mesh_object(
        self,
        name,
        builder,
        collection,
        root,
        material_role,
        smooth=False,
    ):
        if material_role not in MATERIAL_ROLES:
            raise ValueError(f"Unknown material role '{material_role}'.")
        if not builder.vertices or not builder.faces:
            raise ValueError(f"Mesh '{name}' has no geometry.")

        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        obj = None
        try:
            mesh.from_pydata(builder.vertices, (), builder.faces)
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(mesh)
            finally:
                bm.free()
            if mesh.validate(clean_customdata=False):
                raise RuntimeError(f"Mesh validation changed invalid data in '{name}'.")
            mesh.update(calc_edges=True)
            if smooth:
                for polygon in mesh.polygons:
                    polygon.use_smooth = True

            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = root
            obj["blender_tool_component"] = name
            set_material_role(obj, material_role)
            self.tag_generated_object(obj)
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
        modifier = obj.modifiers.new(RICH_STREET_LAMP_BEVEL_NAME, "BEVEL")
        modifier.width = width
        modifier.segments = resolved.bevel_segments
        modifier.profile = resolved.bevel_profile
        modifier.limit_method = "ANGLE"
        return modifier

    @staticmethod
    def _bezier_point(p0, p1, p2, p3, factor):
        inverse = 1.0 - factor
        return (
            p0 * inverse**3
            + p1 * (3.0 * inverse**2 * factor)
            + p2 * (3.0 * inverse * factor**2)
            + p3 * factor**3
        )

    @staticmethod
    def _base_profile(dimensions, resolved):
        base_radius = resolved.base_width * 0.5
        top_radius = resolved.lower_pole_diameter * 0.62
        height = dimensions.base_height
        step_height = height / resolved.base_steps
        profile = [(base_radius, 0.0)]
        for step in range(resolved.base_steps):
            factor = (step + 1) / resolved.base_steps
            current_radius = base_radius + (top_radius - base_radius) * (
                step / resolved.base_steps
            )
            next_radius = base_radius + (top_radius - base_radius) * factor
            shoulder_z = step_height * (step + 0.70)
            profile.append((current_radius, shoulder_z))
            profile.append((next_radius, step_height * (step + 1)))
        return tuple(profile)

    @classmethod
    def _arm_path(cls, dimensions, resolved):
        arm_radius = resolved.arm_thickness * 0.5
        top_limit = dimensions.total_height - max(arm_radius * 1.30, 0.10)
        start_z = dimensions.total_height - max(
            0.62,
            resolved.arm_curvature * 1.20,
        )
        hanger_z = dimensions.total_height - max(
            0.48,
            resolved.arm_curvature * 0.72,
        )
        p0 = Vector((0.0, 0.0, start_z))
        p3 = Vector((resolved.arm_length, 0.0, hanger_z))
        p1 = Vector(
            (
                resolved.arm_length * 0.18,
                0.0,
                min(top_limit, start_z + resolved.arm_curvature * 1.30),
            )
        )
        p2 = Vector(
            (
                resolved.arm_length * 0.68,
                0.0,
                min(top_limit, hanger_z + resolved.arm_curvature * 0.86),
            )
        )
        points = []
        for index in range(resolved.curve_segments + 1):
            factor = index / resolved.curve_segments
            points.append(tuple(cls._bezier_point(p0, p1, p2, p3, factor)))
        radii = tuple(arm_radius for _point in points)
        return tuple(points), radii, p0, p3

    @classmethod
    def _support_path(cls, p0, arm_points, resolved):
        target_index = max(2, round((len(arm_points) - 1) * 0.64))
        target = Vector(arm_points[target_index])
        start = Vector((0.0, 0.0, p0.z - max(0.48, resolved.arm_curvature * 0.90)))
        control_1 = start + Vector((resolved.arm_length * 0.16, 0.0, 0.12))
        control_2 = target - Vector((resolved.arm_length * 0.22, 0.0, 0.10))
        segment_count = max(4, resolved.curve_segments // 2)
        points = []
        for index in range(segment_count + 1):
            factor = index / segment_count
            points.append(
                tuple(cls._bezier_point(start, control_1, control_2, target, factor))
            )
        radius = resolved.support_thickness * 0.5
        return tuple(points), tuple(radius for _point in points)

    @staticmethod
    def _add_lantern_frame(builder, center_x, body_bottom, body_top, resolved):
        width = resolved.lantern_width
        depth = resolved.lantern_depth
        thickness = resolved.frame_thickness
        body_height = body_top - body_bottom
        rail_height = thickness * 1.12
        post_height = max(thickness, body_height - rail_height * 1.20)
        post_z = (body_bottom + body_top) * 0.5
        for x_value in (
            center_x - width * 0.5 + thickness * 0.5,
            center_x + width * 0.5 - thickness * 0.5,
        ):
            for y_value in (
                -depth * 0.5 + thickness * 0.5,
                depth * 0.5 - thickness * 0.5,
            ):
                builder.add_box(
                    (x_value, y_value, post_z),
                    (thickness, thickness, post_height),
                )
        for z_value in (body_bottom + rail_height * 0.5, body_top - rail_height * 0.5):
            builder.add_box(
                (center_x, -depth * 0.5 + thickness * 0.5, z_value),
                (width - thickness * 1.8, thickness, rail_height),
            )
            builder.add_box(
                (center_x, depth * 0.5 - thickness * 0.5, z_value),
                (width - thickness * 1.8, thickness, rail_height),
            )
            builder.add_box(
                (center_x - width * 0.5 + thickness * 0.5, 0.0, z_value),
                (thickness, depth - thickness * 1.8, rail_height),
            )
            builder.add_box(
                (center_x + width * 0.5 - thickness * 0.5, 0.0, z_value),
                (thickness, depth - thickness * 1.8, rail_height),
            )
        for index in range(resolved.lantern_mid_rail_count):
            factor = (index + 1) / (resolved.lantern_mid_rail_count + 1)
            z_value = body_bottom + body_height * factor
            builder.add_box(
                (center_x, -depth * 0.5 + thickness * 0.5, z_value),
                (width - thickness * 1.5, thickness * 0.72, thickness * 0.72),
            )
            builder.add_box(
                (center_x, depth * 0.5 - thickness * 0.5, z_value),
                (width - thickness * 1.5, thickness * 0.72, thickness * 0.72),
            )

    @staticmethod
    def _add_glass_panels(builder, center_x, body_bottom, body_top, resolved):
        thickness = max(0.006, resolved.frame_thickness * 0.18)
        inset = resolved.frame_thickness * 1.12
        panel_height = max(
            resolved.frame_thickness,
            body_top - body_bottom - resolved.frame_thickness * 2.8,
        )
        center_z = (body_bottom + body_top) * 0.5
        builder.add_box(
            (center_x, -resolved.lantern_depth * 0.5 + inset, center_z),
            (
                resolved.lantern_width
                - inset * 2.0
                - resolved.frame_thickness * 0.4,
                thickness,
                panel_height,
            ),
        )
        builder.add_box(
            (center_x, resolved.lantern_depth * 0.5 - inset, center_z),
            (
                resolved.lantern_width
                - inset * 2.0
                - resolved.frame_thickness * 0.4,
                thickness,
                panel_height,
            ),
        )
        builder.add_box(
            (center_x - resolved.lantern_width * 0.5 + inset, 0.0, center_z),
            (
                thickness,
                resolved.lantern_depth
                - inset * 2.0
                - resolved.frame_thickness * 0.4,
                panel_height,
            ),
        )
        builder.add_box(
            (center_x + resolved.lantern_width * 0.5 - inset, 0.0, center_z),
            (
                thickness,
                resolved.lantern_depth
                - inset * 2.0
                - resolved.frame_thickness * 0.4,
                panel_height,
            ),
        )

    def build_asset(self, context):
        """Build Rich-specific geometry for the generic lifecycle."""
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)
        dimensions = get_rich_street_lamp_dimensions(context)
        resolved = resolve_rich_street_lamp_style(style, dimensions)
        arm_points, arm_radii, arm_start, hanger_point = self._arm_path(
            dimensions,
            resolved,
        )
        support_points, support_radii = self._support_path(
            arm_start,
            arm_points,
            resolved,
        )

        roof_height = resolved.lantern_height * (0.20 + 0.02 * resolved.detail_tier)
        roof_apex_z = hanger_point.z - max(0.07, resolved.arm_thickness * 0.72)
        roof_base_z = roof_apex_z - roof_height
        body_top = roof_base_z + resolved.frame_thickness * 0.35
        body_bottom = roof_apex_z - resolved.lantern_height
        if body_bottom <= dimensions.base_height + 1.0:
            raise ValueError("Selected dimensions leave insufficient room for the lantern.")

        created_objects = []
        try:
            root = self._create_root(collection)
            created_objects.append(root)

            base_builder = _RichStreetLampMeshBuilder()
            base_builder.add_revolved_profile(
                self._base_profile(dimensions, resolved),
                resolved.round_segments,
            )
            base = self._create_mesh_object(
                "SM_RichStreetLamp_Base",
                base_builder,
                collection,
                root,
                "METAL_PRIMARY",
                smooth=True,
            )
            created_objects.append(base)
            self._add_bevel(base, resolved, 0.48)

            lower_radius = resolved.lower_pole_diameter * 0.5
            shaft_radius = resolved.main_shaft_diameter * 0.5
            upper_radius = resolved.upper_pole_diameter * 0.5
            lower_zone_end = dimensions.base_height + dimensions.total_height * 0.105
            lower_transition_end = lower_zone_end + dimensions.total_height * 0.025
            upper_transition_start = arm_start.z - dimensions.total_height * 0.13
            upper_zone_start = upper_transition_start + dimensions.total_height * 0.025
            if upper_transition_start <= lower_transition_end + 0.60:
                raise ValueError("Selected dimensions leave insufficient room for pole zones.")

            pole_builder = _RichStreetLampMeshBuilder()
            pole_builder.add_revolved_profile(
                (
                    (lower_radius * 1.10, dimensions.base_height * 0.82),
                    (lower_radius * 1.10, dimensions.base_height),
                    (lower_radius, lower_zone_end),
                    (shaft_radius * 1.16, lower_transition_end),
                    (shaft_radius, lower_transition_end + 0.10),
                    (shaft_radius, upper_transition_start),
                    (upper_radius * 0.92, upper_zone_start),
                    (upper_radius, arm_start.z + resolved.arm_thickness * 0.80),
                ),
                resolved.pole_sides,
            )
            if not resolved.include_separate_details:
                ring_radius = max(lower_radius * 1.05, resolved.base_width * 0.19)
                pole_builder.add_revolved_profile(
                    (
                        (ring_radius * 0.92, dimensions.base_height * 0.92),
                        (ring_radius, dimensions.base_height + dimensions.base_height * 0.10),
                        (ring_radius * 0.82, dimensions.base_height + dimensions.base_height * 0.19),
                    ),
                    resolved.round_segments,
                )
            pole = self._create_mesh_object(
                "SM_RichStreetLamp_Pole",
                pole_builder,
                collection,
                root,
                "METAL_PRIMARY",
                smooth=True,
            )
            created_objects.append(pole)
            self._add_bevel(pole, resolved, 0.18)

            if resolved.include_separate_details:
                details_builder = _RichStreetLampMeshBuilder()
                ring_bottom = dimensions.base_height + dimensions.total_height * 0.08
                ring_top = arm_start.z - dimensions.total_height * 0.17
                for index in range(resolved.detail_ring_count):
                    factor = (
                        index / (resolved.detail_ring_count - 1)
                        if resolved.detail_ring_count > 1
                        else 0.5
                    )
                    z_value = ring_bottom + (ring_top - ring_bottom) * factor
                    local_radius = (
                        lower_radius * (1.08 - factor * 0.28)
                        if factor < 0.32
                        else max(shaft_radius * 1.35, upper_radius * 0.76)
                    )
                    ring_height = max(0.035, dimensions.total_height * 0.009)
                    details_builder.add_revolved_profile(
                        (
                            (local_radius * 0.88, z_value - ring_height * 0.50),
                            (local_radius, z_value - ring_height * 0.18),
                            (local_radius, z_value + ring_height * 0.18),
                            (local_radius * 0.88, z_value + ring_height * 0.50),
                        ),
                        resolved.round_segments,
                    )
                details = self._create_mesh_object(
                    "SM_RichStreetLamp_DetailRings",
                    details_builder,
                    collection,
                    root,
                    "METAL_DECORATIVE",
                    smooth=True,
                )
                created_objects.append(details)
                self._add_bevel(details, resolved, 0.16)

            top_builder = _RichStreetLampMeshBuilder()
            top_start = arm_start.z - dimensions.total_height * 0.035
            top_builder.add_revolved_profile(
                (
                    (upper_radius, top_start),
                    (upper_radius * 1.18, arm_start.z + 0.05),
                    (upper_radius * 1.10, dimensions.total_height - 0.28),
                    (upper_radius * 0.74, dimensions.total_height - 0.13),
                    (max(0.018, upper_radius * 0.22), dimensions.total_height),
                ),
                resolved.round_segments,
            )
            top = self._create_mesh_object(
                "SM_RichStreetLamp_UpperCrown",
                top_builder,
                collection,
                root,
                "METAL_DECORATIVE",
                smooth=True,
            )
            created_objects.append(top)
            self._add_bevel(top, resolved, 0.18)

            arm_builder = _RichStreetLampMeshBuilder()
            arm_builder.add_swept_tube(
                arm_points,
                arm_radii,
                resolved.pole_sides,
            )
            arm = self._create_mesh_object(
                "SM_RichStreetLamp_Arm",
                arm_builder,
                collection,
                root,
                "METAL_PRIMARY",
                smooth=True,
            )
            created_objects.append(arm)
            self._add_bevel(arm, resolved, 0.10)

            support_builder = _RichStreetLampMeshBuilder()
            support_builder.add_swept_tube(
                support_points,
                support_radii,
                max(8, resolved.pole_sides - 2),
            )
            support = self._create_mesh_object(
                "SM_RichStreetLamp_ArmSupport",
                support_builder,
                collection,
                root,
                "METAL_DECORATIVE",
                smooth=True,
            )
            created_objects.append(support)
            self._add_bevel(support, resolved, 0.08)

            if resolved.include_arm_collar:
                collar_builder = _RichStreetLampMeshBuilder()
                collar_builder.add_revolved_profile(
                    (
                        (resolved.arm_thickness * 0.68, arm_start.z - 0.08),
                        (resolved.arm_thickness * 0.82, arm_start.z),
                        (resolved.arm_thickness * 0.68, arm_start.z + 0.08),
                    ),
                    resolved.round_segments,
                )
                collar = self._create_mesh_object(
                    "SM_RichStreetLamp_ArmCollar",
                    collar_builder,
                    collection,
                    root,
                    "METAL_DECORATIVE",
                    smooth=True,
                )
                created_objects.append(collar)
                self._add_bevel(collar, resolved, 0.12)

            if resolved.include_separate_hanger:
                hanger_builder = _RichStreetLampMeshBuilder()
                hanger_radius = max(0.022, resolved.arm_thickness * 0.28)
                hanger_builder.add_revolved_profile(
                    (
                        (hanger_radius * 1.30, roof_apex_z - 0.015),
                        (hanger_radius, roof_apex_z + 0.045),
                        (hanger_radius, hanger_point.z),
                    ),
                    resolved.round_segments,
                    center_x=hanger_point.x,
                )
                hanger = self._create_mesh_object(
                    "SM_RichStreetLamp_Hanger",
                    hanger_builder,
                    collection,
                    root,
                    "METAL_DECORATIVE",
                    smooth=True,
                )
                created_objects.append(hanger)
                self._add_bevel(hanger, resolved, 0.10)

            housing_builder = _RichStreetLampMeshBuilder()
            self._add_lantern_frame(
                housing_builder,
                hanger_point.x,
                body_bottom,
                body_top,
                resolved,
            )
            if not resolved.include_separate_hanger:
                connector_height = hanger_point.z - roof_apex_z + 0.02
                housing_builder.add_box(
                    (
                        hanger_point.x,
                        0.0,
                        roof_apex_z + connector_height * 0.5,
                    ),
                    (
                        resolved.frame_thickness,
                        resolved.frame_thickness,
                        connector_height,
                    ),
                )
            if not resolved.include_separate_finial:
                finial_height = resolved.lantern_height * 0.16
                housing_builder.add_revolved_profile(
                    (
                        (resolved.frame_thickness * 1.45, body_bottom - finial_height),
                        (resolved.frame_thickness * 0.72, body_bottom - finial_height * 0.42),
                        (resolved.frame_thickness * 1.70, body_bottom),
                    ),
                    resolved.round_segments,
                    center_x=hanger_point.x,
                )
            housing = self._create_mesh_object(
                "SM_RichStreetLamp_LanternHousing",
                housing_builder,
                collection,
                root,
                "METAL_PRIMARY",
            )
            created_objects.append(housing)
            self._add_bevel(housing, resolved, 0.28)

            glass_builder = _RichStreetLampMeshBuilder()
            self._add_glass_panels(
                glass_builder,
                hanger_point.x,
                body_bottom,
                body_top,
                resolved,
            )
            glass = self._create_mesh_object(
                "SM_RichStreetLamp_GlassPanels",
                glass_builder,
                collection,
                root,
                "GLASS",
            )
            created_objects.append(glass)
            self._add_bevel(glass, resolved, 0.06)

            light_builder = _RichStreetLampMeshBuilder()
            light_builder.add_box(
                (
                    hanger_point.x,
                    0.0,
                    body_bottom + resolved.frame_thickness * 1.55,
                ),
                (
                    resolved.lantern_width - resolved.frame_thickness * 3.4,
                    resolved.lantern_depth - resolved.frame_thickness * 3.4,
                    max(0.012, resolved.frame_thickness * 0.34),
                ),
            )
            light_source = self._create_mesh_object(
                "SM_RichStreetLamp_LightSource",
                light_builder,
                collection,
                root,
                "LIGHT_SOURCE",
            )
            created_objects.append(light_source)
            self._add_bevel(light_source, resolved, 0.08)

            roof_builder = _RichStreetLampMeshBuilder()
            roof_width = resolved.lantern_width + resolved.roof_overhang * 2.0
            roof_depth = resolved.lantern_depth + resolved.roof_overhang * 2.0
            roof_builder.add_pyramid_frustum(
                (hanger_point.x, 0.0, roof_base_z),
                (roof_width, roof_depth),
                (hanger_point.x, 0.0, roof_apex_z),
                (
                    max(resolved.frame_thickness * 1.8, roof_width * 0.16),
                    max(resolved.frame_thickness * 1.8, roof_depth * 0.16),
                ),
            )
            roof = self._create_mesh_object(
                "SM_RichStreetLamp_Roof",
                roof_builder,
                collection,
                root,
                "METAL_PRIMARY",
            )
            created_objects.append(roof)
            self._add_bevel(roof, resolved, 0.32)

            if resolved.include_roof_trim:
                trim_builder = _RichStreetLampMeshBuilder()
                trim_height = max(0.018, resolved.frame_thickness * 0.46)
                trim_builder.add_box(
                    (hanger_point.x, 0.0, roof_base_z + trim_height * 0.5),
                    (roof_width * 1.02, roof_depth * 1.02, trim_height),
                )
                roof_trim = self._create_mesh_object(
                    "SM_RichStreetLamp_RoofTrim",
                    trim_builder,
                    collection,
                    root,
                    "METAL_DECORATIVE",
                )
                created_objects.append(roof_trim)
                self._add_bevel(roof_trim, resolved, 0.18)

            if resolved.include_separate_finial:
                finial_builder = _RichStreetLampMeshBuilder()
                finial_height = resolved.lantern_height * (0.16 + 0.02 * resolved.detail_tier)
                finial_builder.add_revolved_profile(
                    (
                        (resolved.frame_thickness * 0.55, body_bottom - finial_height),
                        (resolved.frame_thickness * 1.00, body_bottom - finial_height * 0.48),
                        (resolved.frame_thickness * 1.75, body_bottom - finial_height * 0.12),
                        (resolved.frame_thickness * 1.55, body_bottom),
                    ),
                    resolved.round_segments,
                    center_x=hanger_point.x,
                )
                finial = self._create_mesh_object(
                    "SM_RichStreetLamp_BottomFinial",
                    finial_builder,
                    collection,
                    root,
                    "METAL_DECORATIVE",
                    smooth=True,
                )
                created_objects.append(finial)
                self._add_bevel(finial, resolved, 0.10)

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            root["blender_tool_curve_segments"] = resolved.curve_segments
            root["blender_tool_base_steps"] = resolved.base_steps
            root["blender_tool_detail_ring_count"] = resolved.detail_ring_count
            self.assign_materials(context, created_objects, style)
            return root
        except Exception:
            remove_objects(created_objects)
            raise
