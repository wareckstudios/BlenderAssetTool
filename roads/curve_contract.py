"""Canonical 90-degree road-curve records built on the shared V1 contract."""

from .arc_geometry import offset_radius
from .contract import (
    ROAD_CONTRACT,
    ROAD_CONTRACT_VERSION,
    ROAD_MARKINGS_ROLE,
    ROAD_MARKING_MATERIAL_ROLE,
    ROAD_PROFILE_FAMILY_ID,
    SUPPORTED_PROFILE_OPTIONS,
    RoadProfileOptions,
    advance_marking_phase,
    collision_profile_bands,
    connection_profile_bands,
    curve_connection_records,
    marking_intervals,
    normalize_marking_phase,
    profile_bands,
)


def curve_bounds(options, markings=True):
    """Return exact analytic local bounds for one active curve profile."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    bands = profile_bands(options)
    minimum_lateral = min(band.lateral_min_m for band in bands)
    maximum_z = max(band.z_max_m for band in bands)
    if markings:
        maximum_z = max(
            maximum_z,
            ROAD_CONTRACT.roadway_height_m
            + ROAD_CONTRACT.marking_surface_offset_m
            + ROAD_CONTRACT.marking_thickness_m,
        )
    radius = ROAD_CONTRACT.curve_centerline_radius_m
    return (
        (minimum_lateral, 0.0, 0.0),
        (radius, radius - minimum_lateral, maximum_z),
    )


def curve_profile_radii(options):
    """Return inner/outer circle radii for every active structural band."""
    return tuple(
        {
            "component_role": band.role,
            "inner_radius_m": offset_radius(band.lateral_max_m),
            "outer_radius_m": offset_radius(band.lateral_min_m),
            "z_min_m": band.z_min_m,
            "z_max_m": band.z_max_m,
            "material_role": band.material_role,
        }
        for band in profile_bands(options)
    )


def curve_collision_records(options):
    """Return deterministic band/interval records for convex UCX prisms."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    segment_count = ROAD_CONTRACT.curve_collision_segments
    length = ROAD_CONTRACT.curve_arc_length_m
    step = length / segment_count
    return tuple(
        {
            "label": f"{band.role}_{index:02d}",
            "band": band,
            "start_distance_m": index * step,
            "end_distance_m": (index + 1) * step,
        }
        for band in collision_profile_bands(options)
        for index in range(segment_count)
    )


def road_curve_manifest_data(parameters):
    """Build additive curve data through the asset-neutral manifest hook."""
    values = dict(parameters or {})
    options = RoadProfileOptions(
        bool(values.get("sidewalks", True)),
        bool(values.get("curbs", True)),
    )
    markings = bool(values.get("road_markings", True))
    phase = normalize_marking_phase(values.get("marking_phase_m", 0.0))
    length = ROAD_CONTRACT.curve_arc_length_m
    minimum, maximum = curve_bounds(options, markings)
    collision_records = curve_collision_records(options)
    return {
        "asset_type": "road_curve",
        "contract_version": ROAD_CONTRACT_VERSION,
        "road_profile_family_id": ROAD_PROFILE_FAMILY_ID,
        "profile_id": options.identifier,
        "measurements": ROAD_CONTRACT.measurements(),
        "profile_options": {**options.as_dict(), "road_markings": markings},
        "module_grid_m": ROAD_CONTRACT.module_grid_m,
        "axes": {
            "forward": ROAD_CONTRACT.local_forward_axis,
            "up": ROAD_CONTRACT.local_up_axis,
            "rotation_axis": "+Z",
        },
        "pivot": {
            "contract": ROAD_CONTRACT.pivot_contract,
            "local_position_m": [0.0, 0.0, 0.0],
        },
        "curve": {
            "turn": "RIGHT",
            "angle_degrees": ROAD_CONTRACT.curve_angle_degrees,
            "centerline_radius_m": ROAD_CONTRACT.curve_centerline_radius_m,
            "arc_length_m": length,
            "center_m": list(ROAD_CONTRACT.curve_center_m),
            "start_tangent": [0.0, 1.0, 0.0],
            "end_tangent": [1.0, 0.0, 0.0],
        },
        "connections": [
            connection.as_dict() for connection in curve_connection_records(options)
        ],
        "connection_profile_bands": connection_profile_bands(options),
        "profile_radii": list(curve_profile_radii(options)),
        "bounds": {"min_m": list(minimum), "max_m": list(maximum)},
        "components": [band.role for band in profile_bands(options)]
        + ([ROAD_MARKINGS_ROLE] if markings else []),
        "material_roles": list(ROAD_CONTRACT.material_slot_order),
        "material_slot_order": list(ROAD_CONTRACT.material_slot_order),
        "markings": {
            "enabled": markings,
            "strategy": "distance_phased_arc_dashes",
            "dash_length_m": ROAD_CONTRACT.marking_dash_length_m,
            "gap_length_m": ROAD_CONTRACT.marking_gap_length_m,
            "period_m": ROAD_CONTRACT.marking_period_m,
            "width_m": ROAD_CONTRACT.marking_width_m,
            "surface_offset_m": ROAD_CONTRACT.marking_surface_offset_m,
            "thickness_m": ROAD_CONTRACT.marking_thickness_m,
            "phase_at_start_m": phase,
            "phase_at_end_m": advance_marking_phase(phase, length),
            "phase_semantics": "cumulative_centerline_distance_modulo_period",
            "lod0_intervals_m": [list(value) for value in marking_intervals(length, 0, phase)],
        },
        "collision": {
            "strategy": "convex_arc_segment_prisms",
            "segments_per_active_band": ROAD_CONTRACT.curve_collision_segments,
            "active_band_count": len(collision_profile_bands(options)),
            "ucx_body_count": len(collision_records),
            "maximum_ucx_body_count": (
                ROAD_CONTRACT.curve_collision_segments * 3
            ),
            "lod_independent": True,
        },
        "lod": {
            "native_levels": [1, 2, 3],
            "segment_counts": {
                f"LOD{index}": value
                for index, value in enumerate(ROAD_CONTRACT.curve_lod_segments)
            },
            "connector_cross_sections_analytic": True,
            "marking_strategy": {
                "LOD0": "full_distance_phased_dashes",
                "LOD1": "full_distance_phased_dashes",
                "LOD2": "alternate_distance_phased_dashes",
                "LOD3": "single_nearest_center_dash",
            },
            "collision_independent": True,
        },
        "supported_profile_options": [
            {"profile_id": item.identifier, **item.as_dict()}
            for item in SUPPORTED_PROFILE_OPTIONS
        ],
        "numeric_tolerances": ROAD_CONTRACT.tolerances(),
        "runtime_metadata_location": "parent_manifest",
    }
