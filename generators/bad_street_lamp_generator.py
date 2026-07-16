"""Procedural geometry for a simple curved municipal street lamp."""

from dataclasses import dataclass
import math

import bmesh
import bpy
from mathutils import Vector

from .base_generator import BaseGenerator
from ..properties.bad_street_lamp_properties import (
    BadStreetLampDimensions,
    get_bad_street_lamp_dimensions,
)
from ..styles.style_config import StyleConfig
from ..utils.collection_utils import remove_objects


BAD_STREET_LAMP_GENERATOR_ID = "bad_street_lamp"
BAD_STREET_LAMP_ROOT_NAME = "SM_BadStreetLamp_Root"
BAD_STREET_LAMP_BEVEL_NAME = "BlenderTool_BadStreetLamp_Bevel"


@dataclass(frozen=True)
class ResolvedBadStreetLampStyle:
    """Construction controls derived only from shared style values."""

    detail_tier: int
    base_profile_tier: int
    base_width: float
    pole_bottom_diameter: float
    pole_top_diameter: float
    pole_sides: int
    round_segments: int
    curve_segments: int
    curve_radius: float
    horizontal_overhang: float
    head_length: float
    head_width: float
    head_height: float
    head_profile_sections: int
    head_width_taper: float
    head_tip_taper: float
    head_top_drop: float
    head_underbody_drop: float
    panel_length: float
    panel_width: float
    panel_bezel_width: float
    panel_housing_depth: float
    panel_inset_depth: float
    include_head_collar: bool
    panel_has_bezel: bool
    separate_light_housing: bool
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


