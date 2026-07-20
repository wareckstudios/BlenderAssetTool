"""Canonical records for the orthogonal four-way modular-road intersection."""

from .contract import (
    ASPHALT_MATERIAL_ROLE,
    CONCRETE_MATERIAL_ROLE,
    CURBS_ROLE,
    ROAD_CONTRACT,
    ROAD_CONTRACT_VERSION,
    ROAD_MARKINGS_ROLE,
    ROAD_MARKING_MATERIAL_ROLE,
    ROAD_PROFILE_FAMILY_ID,
    ROAD_SURFACE_ROLE,
    SIDEWALKS_ROLE,
    SUPPORTED_PROFILE_OPTIONS,
    RoadProfileOptions,
    advance_marking_phase,
    bounded_marking_intervals,
    connection_profile_bands,
    intersection_connection_records,
    normalize_marking_phase,
    reverse_marking_phase,
)
from .intersection_geometry import rotate_xy


INTERSECTION_TYPE = "ORTHOGONAL_FOUR_WAY"
INTERSECTION_PIVOT_M = (0.0, 0.0, 0.0)
INTERSECTION_CONNECTOR_ORDER = ("NORTH", "EAST", "SOUTH", "WEST")


def intersection_components(options, markings=True):
    """Return the low-count semantic visible-component contract."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    values = [ROAD_SURFACE_ROLE]
    if options.sidewalks:
        values.append(SIDEWALKS_ROLE)
        if options.curbs:
            values.append(CURBS_ROLE)
    if markings:
        values.append(ROAD_MARKINGS_ROLE)
    return tuple(values)


def intersection_bounds(options, markings=True):
    """Return exact symmetric local bounds for the active profile."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    maximum_z = ROAD_CONTRACT.roadway_height_m
    if options.sidewalks:
        maximum_z = max(maximum_z, options.sidewalk_top_z_m)
    if markings:
        maximum_z = max(
            maximum_z,
            ROAD_CONTRACT.roadway_height_m
            + ROAD_CONTRACT.marking_surface_offset_m
            + ROAD_CONTRACT.marking_thickness_m,
        )
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    return ((-distance, -distance, 0.0), (distance, distance, maximum_z))


def intersection_profile_corner_radii(options):
    """Describe the nested radii of each active rounded side component."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    if not options.sidewalks:
        return ()
    radius = ROAD_CONTRACT.intersection_corner_radius_m
    curb_width = ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
    values = [
        {
            "component_role": SIDEWALKS_ROLE,
            "road_side_radius_m": radius - curb_width,
            "block_side_radius_m": (
                radius - curb_width - ROAD_CONTRACT.sidewalk_width_m
            ),
        }
    ]
    if options.curbs:
        values.append(
            {
                "component_role": CURBS_ROLE,
                "road_side_radius_m": radius,
                "block_side_radius_m": radius - ROAD_CONTRACT.curb_width_m,
            }
        )
    return tuple(values)


def intersection_collision_records(options):
    """Return the documented 9/21-body convex collision decomposition."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    half_width = ROAD_CONTRACT.roadway_width_m * 0.5
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    records = [
        {
            "label": "ROAD_CENTER",
            "points_xy": (
                (-half_width, -half_width),
                (half_width, -half_width),
                (half_width, half_width),
                (-half_width, half_width),
            ),
            "z_min_m": 0.0,
            "z_max_m": ROAD_CONTRACT.roadway_height_m,
        }
    ]
    north_arm = (
        (-half_width, half_width),
        (half_width, half_width),
        (half_width, distance),
        (-half_width, distance),
    )
    for label, turn in (("NORTH", 0), ("EAST", 3), ("SOUTH", 2), ("WEST", 1)):
        records.append(
            {
                "label": f"ROAD_ARM_{label}",
                "points_xy": tuple(rotate_xy(point, turn) for point in north_arm),
                "z_min_m": 0.0,
                "z_max_m": ROAD_CONTRACT.roadway_height_m,
            }
        )
    center = half_width + ROAD_CONTRACT.intersection_corner_radius_m
    road_corner = (
        (half_width, half_width),
        (half_width, center),
        (center, half_width),
    )
    for quadrant, turn in (("NE", 0), ("SE", 3), ("SW", 2), ("NW", 1)):
        records.append(
            {
                "label": f"ROAD_CORNER_{quadrant}",
                "points_xy": tuple(rotate_xy(point, turn) for point in road_corner),
                "z_min_m": 0.0,
                "z_max_m": ROAD_CONTRACT.roadway_height_m,
            }
        )
    if not options.sidewalks:
        return tuple(records)

    total_width = ROAD_CONTRACT.sidewalk_width_m + (
        ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
    )
    outer = half_width + total_width
    canonical = (
        (
            "NORTH_SIDE",
            ((half_width, center), (outer, center), (outer, distance), (half_width, distance)),
        ),
        (
            "EAST_SIDE",
            ((center, half_width), (distance, half_width), (distance, outer), (center, outer)),
        ),
        (
            "CORNER",
            ((half_width, center), (center, half_width), (center, outer), (outer, center)),
        ),
    )
    for quadrant, turn in (("NE", 0), ("SE", 3), ("SW", 2), ("NW", 1)):
        for suffix, points in canonical:
            records.append(
                {
                    "label": f"SIDE_{quadrant}_{suffix}",
                    "points_xy": tuple(rotate_xy(point, turn) for point in points),
                    "z_min_m": 0.0,
                    "z_max_m": options.sidewalk_top_z_m,
                }
            )
    return tuple(records)


