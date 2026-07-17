"""Procedural geometry for the grounded-stylized Classic Street Lamp."""

from dataclasses import dataclass
import math

import bmesh
import bpy

from .base_generator import BaseGenerator
from ..materials.material_roles import MaterialRole, set_material_role
from ..properties.classic_street_lamp_properties import (
    ClassicStreetLampDimensions,
    get_classic_street_lamp_dimensions,
)
from ..styles.style_config import StyleConfig
from ..utils.collection_utils import remove_objects


CLASSIC_STREET_LAMP_GENERATOR_ID = "classic_street_lamp"
CLASSIC_STREET_LAMP_ROOT_NAME = "SM_ClassicStreetLamp_Root"
CLASSIC_STREET_LAMP_BEVEL_NAME = "BlenderTool_ClassicStreetLamp_Bevel"


@dataclass(frozen=True)
class ResolvedClassicStreetLampStyle:
    """Centralized construction choices derived from shared style values."""

    detail_tier: int
    base_width: float
    pole_bottom_diameter: float
    mid_pole_diameter: float
    pole_top_diameter: float
    lower_reinforcement_height: float
    upper_reinforcement_height: float
    pole_transition_length: float
    pole_sides: int
    round_segments: int
    head_length: float
    head_width: float
    head_height: float
    head_overhang: float
    head_profile_sections: int
    head_width_taper: float
    head_tip_taper: float
    head_top_curve: float
    head_underbody_drop: float
    head_rear_bulk: float
    adapter_height: float
    separate_adapter: bool
    panel_length: float
    panel_width: float
    panel_bezel_width: float
    panel_housing_depth: float
    panel_inset_depth: float
    panel_has_bezel: bool
    separate_light_housing: bool
    include_head_seam: bool
    fastener_count: int
    base_profile_tier: int
    bevel_width: float
    bevel_segments: int
    bevel_profile: float