def resolve_bad_street_lamp_style(style, dimensions):
    """Translate the shared style snapshot into bad-lamp construction.

    ``detail_level`` selects the base/head construction tier and optional
    collar or separate LED housing. ``proportion_realism`` controls pole
    slenderness and restrains head scale. ``shape_exaggeration`` emphasizes
    the base, overhang, curve and head silhouette. ``geometry_smoothness``
    and ``polygon_density`` control curve, pole and profile resolution.
    Bevel width/segments and edge sharpness define scale-aware edge treatment.
    Preset identifiers are deliberately never inspected.
    """
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(dimensions, BadStreetLampDimensions):
        raise TypeError("dimensions must be a BadStreetLampDimensions snapshot.")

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
    pole_scale = 1.0 + realism_delta * 0.26 + stylization * 0.08
    pole_top_scale = pole_scale * (1.0 + realism_delta * 0.04)
    head_scale = 1.0 + realism_delta * 0.10 + stylization * 0.32
    base_scale = 1.0 + realism_delta * 0.10 + stylization * 0.28
    overhang_scale = 1.0 + realism_delta * 0.08 + stylization * 0.25
    asset_scale = dimensions.total_height / 5.20
    scaled_bevel = style.bevel_width * asset_scale * 0.38
    bevel_cap = min(dimensions.pole_top_diameter, dimensions.head_height) * 0.22

    head_length = dimensions.head_length * head_scale
    head_width = dimensions.head_width * (
        1.0 + realism_delta * 0.08 + stylization * 0.24
    )
    head_height = dimensions.head_height * (
        1.0 + realism_delta * 0.05 + stylization * 0.18
    )

    return ResolvedBadStreetLampStyle(
        detail_tier=detail_tier,
        base_profile_tier=detail_tier,
        base_width=dimensions.base_width * base_scale,
        pole_bottom_diameter=dimensions.pole_bottom_diameter * pole_scale,
        pole_top_diameter=dimensions.pole_top_diameter * pole_top_scale,
        pole_sides=max(
            8,
            min(
                48,
                round(
                    dimensions.pole_sides
                    * (
                        0.68
                        + 0.58 * style.polygon_density
                        + 0.16 * style.geometry_smoothness
                    )
                ),
            ),
        ),
        round_segments=max(
            8,
            min(
                40,
                round(
                    7
                    + 9 * style.geometry_smoothness
                    + 5 * style.polygon_density
                ),
            ),
        ),
        curve_segments=max(
            4,
            min(
                28,
                round(
                    4
                    + detail_tier * 2
                    + 8 * style.geometry_smoothness
                    + 4 * style.polygon_density
                ),
            ),
        ),
        curve_radius=dimensions.curve_radius
        * (1.0 + realism_delta * 0.04 + stylization * 0.18),
        horizontal_overhang=dimensions.horizontal_overhang * overhang_scale,
        head_length=head_length,
        head_width=head_width,
        head_height=head_height,
        head_profile_sections=max(
            3,
            min(
                9,
                3 + detail_tier + round(style.geometry_smoothness * 3),
            ),
        ),
        head_width_taper=(0.04, 0.065, 0.085)[detail_tier],
        head_tip_taper=(0.08, 0.15, 0.22)[detail_tier],
        head_top_drop=head_height
        * (0.018 + 0.012 * detail_tier + 0.025 * stylization),
        head_underbody_drop=head_height
        * ((0.025, 0.085, 0.15)[detail_tier] + 0.05 * stylization),
        panel_length=min(
            dimensions.light_panel_length * head_scale,
            head_length * 0.80,
        ),
        panel_width=min(
            dimensions.light_panel_width
            * (1.0 + realism_delta * 0.04 + stylization * 0.15),
            head_width * 0.78,
        ),
        panel_bezel_width=max(
            0.008,
            dimensions.light_panel_width * (0.045 + 0.025 * style.detail_level),
        ),
        panel_housing_depth=head_height
        * (0.075 + 0.045 * style.detail_level),
        panel_inset_depth=max(
            0.002,
            head_height * (0.015 + 0.012 * style.detail_level),
        ),
        include_head_collar=detail_tier >= 1,
        panel_has_bezel=detail_tier >= 1,
        separate_light_housing=detail_tier >= 2,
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


class _BadStreetLampMeshBuilder:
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

    def add_rectangular_ring(self, center, outer_size, thickness, height):
        cx, cy, cz = center
        outer_x, outer_y = outer_size
        inner_x = outer_x - thickness * 2.0
        inner_y = outer_y - thickness * 2.0
        if min(inner_x, inner_y, thickness, height) <= 0.0:
            raise ValueError("Rectangular ring dimensions are invalid.")

        z0, z1 = cz - height * 0.5, cz + height * 0.5
        ox, oy = outer_x * 0.5, outer_y * 0.5
        ix, iy = inner_x * 0.5, inner_y * 0.5
        outer = ((-ox, -oy), (ox, -oy), (ox, oy), (-ox, oy))
        inner = ((-ix, -iy), (ix, -iy), (ix, iy), (-ix, iy))
        vertices = []
        for z_value in (z0, z1):
            vertices.extend((cx + x, cy + y, z_value) for x, y in outer)
            vertices.extend((cx + x, cy + y, z_value) for x, y in inner)

        faces = []
        for index in range(4):
            following = (index + 1) % 4
            faces.append((index, following, 8 + following, 8 + index))
            faces.append((4 + index, 12 + index, 12 + following, 4 + following))
            faces.append((8 + index, 8 + following, 12 + following, 12 + index))
            faces.append((index, 4 + index, 4 + following, following))
        self._append(vertices, faces)

    def add_revolved_profile(self, profile, segments):
        if len(profile) < 2 or segments < 3:
            raise ValueError("A revolved profile needs two points and three sides.")
        if any(radius <= 0.0 for radius, _z in profile):
            raise ValueError("Revolved-profile radii must be positive.")

        vertices = []
        for radius, z_value in profile:
            for segment in range(segments):
                angle = math.tau * segment / segments
                vertices.append(
                    (math.cos(angle) * radius, math.sin(angle) * radius, z_value)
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
        vertices.append((0.0, 0.0, profile[0][1]))
        top_center = len(vertices)
        vertices.append((0.0, 0.0, profile[-1][1]))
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

    def add_profiled_head(self, stations):
        """Extrude an X/Z head profile across its varying Y width."""
        if len(stations) < 2:
            raise ValueError("A profiled head needs at least two stations.")
        if any(
            stations[index][0] >= stations[index + 1][0]
            for index in range(len(stations) - 1)
        ):
            raise ValueError("Head-profile stations must increase along X.")

        vertices = []
        for x_value, bottom_z, top_z, half_width in stations:
            if bottom_z >= top_z or half_width <= 0.0:
                raise ValueError("Head-profile station dimensions are invalid.")
            vertices.extend(
                (
                    (x_value, -half_width, bottom_z),
                    (x_value, half_width, bottom_z),
                    (x_value, half_width, top_z),
                    (x_value, -half_width, top_z),
                )
            )

        faces = []
        for station in range(len(stations) - 1):
            current = station * 4
            following = (station + 1) * 4
            faces.append((current, current + 1, following + 1, following))
            faces.append((current + 3, following + 3, following + 2, current + 2))
            faces.append((current, following, following + 3, current + 3))
            faces.append((current + 1, current + 2, following + 2, following + 1))
        faces.append((0, 3, 2, 1))
        final = (len(stations) - 1) * 4
        faces.append((final, final + 1, final + 2, final + 3))
        self._append(vertices, faces)


class BadStreetLampGenerator(BaseGenerator):
    """Generate a simple curved multi-object municipal street lamp."""

    generator_id = BAD_STREET_LAMP_GENERATOR_ID

    def _create_root(self, collection):
        root = bpy.data.objects.new(BAD_STREET_LAMP_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.28
        root["blender_tool_asset_type"] = BAD_STREET_LAMP_GENERATOR_ID
        root["blender_tool_units"] = "meters"
        self.tag_generated_object(root)
        return root

    def _create_mesh_object(self, name, builder, collection, root):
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

            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = root
            obj["blender_tool_component"] = name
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
        modifier = obj.modifiers.new(BAD_STREET_LAMP_BEVEL_NAME, "BEVEL")
        modifier.width = width
        modifier.segments = resolved.bevel_segments
        modifier.profile = resolved.bevel_profile
        modifier.limit_method = "ANGLE"
        return modifier

    @staticmethod
    def _base_profile(dimensions, resolved):
        radius = resolved.base_width * 0.5
        height = dimensions.base_height
        pole_radius = resolved.pole_bottom_diameter * 0.5
        if resolved.base_profile_tier == 0:
            return (
                (radius, 0.0),
                (radius, height * 0.68),
                (max(pole_radius * 1.16, radius * 0.58), height),
            )
        if resolved.base_profile_tier == 1:
            return (
                (radius, 0.0),
                (radius, height * 0.38),
                (radius * 0.80, height * 0.58),
                (max(pole_radius * 1.14, radius * 0.52), height),
            )
        return (
            (radius, 0.0),
            (radius, height * 0.26),
            (radius * 0.88, height * 0.42),
            (radius * 0.70, height * 0.67),
            (max(pole_radius * 1.12, radius * 0.48), height),
        )

    @staticmethod
    def _bezier_point(p0, p1, p2, p3, factor):
        inverse = 1.0 - factor
        return (
            p0 * inverse**3
            + p1 * (3.0 * inverse**2 * factor)
            + p2 * (3.0 * inverse * factor**2)
            + p3 * factor**3
        )

    @classmethod
    def _pole_path(cls, dimensions, resolved):
        top_radius = resolved.pole_top_diameter * 0.5
        head_connection_z = dimensions.total_height - max(
            resolved.head_height * 0.62,
            top_radius * 1.10,
        )
        if head_connection_z <= dimensions.straight_height + top_radius * 2.0:
            raise ValueError("Selected dimensions leave insufficient room for the curve.")

        p0 = Vector((0.0, 0.0, dimensions.straight_height))
        p3 = Vector(
            (resolved.horizontal_overhang, 0.0, head_connection_z)
        )
        vertical_room = head_connection_z - dimensions.straight_height
        vertical_handle = min(resolved.curve_radius, vertical_room * 0.82)
        horizontal_handle = min(
            resolved.curve_radius,
            resolved.horizontal_overhang * 0.82,
        )
        p1 = p0 + Vector((0.0, 0.0, vertical_handle))
        p2 = p3 - Vector((horizontal_handle, 0.0, 0.0))

        points = [
            (0.0, 0.0, dimensions.base_height * 0.82),
            tuple(p0),
        ]
        for index in range(1, resolved.curve_segments + 1):
            factor = index / resolved.curve_segments
            points.append(tuple(cls._bezier_point(p0, p1, p2, p3, factor)))

        bottom_radius = resolved.pole_bottom_diameter * 0.5
        radii = []
        for index in range(len(points)):
            factor = index / (len(points) - 1)
            radii.append(
                bottom_radius + (top_radius - bottom_radius) * factor
            )
        return tuple(points), tuple(radii), p3

    @staticmethod
    def _head_stations(connection, resolved, total_height):
        back_x = connection.x - resolved.pole_top_diameter * 0.12
        stations = []
        for index in range(resolved.head_profile_sections):
            factor = index / (resolved.head_profile_sections - 1)
            x_value = back_x + resolved.head_length * factor
            top_z = total_height - resolved.head_top_drop * factor**1.25
            bottom_z = (
                top_z
                - resolved.head_height
                * (1.0 - resolved.head_tip_taper * factor)
                - resolved.head_underbody_drop
                * math.sin(math.pi * factor) ** 1.35
            )
            half_width = (
                resolved.head_width
                * 0.5
                * (1.0 - resolved.head_width_taper * factor)
            )
            stations.append((x_value, bottom_z, top_z, half_width))
        return tuple(stations)

    @staticmethod
    def _profile_at_factor(resolved, total_height, factor):
        top_z = total_height - resolved.head_top_drop * factor**1.25
        bottom_z = (
            top_z
            - resolved.head_height
            * (1.0 - resolved.head_tip_taper * factor)
            - resolved.head_underbody_drop
            * math.sin(math.pi * factor) ** 1.35
        )
        return bottom_z

    def generate(self, context):
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)
        dimensions = get_bad_street_lamp_dimensions(context)
        resolved = resolve_bad_street_lamp_style(style, dimensions)
        pole_points, pole_radii, connection = self._pole_path(
            dimensions,
            resolved,
        )
        stations = self._head_stations(
            connection,
            resolved,
            dimensions.total_height,
        )

        created_objects = []
        try:
            root = self._create_root(collection)
            created_objects.append(root)

            base_builder = _BadStreetLampMeshBuilder()
            base_builder.add_revolved_profile(
                self._base_profile(dimensions, resolved),
                resolved.round_segments,
            )
            base = self._create_mesh_object(
                "SM_BadStreetLamp_Base",
                base_builder,
                collection,
                root,
            )
            created_objects.append(base)
            self._add_bevel(base, resolved, 0.45)

            pole_builder = _BadStreetLampMeshBuilder()
            pole_builder.add_swept_tube(
                pole_points,
                pole_radii,
                resolved.pole_sides,
            )
            pole = self._create_mesh_object(
                "SM_BadStreetLamp_Pole",
                pole_builder,
                collection,
                root,
            )
            created_objects.append(pole)
            self._add_bevel(pole, resolved, 0.16)

            if resolved.include_head_collar:
                collar_length = max(
                    resolved.pole_top_diameter * 0.72,
                    resolved.head_length * 0.075,
                )
                collar_start = Vector(connection) - Vector(
                    (collar_length * 0.72, 0.0, 0.0)
                )
                collar_end = Vector(connection) + Vector(
                    (collar_length * 0.28, 0.0, 0.0)
                )
                collar_radius = resolved.pole_top_diameter * (
                    0.57 if resolved.detail_tier == 1 else 0.55
                )
                collar_builder = _BadStreetLampMeshBuilder()
                collar_builder.add_swept_tube(
                    (tuple(collar_start), tuple(collar_end)),
                    (collar_radius, collar_radius * 0.96),
                    resolved.round_segments,
                )
                collar = self._create_mesh_object(
                    "SM_BadStreetLamp_HeadCollar",
                    collar_builder,
                    collection,
                    root,
                )
                created_objects.append(collar)
                self._add_bevel(collar, resolved, 0.12)

            head_builder = _BadStreetLampMeshBuilder()
            head_builder.add_profiled_head(stations)
            head = self._create_mesh_object(
                "SM_BadStreetLamp_Head",
                head_builder,
                collection,
                root,
            )
            created_objects.append(head)
            self._add_bevel(head, resolved, 0.42)

            panel_factor = 0.58
            panel_center_x = (
                stations[0][0] + resolved.head_length * panel_factor
            )
            head_bottom_z = self._profile_at_factor(
                resolved,
                dimensions.total_height,
                panel_factor,
            )
            housing_top_z = head_bottom_z + resolved.head_height * 0.018
            housing_bottom_z = housing_top_z - resolved.panel_housing_depth
            panel_thickness = max(0.005, resolved.head_height * 0.038)
            panel_center_z = (
                housing_bottom_z
                + resolved.panel_inset_depth
                + panel_thickness * 0.5
            )

            if resolved.separate_light_housing:
                housing_builder = _BadStreetLampMeshBuilder()
                housing_builder.add_rectangular_ring(
                    (
                        panel_center_x,
                        0.0,
                        (housing_top_z + housing_bottom_z) * 0.5,
                    ),
                    (
                        resolved.panel_length + resolved.panel_bezel_width * 2.0,
                        resolved.panel_width + resolved.panel_bezel_width * 2.0,
                    ),
                    resolved.panel_bezel_width,
                    resolved.panel_housing_depth,
                )
                housing = self._create_mesh_object(
                    "SM_BadStreetLamp_LightHousing",
                    housing_builder,
                    collection,
                    root,
                )
                created_objects.append(housing)
                self._add_bevel(housing, resolved, 0.14)

            panel_builder = _BadStreetLampMeshBuilder()
            if resolved.panel_has_bezel and not resolved.separate_light_housing:
                panel_builder.add_rectangular_ring(
                    (
                        panel_center_x,
                        0.0,
                        (housing_top_z + housing_bottom_z) * 0.5,
                    ),
                    (
                        resolved.panel_length + resolved.panel_bezel_width * 2.0,
                        resolved.panel_width + resolved.panel_bezel_width * 2.0,
                    ),
                    resolved.panel_bezel_width,
                    resolved.panel_housing_depth,
                )
            if not resolved.panel_has_bezel:
                panel_center_z = head_bottom_z - panel_thickness * 0.35
            panel_builder.add_box(
                (panel_center_x, 0.0, panel_center_z),
                (
                    resolved.panel_length,
                    resolved.panel_width,
                    panel_thickness,
                ),
            )
            panel = self._create_mesh_object(
                "SM_BadStreetLamp_LightPanel",
                panel_builder,
                collection,
                root,
            )
            created_objects.append(panel)
            self._add_bevel(panel, resolved, 0.10)

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            root["blender_tool_curve_segments"] = resolved.curve_segments
            return root
        except Exception:
            remove_objects(created_objects)
            raise