def _connection_manifest(options):
    values = []
    for connection in intersection_connection_records(options):
        record = connection.as_dict()
        record["inward_direction"] = [
            -value for value in connection.outward_direction
        ]
        record["tangent_axis"] = list(connection.outward_direction)
        values.append(record)
    return values


def road_intersection_manifest_data(parameters):
    """Build additive intersection data through the asset-neutral manifest hook."""
    values = dict(parameters or {})
    options = RoadProfileOptions(
        bool(values.get("sidewalks", True)),
        bool(values.get("curbs", True)),
    )
    markings = bool(values.get("road_markings", True))
    phase = normalize_marking_phase(values.get("marking_phase_m", 0.0))
    inward_phase = reverse_marking_phase(phase)
    minimum, maximum = intersection_bounds(options, markings)
    collision = intersection_collision_records(options)
    path_length = ROAD_CONTRACT.intersection_marking_path_length_m
    return {
        "asset_type": "road_intersection",
        "contract_version": ROAD_CONTRACT_VERSION,
        "road_profile_family_id": ROAD_PROFILE_FAMILY_ID,
        "profile_id": options.identifier,
        "intersection_type": INTERSECTION_TYPE,
        "measurements": ROAD_CONTRACT.measurements(),
        "profile_options": {**options.as_dict(), "road_markings": markings},
        "module_grid_m": ROAD_CONTRACT.module_grid_m,
        "axes": {"up": ROAD_CONTRACT.local_up_axis, "rotation_axis": "+Z"},
        "pivot": {
            "contract": "intersection_geometric_center_ground_grid",
            "local_position_m": list(INTERSECTION_PIVOT_M),
        },
        "connector_distance_m": ROAD_CONTRACT.intersection_connector_distance_m,
        "arm_angle_degrees": ROAD_CONTRACT.intersection_arm_angle_degrees,
        "connector_order": list(INTERSECTION_CONNECTOR_ORDER),
        "connections": _connection_manifest(options),
        "connection_profile_bands": connection_profile_bands(options),
        "corner_radius_m": ROAD_CONTRACT.intersection_corner_radius_m,
        "corner_profile_radii": list(intersection_profile_corner_radii(options)),
        "marking_exclusion_half_extent_m": (
            ROAD_CONTRACT.intersection_marking_exclusion_half_extent_m
        ),
        "roadway_height_m": ROAD_CONTRACT.roadway_height_m,
        "symmetry": {
            "type": "fourfold_rotational",
            "order": ROAD_CONTRACT.intersection_symmetry_order,
            "step_degrees": ROAD_CONTRACT.intersection_arm_angle_degrees,
            "center_m": list(INTERSECTION_PIVOT_M),
        },
        "bounds": {"min_m": list(minimum), "max_m": list(maximum)},
        "components": list(intersection_components(options, markings)),
        "component_material_roles": {
            ROAD_SURFACE_ROLE: ASPHALT_MATERIAL_ROLE,
            SIDEWALKS_ROLE: CONCRETE_MATERIAL_ROLE,
            CURBS_ROLE: CONCRETE_MATERIAL_ROLE,
            ROAD_MARKINGS_ROLE: ROAD_MARKING_MATERIAL_ROLE,
        },
        "material_roles": list(ROAD_CONTRACT.material_slot_order),
        "material_slot_order": list(ROAD_CONTRACT.material_slot_order),
        "markings": {
            "enabled": markings,
            "strategy": "four_open_connector_phased_arm_groups",
            "dash_length_m": ROAD_CONTRACT.marking_dash_length_m,
            "gap_length_m": ROAD_CONTRACT.marking_gap_length_m,
            "period_m": ROAD_CONTRACT.marking_period_m,
            "width_m": ROAD_CONTRACT.marking_width_m,
            "surface_offset_m": ROAD_CONTRACT.marking_surface_offset_m,
            "thickness_m": ROAD_CONTRACT.marking_thickness_m,
            "phase_at_each_connector_m": phase,
            "inward_phase_at_each_connector_m": inward_phase,
            "phase_at_exclusion_boundary_m": advance_marking_phase(
                inward_phase,
                path_length,
            ),
            "phase_semantics": (
                "network_phase_in_connector_outward_direction; "
                "reflected_for_distance_toward_center"
            ),
            "exclusion_boundary_m": path_length,
            "minimum_clipped_fragment_m": (
                ROAD_CONTRACT.intersection_minimum_marking_fragment_m
            ),
            "lod0_arm_intervals_m": [
                list(value)
                for value in bounded_marking_intervals(path_length, 0, inward_phase)
            ],
        },
        "collision": {
            "strategy": "nine_roadway_prisms_plus_three_side_prisms_per_corner",
            "roadway_body_count": 9,
            "side_body_count": len(collision) - 9,
            "ucx_body_count": len(collision),
            "maximum_ucx_body_count": ROAD_CONTRACT.intersection_collision_max_bodies,
            "profile_dependent": True,
            "fourfold_symmetric": True,
            "lod_independent": True,
        },
        "lod": {
            "native_levels": [1, 2, 3],
            "corner_segment_counts": {
                f"LOD{index}": count
                for index, count in enumerate(ROAD_CONTRACT.intersection_corner_lod_segments)
            },
            "road_arm_segment_counts": {
                f"LOD{index}": count
                for index, count in enumerate(ROAD_CONTRACT.intersection_road_lod_arm_segments)
            },
            "connector_cross_sections_protected": True,
            "fourfold_symmetry_protected": True,
            "marking_strategy": {
                "LOD0": "full_bounded_arm_dashes",
                "LOD1": "full_bounded_arm_dashes",
                "LOD2": "alternate_bounded_arm_dashes",
                "LOD3": "single_arm_dash_rotated_fourfold",
            },
            "collision_independent": True,
        },
        "supported_profile_options": [
            {"profile_id": item.identifier, **item.as_dict()}
            for item in SUPPORTED_PROFILE_OPTIONS
        ],
        "numeric_tolerances": ROAD_CONTRACT.tolerances(),
        "runtime_metadata_location": "asset_contract_and_parent_manifest",
    }