def resolve_classic_street_lamp_style(style, dimensions):
    """Translate shared style values into Classic lamp construction controls.

    detail_level selects optional construction parts and profile complexity;
    proportion_realism controls pole slenderness, taper, and head scale;
    shape_exaggeration enlarges the base/head silhouette and head curvature;
    bevel values control scale-aware edge treatment; geometry_smoothness and
    polygon_density control profile and radial resolution; edge_sharpness
    controls the bevel profile. Preset names are deliberately not inspected.
    """
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(dimensions, ClassicStreetLampDimensions):
        raise TypeError(
            "dimensions must be a ClassicStreetLampDimensions snapshot."
        )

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
    pole_scale = 1.0 + realism_delta * 0.22
    pole_top_scale = pole_scale * (
        1.0 + realism_delta * 0.05
    )
    head_scale = 1.0 + realism_delta * 0.10 + stylization * 0.40
    base_scale = 1.0 + realism_delta * 0.10 + stylization * 0.35

    head_length = dimensions.head_length * head_scale
    head_width = dimensions.head_width * (
        1.0 + realism_delta * 0.06 + stylization * 0.32
    )
    head_height = dimensions.head_height * (
        1.0 + realism_delta * 0.05 + stylization * 0.22
    )
    underbody_ratio = (0.080, 0.190, 0.300)[detail_tier] + 0.08 * stylization
    asset_scale = dimensions.total_height / 5.8
    scaled_bevel = style.bevel_width * asset_scale * 0.45
    bevel_cap = min(dimensions.pole_top_diameter, dimensions.head_height) * 0.25

    return ResolvedClassicStreetLampStyle(
        detail_tier=detail_tier,
        base_width=dimensions.base_width * base_scale,
        pole_bottom_diameter=dimensions.pole_bottom_diameter * pole_scale,
        mid_pole_diameter=(
            dimensions.pole_top_diameter * pole_top_scale
            + (
                dimensions.pole_bottom_diameter * pole_scale
                - dimensions.pole_top_diameter * pole_top_scale
            )
            * 0.35
        ),
        pole_top_diameter=dimensions.pole_top_diameter * pole_top_scale,
        lower_reinforcement_height=dimensions.total_height
        * (0.095 + 0.018 * style.detail_level),
        upper_reinforcement_height=max(
            head_height * (1.35 + 0.25 * style.detail_level),
            dimensions.total_height * 0.050,
        ),
        pole_transition_length=max(
            0.10 * asset_scale,
            dimensions.total_height
            * (0.018 + 0.006 * style.geometry_smoothness),
        ),
        pole_sides=max(
            8,
            min(
                48,
                round(
                    dimensions.pole_sides
                    * (
                        0.70
                        + 0.65 * style.polygon_density
                        + 0.15 * style.geometry_smoothness
                    )
                ),
            ),
        ),
        round_segments=max(
            8,
            min(
                48,
                round(
                    8
                    + 10 * style.geometry_smoothness
                    + 5 * style.polygon_density
                ),
            ),
        ),
        head_length=head_length,
        head_width=head_width,
        head_height=head_height,
        head_overhang=dimensions.head_overhang * head_scale,
        head_profile_sections=max(
            3,
            min(
                9,
                3 + detail_tier + round(style.geometry_smoothness * 2),
            ),
        ),
        head_width_taper=(0.20, 0.18, 0.15)[detail_tier],
        head_tip_taper=(0.24, 0.30, 0.34)[detail_tier],
        head_top_curve=head_height
        * (0.075 + 0.025 * detail_tier + 0.04 * stylization),
        head_underbody_drop=head_height * underbody_ratio,
        head_rear_bulk=head_height
        * ((0.10, 0.15, 0.18)[detail_tier] + 0.05 * stylization),
        adapter_height=head_height * (0.95 + 0.35 * style.detail_level),
        separate_adapter=detail_tier >= 1,
        panel_length=min(
            dimensions.light_panel_length * head_scale,
            head_length * 0.78,
        ),
        panel_width=min(
            dimensions.light_panel_width
            * (1.0 + realism_delta * 0.04 + stylization * 0.18),
            head_width * 0.76,
        ),
        panel_bezel_width=max(
            0.010,
            dimensions.light_panel_width * (0.055 + 0.025 * style.detail_level),
        ),
        panel_housing_depth=head_height
        * (0.10 + 0.055 * style.detail_level),
        panel_inset_depth=max(
            0.003,
            head_height * (0.022 + 0.012 * style.detail_level),
        ),
        panel_has_bezel=detail_tier >= 1,
        separate_light_housing=detail_tier >= 2,
        include_head_seam=detail_tier >= 2,
        fastener_count=4 if detail_tier >= 2 else 0,
        base_profile_tier=detail_tier,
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


class _MeshBuilder:
    """Accumulate closed mesh primitives using only Blender's data API."""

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

    def add_contoured_head(self, stations):
        """Loft a crowned ten-point housing cross-section along X."""
        if len(stations) < 2:
            raise ValueError("A contoured head needs at least two stations.")
        if any(
            stations[index][0] >= stations[index + 1][0]
            for index in range(len(stations) - 1)
        ):
            raise ValueError("Head-profile stations must increase along X.")

        vertices = []
        for (
            x_value,
            bottom_z,
            top_z,
            half_width,
            bottom_half_width,
            top_half_width,
            lower_round,
            side_round,
        ) in stations:
            height = top_z - bottom_z
            if (
                height <= 0.0
                or min(half_width, bottom_half_width, top_half_width) <= 0.0
                or max(bottom_half_width, top_half_width) >= half_width
                or min(lower_round, side_round) <= 0.0
            ):
                raise ValueError("Head-profile station dimensions are invalid.")
            vertices.extend(
                (
                    (x_value, -bottom_half_width, bottom_z),
                    (x_value, -half_width * 0.92, bottom_z + lower_round),
                    (x_value, -half_width, bottom_z + side_round),
                    (x_value, -half_width * 0.94, top_z - side_round),
                    (x_value, -top_half_width, top_z),
                    (x_value, top_half_width, top_z),
                    (x_value, half_width * 0.94, top_z - side_round),
                    (x_value, half_width, bottom_z + side_round),
                    (x_value, half_width * 0.92, bottom_z + lower_round),
                    (x_value, bottom_half_width, bottom_z),
                )
            )

        ring_size = 10
        faces = []
        for station in range(len(stations) - 1):
            current = station * ring_size
            following_ring = (station + 1) * ring_size
            for index in range(ring_size):
                following = (index + 1) % ring_size
                faces.append(
                    (
                        current + index,
                        current + following,
                        following_ring + following,
                        following_ring + index,
                    )
                )
        faces.append(tuple(reversed(range(ring_size))))
        final = (len(stations) - 1) * ring_size
        faces.append(tuple(final + index for index in range(ring_size)))
        self._append(vertices, faces)


class ClassicStreetLampGenerator(BaseGenerator):
    """Generate a multi-object Classic Street Lamp."""

    generator_id = CLASSIC_STREET_LAMP_GENERATOR_ID

    def _create_root(self, collection):
        root = bpy.data.objects.new(CLASSIC_STREET_LAMP_ROOT_NAME, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.30
        root["blender_tool_asset_type"] = CLASSIC_STREET_LAMP_GENERATOR_ID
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

            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = root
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
        modifier = obj.modifiers.new(CLASSIC_STREET_LAMP_BEVEL_NAME, "BEVEL")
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
                (radius, height * 0.24),
                (radius * 0.88, height * 0.36),
                (radius * 0.78, height * 0.72),
                (max(pole_radius * 1.24, radius * 0.58), height),
            )
        if resolved.base_profile_tier == 1:
            return (
                (radius, 0.0),
                (radius, height * 0.24),
                (radius * 0.93, height * 0.34),
                (radius * 0.84, height * 0.48),
                (radius * 0.72, height * 0.74),
                (max(pole_radius * 1.22, radius * 0.54), height),
            )
        return (
            (radius, 0.0),
            (radius, height * 0.20),
            (radius * 0.95, height * 0.29),
            (radius * 0.88, height * 0.40),
            (radius * 0.80, height * 0.54),
            (radius * 0.70, height * 0.76),
            (max(pole_radius * 1.20, radius * 0.52), height),
        )

    @staticmethod
    def _head_stations(dimensions, resolved):
        back_x = resolved.head_overhang - resolved.head_length
        stations = []
        for index in range(resolved.head_profile_sections):
            factor = index / (resolved.head_profile_sections - 1)
            x_value = back_x + resolved.head_length * factor
            top_z = dimensions.total_height - resolved.head_top_curve * factor**1.35
            lower_curve = math.sin(math.pi * factor) ** 1.35
            rear_bulk = resolved.head_rear_bulk * (1.0 - factor) ** 1.70
            bottom_z = (
                top_z
                - resolved.head_height
                * (1.0 - resolved.head_tip_taper * factor)
                - resolved.head_underbody_drop * lower_curve
                - rear_bulk
            )
            half_width = (
                resolved.head_width
                * 0.5
                * (1.0 - resolved.head_width_taper * factor)
            )
            height = top_z - bottom_z
            bottom_half_width = half_width * (0.64 + 0.05 * factor)
            top_half_width = half_width * (0.66 - 0.05 * factor)
            stations.append(
                (
                    x_value,
                    bottom_z,
                    top_z,
                    half_width,
                    bottom_half_width,
                    top_half_width,
                    height * 0.11,
                    height * 0.23,
                )
            )
        return tuple(stations)

    @staticmethod
    def _profile_at_factor(dimensions, resolved, factor):
        top_z = dimensions.total_height - resolved.head_top_curve * factor**1.35
        bottom_z = (
            top_z
            - resolved.head_height
            * (1.0 - resolved.head_tip_taper * factor)
            - resolved.head_underbody_drop
            * math.sin(math.pi * factor) ** 1.35
            - resolved.head_rear_bulk * (1.0 - factor) ** 1.70
        )
        half_width = (
            resolved.head_width
            * 0.5
            * (1.0 - resolved.head_width_taper * factor)
        )
        return bottom_z, top_z, half_width

    def build_asset(self, context):
        """Build Classic-specific geometry for the generic lifecycle."""
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)
        dimensions = get_classic_street_lamp_dimensions(context)
        resolved = resolve_classic_street_lamp_style(style, dimensions)
        stations = self._head_stations(dimensions, resolved)

        back_x = resolved.head_overhang - resolved.head_length
        pole_factor = max(0.0, min(1.0, -back_x / resolved.head_length))
        head_bottom_at_pole, _head_top_at_pole, _half_width = self._profile_at_factor(
            dimensions,
            resolved,
            pole_factor,
        )
        adapter_top_z = head_bottom_at_pole + resolved.head_height * 0.34
        adapter_bottom_z = adapter_top_z - resolved.adapter_height
        if adapter_bottom_z <= dimensions.base_height + 1.0:
            raise ValueError("Selected dimensions leave insufficient height for the pole.")

        created_objects = []
        try:
            root = self._create_root(collection)
            created_objects.append(root)

            base_builder = _MeshBuilder()
            base_builder.add_revolved_profile(
                self._base_profile(dimensions, resolved),
                resolved.round_segments,
            )
            base = self._create_mesh_object(
                "SM_ClassicStreetLamp_Base",
                base_builder,
                collection,
                root,
                MaterialRole.METAL_PRIMARY,
            )
            created_objects.append(base)
            self._add_bevel(base, resolved, 0.55)

            pole_builder = _MeshBuilder()
            bottom_radius = resolved.pole_bottom_diameter * 0.5
            mid_radius = resolved.mid_pole_diameter * 0.5
            top_radius = resolved.pole_top_diameter * 0.5
            lower_zone_end = (
                dimensions.base_height + resolved.lower_reinforcement_height
            )
            lower_transition_end = (
                lower_zone_end + resolved.pole_transition_length
            )
            upper_transition_start = (
                adapter_bottom_z
                - resolved.upper_reinforcement_height
                - resolved.pole_transition_length
            )
            upper_zone_start = (
                adapter_bottom_z - resolved.upper_reinforcement_height
            )
            if upper_transition_start <= lower_transition_end + 0.50:
                raise ValueError(
                    "Selected dimensions leave insufficient room for pole zones."
                )
            common_pole_profile = (
                (bottom_radius * 1.08, dimensions.base_height * 0.82),
                (bottom_radius * 1.08, dimensions.base_height * 0.98),
                (
                    bottom_radius,
                    dimensions.base_height
                    + resolved.lower_reinforcement_height * 0.58,
                ),
                (mid_radius * 1.06, lower_zone_end),
                (mid_radius, lower_transition_end),
                (mid_radius, upper_transition_start),
                (top_radius * 1.12, upper_zone_start),
            )
            if resolved.separate_adapter:
                pole_profile = common_pole_profile + (
                    (top_radius * 1.16, adapter_bottom_z + 0.025),
                )
            else:
                pole_profile = common_pole_profile + (
                    (top_radius * 1.16, adapter_bottom_z),
                    (
                        top_radius * 1.24,
                        adapter_top_z - resolved.adapter_height * 0.38,
                    ),
                    (resolved.head_width * 0.20, adapter_top_z),
                )
            pole_builder.add_revolved_profile(pole_profile, resolved.pole_sides)
            pole = self._create_mesh_object(
                "SM_ClassicStreetLamp_Pole",
                pole_builder,
                collection,
                root,
                MaterialRole.METAL_PRIMARY,
            )
            created_objects.append(pole)
            self._add_bevel(pole, resolved, 0.22)

            if resolved.separate_adapter:
                adapter_builder = _MeshBuilder()
                adapter_radius = resolved.head_width * 0.22
                if resolved.detail_tier == 1:
                    adapter_profile = (
                        (top_radius * 1.14, adapter_bottom_z),
                        (
                            top_radius * 1.20,
                            adapter_bottom_z + resolved.adapter_height * 0.22,
                        ),
                        (
                            adapter_radius * 0.80,
                            adapter_bottom_z + resolved.adapter_height * 0.55,
                        ),
                        (
                            adapter_radius * 0.98,
                            adapter_top_z - resolved.adapter_height * 0.18,
                        ),
                        (adapter_radius, adapter_top_z),
                    )
                else:
                    adapter_profile = (
                        (top_radius * 1.12, adapter_bottom_z),
                        (
                            top_radius * 1.22,
                            adapter_bottom_z + resolved.adapter_height * 0.16,
                        ),
                        (
                            adapter_radius * 0.70,
                            adapter_bottom_z + resolved.adapter_height * 0.40,
                        ),
                        (
                            adapter_radius * 0.84,
                            adapter_bottom_z + resolved.adapter_height * 0.66,
                        ),
                        (
                            adapter_radius * 0.96,
                            adapter_top_z - resolved.adapter_height * 0.18,
                        ),
                        (adapter_radius, adapter_top_z),
                    )
                adapter_builder.add_revolved_profile(
                    adapter_profile,
                    resolved.round_segments,
                )
                adapter = self._create_mesh_object(
                    "SM_ClassicStreetLamp_Adapter",
                    adapter_builder,
                    collection,
                    root,
                    MaterialRole.METAL_DECORATIVE,
                )
                created_objects.append(adapter)
                self._add_bevel(adapter, resolved, 0.34)

            head_builder = _MeshBuilder()
            head_builder.add_contoured_head(stations)
            head = self._create_mesh_object(
                "SM_ClassicStreetLamp_Head",
                head_builder,
                collection,
                root,
                MaterialRole.METAL_PRIMARY,
            )
            created_objects.append(head)
            self._add_bevel(head, resolved, 0.48)

            panel_factor = 0.58
            panel_center_x = back_x + resolved.head_length * panel_factor
            head_bottom_z, _panel_top_z, _panel_half_width = self._profile_at_factor(
                dimensions,
                resolved,
                panel_factor,
            )
            housing_top_z = head_bottom_z + resolved.head_height * 0.025
            housing_bottom_z = housing_top_z - resolved.panel_housing_depth
            panel_thickness = max(0.006, resolved.head_height * 0.045)
            panel_center_z = (
                housing_bottom_z
                + resolved.panel_inset_depth
                + panel_thickness * 0.5
            )

            if resolved.separate_light_housing:
                housing_builder = _MeshBuilder()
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
                    "SM_ClassicStreetLamp_LightHousing",
                    housing_builder,
                    collection,
                    root,
                    MaterialRole.METAL_DECORATIVE,
                )
                created_objects.append(housing)
                self._add_bevel(housing, resolved, 0.18)

            panel_builder = _MeshBuilder()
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
                panel_center_z = head_bottom_z - panel_thickness * 0.30
            panel_builder.add_box(
                (panel_center_x, 0.0, panel_center_z),
                (
                    resolved.panel_length,
                    resolved.panel_width,
                    panel_thickness,
                ),
            )
            light_panel = self._create_mesh_object(
                "SM_ClassicStreetLamp_LightPanel",
                panel_builder,
                collection,
                root,
                MaterialRole.LIGHT_SOURCE,
            )
            created_objects.append(light_panel)
            self._add_bevel(light_panel, resolved, 0.12)

            if resolved.include_head_seam:
                seam_factor = 0.24
                seam_x = back_x + resolved.head_length * seam_factor
                seam_bottom, seam_top, seam_half_width = self._profile_at_factor(
                    dimensions,
                    resolved,
                    seam_factor,
                )
                seam_height = (seam_top - seam_bottom) * 0.72
                seam_builder = _MeshBuilder()
                seam_builder.add_box(
                    (seam_x, 0.0, (seam_top + seam_bottom) * 0.5),
                    (
                        max(0.010, resolved.bevel_width * 0.65),
                        seam_half_width * 2.03,
                        seam_height,
                    ),
                )
                seam = self._create_mesh_object(
                    "SM_ClassicStreetLamp_HeadSeam",
                    seam_builder,
                    collection,
                    root,
                    MaterialRole.METAL_DECORATIVE,
                )
                created_objects.append(seam)
                self._add_bevel(seam, resolved, 0.10)

            if resolved.fastener_count:
                fastener_builder = _MeshBuilder()
                fastener_radius = max(0.012, resolved.pole_bottom_diameter * 0.095)
                fastener_height = max(0.012, dimensions.base_height * 0.09)
                fastener_distance = resolved.base_width * 0.31
                for index in range(resolved.fastener_count):
                    angle = math.tau * index / resolved.fastener_count
                    fastener_builder.add_revolved_profile(
                        (
                            (fastener_radius, dimensions.base_height * 0.70),
                            (
                                fastener_radius,
                                dimensions.base_height * 0.70 + fastener_height,
                            ),
                        ),
                        max(8, resolved.round_segments // 2),
                        center_x=math.cos(angle) * fastener_distance,
                        center_y=math.sin(angle) * fastener_distance,
                    )
                fasteners = self._create_mesh_object(
                    "SM_ClassicStreetLamp_Fasteners",
                    fastener_builder,
                    collection,
                    root,
                    MaterialRole.METAL_DECORATIVE,
                )
                created_objects.append(fasteners)
                self._add_bevel(fasteners, resolved, 0.10)

            root["blender_tool_part_count"] = len(created_objects) - 1
            root["blender_tool_style_detail_tier"] = resolved.detail_tier
            self.assign_materials(context, created_objects, style)
            return root
        except Exception:
            remove_objects(created_objects)
            raise
