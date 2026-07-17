"""Procedural geometry for a simple older curved municipal street lamp."""

from dataclasses import dataclass
import math

import bmesh
import bpy
from mathutils import Vector

from .base_generator import BaseGenerator
from ..materials.material_roles import MaterialRole, set_material_role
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
    housing_profile_sections: int
    housing_radial_segments: int
    housing_top_drop: float
    glass_dome_length: float
    glass_dome_width: float
    glass_dome_height: float
    dome_profile_sections: int
    dome_radial_segments: int
    rim_width: float
    rim_height: float
    include_head_collar: bool
    rim_in_housing: bool
    separate_head_rim: bool
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


def resolve_bad_street_lamp_style(style, dimensions):
    """Translate shared style values into the older lamp construction.

    ``detail_level`` selects base complexity, connector and dome rim.
    ``proportion_realism`` keeps pole and housing close to plausible utility
    proportions. ``shape_exaggeration`` emphasizes the inexpensive rounded
    housing and glass dome. ``geometry_smoothness`` and ``polygon_density``
    control the pole curve and all oval loft resolutions. Bevel values and
    ``edge_sharpness`` define scale-aware hard-edge treatment. Preset names
    are deliberately never inspected.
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
    head_scale = 1.0 + realism_delta * 0.08 + stylization * 0.24
    base_scale = 1.0 + realism_delta * 0.10 + stylization * 0.24
    overhang_scale = 1.0 + realism_delta * 0.06 + stylization * 0.18
    asset_scale = dimensions.total_height / 5.20
    scaled_bevel = style.bevel_width * asset_scale * 0.34
    bevel_cap = min(dimensions.pole_top_diameter, dimensions.head_height) * 0.20

    head_length = dimensions.head_length * head_scale
    head_width = dimensions.head_width * (
        1.0 + realism_delta * 0.05 + stylization * 0.22
    )
    head_height = dimensions.head_height * (
        1.0 + realism_delta * 0.04 + stylization * 0.15
    )
    dome_scale = 1.0 + realism_delta * 0.04 + stylization * 0.28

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
        * (1.0 + realism_delta * 0.04 + stylization * 0.16),
        horizontal_overhang=dimensions.horizontal_overhang * overhang_scale,
        head_length=head_length,
        head_width=head_width,
        head_height=head_height,
        housing_profile_sections=max(
            4,
            min(
                9,
                4 + detail_tier + round(style.geometry_smoothness * 2),
            ),
        ),
        housing_radial_segments=max(
            10,
            min(
                48,
                round(
                    10
                    + detail_tier * 2
                    + 8 * style.geometry_smoothness
                    + 6 * style.polygon_density
                ),
            ),
        ),
        housing_top_drop=head_height
        * (0.025 + 0.012 * detail_tier + 0.025 * stylization),
        glass_dome_length=min(
            dimensions.glass_dome_length * head_scale,
            head_length * 0.80,
        ),
        glass_dome_width=min(
            head_width * (0.72 + 0.05 * style.detail_level),
            head_width * 0.80,
        ),
        glass_dome_height=dimensions.glass_dome_height * dome_scale,
        dome_profile_sections=max(
            4,
            min(
                10,
                4 + detail_tier + round(style.geometry_smoothness * 2),
            ),
        ),
        dome_radial_segments=max(
            10,
            min(
                48,
                round(
                    10
                    + detail_tier * 2
                    + 9 * style.geometry_smoothness
                    + 6 * style.polygon_density
                ),
            ),
        ),
        rim_width=max(
            0.010,
            head_width * (0.030 + 0.012 * style.detail_level),
        ),
        rim_height=max(
            0.010,
            head_height * (0.055 + 0.018 * style.detail_level),
        ),
        include_head_collar=detail_tier >= 1,
        rim_in_housing=detail_tier == 1,
        separate_head_rim=detail_tier >= 2,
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

    def add_axial_loft(self, stations, radial_segments):
        """Create a closed elliptical loft whose main axis follows X."""
        if len(stations) < 2 or radial_segments < 6:
            raise ValueError("An axial loft needs two stations and six sides.")
        if any(
            stations[index][0] >= stations[index + 1][0]
            for index in range(len(stations) - 1)
        ):
            raise ValueError("Axial-loft stations must increase along X.")

        vertices = []
        for x_value, center_z, half_width, vertical_radius in stations:
            if min(half_width, vertical_radius) <= 0.0:
                raise ValueError("Axial-loft radii must be positive.")
            for segment in range(radial_segments):
                angle = math.pi * 0.5 + math.tau * segment / radial_segments
                vertices.append(
                    (
                        x_value,
                        math.cos(angle) * half_width,
                        center_z + math.sin(angle) * vertical_radius,
                    )
                )

        faces = []
        for ring in range(len(stations) - 1):
            current = ring * radial_segments
            following_ring = (ring + 1) * radial_segments
            for segment in range(radial_segments):
                following = (segment + 1) % radial_segments
                faces.append(
                    (
                        current + segment,
                        current + following,
                        following_ring + following,
                        following_ring + segment,
                    )
                )

        back_center = len(vertices)
        vertices.append((stations[0][0], 0.0, stations[0][1]))
        front_center = len(vertices)
        vertices.append((stations[-1][0], 0.0, stations[-1][1]))
        front_ring = (len(stations) - 1) * radial_segments
        for segment in range(radial_segments):
            following = (segment + 1) % radial_segments
            faces.append((back_center, following, segment))
            faces.append(
                (front_center, front_ring + segment, front_ring + following)
            )
        self._append(vertices, faces)

    def add_elliptical_ring(
        self,
        center,
        outer_radii,
        inner_radii,
        height,
        segments,
    ):
        """Create a closed horizontal elliptical annular prism."""
        cx, cy, cz = center
        outer_x, outer_y = outer_radii
        inner_x, inner_y = inner_radii
        if (
            min(inner_x, inner_y, height) <= 0.0
            or outer_x <= inner_x
            or outer_y <= inner_y
            or segments < 8
        ):
            raise ValueError("Elliptical ring dimensions are invalid.")

        z0, z1 = cz - height * 0.5, cz + height * 0.5
        vertices = []
        for z_value in (z0, z1):
            for radii in (outer_radii, inner_radii):
                radius_x, radius_y = radii
                for segment in range(segments):
                    angle = math.tau * segment / segments
                    vertices.append(
                        (
                            cx + math.cos(angle) * radius_x,
                            cy + math.sin(angle) * radius_y,
                            z_value,
                        )
                    )

        bottom_outer = 0
        bottom_inner = segments
        top_outer = segments * 2
        top_inner = segments * 3
        faces = []
        for segment in range(segments):
            following = (segment + 1) % segments
            faces.append(
                (
                    bottom_outer + segment,
                    bottom_outer + following,
                    top_outer + following,
                    top_outer + segment,
                )
            )
            faces.append(
                (
                    bottom_inner + segment,
                    top_inner + segment,
                    top_inner + following,
                    bottom_inner + following,
                )
            )
            faces.append(
                (
                    top_outer + segment,
                    top_outer + following,
                    top_inner + following,
                    top_inner + segment,
                )
            )
            faces.append(
                (
                    bottom_outer + segment,
                    bottom_inner + segment,
                    bottom_inner + following,
                    bottom_outer + following,
                )
            )
        self._append(vertices, faces)


class BadStreetLampGenerator(BaseGenerator):
    """Generate an older multi-object curved municipal street lamp."""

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

    def _create_mesh_object(
        self,
        name,
        builder,
        collection,
        root,
        material_role,
        smooth=False,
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
        p3 = Vector((resolved.horizontal_overhang, 0.0, head_connection_z))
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
            radii.append(bottom_radius + (top_radius - bottom_radius) * factor)
        return tuple(points), tuple(radii), p3

    @staticmethod
    def _housing_stations(connection, resolved, total_height):
        back_x = connection.x - resolved.pole_top_diameter * 0.18
        stations = []
        for index in range(resolved.housing_profile_sections):
            factor = index / (resolved.housing_profile_sections - 1)
            bulge = math.sin(math.pi * factor) ** 0.65
            half_width = (
                resolved.head_width
                * 0.5
                * (0.58 + 0.42 * bulge)
                * (1.0 - 0.12 * factor)
            )
            vertical_radius = (
                resolved.head_height
                * 0.5
                * (0.62 + 0.38 * bulge)
                * (1.0 - 0.08 * factor)
            )
            top_z = total_height - resolved.housing_top_drop * factor**1.20
            stations.append(
                (
                    back_x + resolved.head_length * factor,
                    top_z - vertical_radius,
                    half_width,
                    vertical_radius,
                )
            )
        return tuple(stations)

    @staticmethod
    def _housing_bottom_at_factor(resolved, total_height, factor):
        bulge = math.sin(math.pi * factor) ** 0.65
        vertical_radius = (
            resolved.head_height
            * 0.5
            * (0.62 + 0.38 * bulge)
            * (1.0 - 0.08 * factor)
        )
        top_z = total_height - resolved.housing_top_drop * factor**1.20
        return top_z - vertical_radius * 2.0

    @staticmethod
    def _dome_stations(dome_center_x, dome_top_z, resolved):
        stations = []
        start_x = dome_center_x - resolved.glass_dome_length * 0.5
        for index in range(resolved.dome_profile_sections):
            factor = index / (resolved.dome_profile_sections - 1)
            envelope = 0.18 + 0.82 * math.sin(math.pi * factor) ** 0.68
            vertical_radius = (
                resolved.glass_dome_height
                * 0.60
                * (0.22 + 0.78 * math.sin(math.pi * factor) ** 0.72)
            )
            center_z = dome_top_z - resolved.glass_dome_height * (
                0.30 + 0.10 * envelope
            )
            stations.append(
                (
                    start_x + resolved.glass_dome_length * factor,
                    center_z,
                    resolved.glass_dome_width * 0.5 * envelope,
                    vertical_radius,
                )
            )
        return tuple(stations)

    def build_asset(self, context):
        """Build Bad-specific geometry for the generic lifecycle."""
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)
        dimensions = get_bad_street_lamp_dimensions(context)
        resolved = resolve_bad_street_lamp_style(style, dimensions)
        pole_points, pole_radii, connection = self._pole_path(
            dimensions,
            resolved,
        )
        housing_stations = self._housing_stations(
            connection,
            resolved,
            dimensions.total_height,
        )
        dome_factor = 0.60
        back_x = housing_stations[0][0]
        dome_center_x = back_x + resolved.head_length * dome_factor
        housing_bottom_z = self._housing_bottom_at_factor(
            resolved,
            dimensions.total_height,
            dome_factor,
        )
        dome_top_z = housing_bottom_z + resolved.head_height * 0.11
        dome_stations = self._dome_stations(
            dome_center_x,
            dome_top_z,
            resolved,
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
                MaterialRole.METAL_PRIMARY,
            )
            created_objects.append(base)
            self._add_bevel(base, resolved, 0.42)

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
                MaterialRole.METAL_PRIMARY,
                smooth=True,
            )
            created_objects.append(pole)
            self._add_bevel(pole, resolved, 0.14)

            if resolved.include_head_collar:
                collar_length = max(
                    resolved.pole_top_diameter * 0.78,
                    resolved.head_length * 0.10,
                )
                collar_start = Vector(connection) - Vector(
                    (collar_length * 0.72, 0.0, 0.0)
                )
                collar_end = Vector(connection) + Vector(
                    (collar_length * 0.28, 0.0, 0.0)
                )
                collar_radius = resolved.pole_top_diameter * 0.57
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
                    MaterialRole.METAL_DECORATIVE,
                    smooth=True,
                )
                created_objects.append(collar)
                self._add_bevel(collar, resolved, 0.10)

            ring_outer = (
                resolved.glass_dome_length * 0.5 + resolved.rim_width,
                resolved.glass_dome_width * 0.5 + resolved.rim_width,
            )
            ring_inner = (
                resolved.glass_dome_length * 0.5 - resolved.rim_width * 0.35,
                resolved.glass_dome_width * 0.5 - resolved.rim_width * 0.35,
            )
            ring_center = (
                dome_center_x,
                0.0,
                dome_top_z - resolved.rim_height * 0.30,
            )

            housing_builder = _BadStreetLampMeshBuilder()
            housing_builder.add_axial_loft(
                housing_stations,
                resolved.housing_radial_segments,
            )
            if resolved.rim_in_housing:
                housing_builder.add_elliptical_ring(
                    ring_center,
                    ring_outer,
                    ring_inner,
                    resolved.rim_height,
                    resolved.housing_radial_segments,
                )
            housing = self._create_mesh_object(
                "SM_BadStreetLamp_HeadHousing",
                housing_builder,
                collection,
                root,
                MaterialRole.METAL_PRIMARY,
                smooth=True,
            )
            created_objects.append(housing)
            self._add_bevel(housing, resolved, 0.16)

            if resolved.separate_head_rim:
                rim_builder = _BadStreetLampMeshBuilder()
                rim_builder.add_elliptical_ring(
                    ring_center,
                    ring_outer,
                    ring_inner,
                    resolved.rim_height,
                    resolved.housing_radial_segments,
                )
                rim = self._create_mesh_object(
                    "SM_BadStreetLamp_HeadRim",
                    rim_builder,
                    collection,
                    root,
                    MaterialRole.METAL_DECORATIVE,
                    smooth=True,
                )
                created_objects.append(rim)
                self._add_bevel(rim, resolved, 0.08)

            dome_builder = _BadStreetLampMeshBuilder()
            dome_builder.add_axial_loft(
                dome_stations,
                resolved.dome_radial_segments,
            )
            dome = self._create_mesh_object(
                "SM_BadStreetLamp_GlassDome",
                dome_builder,
                collection,
                root,
                MaterialRole.GLASS,
                smooth=True,
            )
            created_objects.append(dome)

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            root["blender_tool_curve_segments"] = resolved.curve_segments
            self.assign_materials(context, created_objects, style)
            return root
        except Exception:
            remove_objects(created_objects)
            raise
