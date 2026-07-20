"""Immutable V1 contract shared by every modular BlenderTool road asset."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType


ROAD_CONTRACT_VERSION = 1
ROAD_PROFILE_FAMILY_ID = "bt_road_two_lane_v1"

ROAD_SURFACE_ROLE = "ROAD_SURFACE"
SIDEWALK_LEFT_ROLE = "SIDEWALK_LEFT"
SIDEWALK_RIGHT_ROLE = "SIDEWALK_RIGHT"
CURB_LEFT_ROLE = "CURB_LEFT"
CURB_RIGHT_ROLE = "CURB_RIGHT"
SIDEWALKS_ROLE = "SIDEWALKS"
CURBS_ROLE = "CURBS"
ROAD_MARKINGS_ROLE = "ROAD_MARKINGS"

ASPHALT_MATERIAL_ROLE = "ASPHALT"
CONCRETE_MATERIAL_ROLE = "CONCRETE"
ROAD_MARKING_MATERIAL_ROLE = "ROAD_MARKING"


@dataclass(frozen=True)
class RoadContract:
    """The single non-configurable two-lane road profile for V1."""

    roadway_width_m: float = 7.0
    lane_count: int = 2
    lane_width_m: float = 3.5
    roadway_height_m: float = 0.20
    sidewalk_width_m: float = 1.50
    sidewalk_height_m: float = 0.15
    curb_height_m: float = 0.15
    curb_width_m: float = 0.18
    module_grid_m: float = 2.0
    marking_width_m: float = 0.15
    marking_surface_offset_m: float = 0.001
    marking_thickness_m: float = 0.003
    marking_dash_length_m: float = 3.0
    marking_gap_length_m: float = 3.0
    marking_end_inset_m: float = 1.5
    curve_angle_degrees: float = 90.0
    curve_centerline_radius_m: float = 16.0
    curve_lod_segments: tuple = (32, 20, 12, 6)
    curve_collision_segments: int = 6
    intersection_connector_distance_m: float = 12.0
    intersection_arm_angle_degrees: float = 90.0
    intersection_symmetry_order: int = 4
    intersection_corner_radius_m: float = 2.0
    intersection_marking_exclusion_half_extent_m: float = 3.5
    intersection_minimum_marking_fragment_m: float = 1.5
    intersection_corner_lod_segments: tuple = (12, 8, 4, 1)
    intersection_road_lod_arm_segments: tuple = (6, 4, 2, 1)
    intersection_collision_max_bodies: int = 21
    minimum_length_m: float = 8.0
    maximum_length_m: float = 100.0
    local_forward_axis: str = "+Y"
    local_up_axis: str = "+Z"
    pivot_contract: str = "start_connection_center_ground_grid"
    material_slot_order: tuple = (
        ASPHALT_MATERIAL_ROLE,
        CONCRETE_MATERIAL_ROLE,
        ROAD_MARKING_MATERIAL_ROLE,
    )
    position_tolerance_m: float = 1e-6
    dimension_tolerance_m: float = 1e-6
    normal_tolerance: float = 1e-6
    degenerate_area_tolerance_m2: float = 1e-12

    def __post_init__(self):
        if self.lane_count != 2:
            raise ValueError("The V1 road contract requires exactly two lanes.")
        if abs(self.lane_width_m * self.lane_count - self.roadway_width_m) > 1e-9:
            raise ValueError("Lane widths must exactly fill the roadway width.")
        if self.minimum_length_m % self.module_grid_m != 0.0:
            raise ValueError("Minimum road length must lie on the module grid.")
        if self.curve_centerline_radius_m % self.module_grid_m != 0.0:
            raise ValueError("Curve centerline radius must lie on the module grid.")
        if self.curve_angle_degrees != 90.0:
            raise ValueError("The V1 road contract requires an exact 90-degree curve.")
        if len(self.curve_lod_segments) != 4 or any(
            not isinstance(value, int) or value < 1
            for value in self.curve_lod_segments
        ):
            raise ValueError("Curve LOD0-LOD3 need four positive segment counts.")
        if tuple(sorted(self.curve_lod_segments, reverse=True)) != self.curve_lod_segments:
            raise ValueError("Curve segment counts must not increase at lower LODs.")
        widest_half_width = (
            self.roadway_width_m * 0.5
            + self.curb_width_m
            + self.sidewalk_width_m
        )
        if self.curve_centerline_radius_m <= widest_half_width:
            raise ValueError("Curve radius must keep the widest inner profile positive.")
        if self.intersection_connector_distance_m % self.module_grid_m != 0.0:
            raise ValueError("Intersection connectors must lie on the module grid.")
        if self.intersection_arm_angle_degrees != 90.0:
            raise ValueError("The V1 intersection requires exact orthogonal arms.")
        if self.intersection_symmetry_order != 4:
            raise ValueError("The V1 intersection requires fourfold symmetry.")
        if self.intersection_connector_distance_m <= (
            self.roadway_width_m * 0.5 + self.intersection_corner_radius_m
        ):
            raise ValueError("Intersection connectors need a positive linear approach.")
        if self.intersection_marking_exclusion_half_extent_m < self.roadway_width_m * 0.5:
            raise ValueError("Intersection markings must clear the crossing roadway.")
        if not (
            0.0 < self.intersection_minimum_marking_fragment_m
            <= self.marking_dash_length_m
        ):
            raise ValueError("Intersection marking fragments need a valid minimum.")
        widest_side_profile = self.curb_width_m + self.sidewalk_width_m
        if self.intersection_corner_radius_m <= widest_side_profile:
            raise ValueError("Intersection radius must keep its outer corner positive.")
        for label, values in (
            ("intersection corner", self.intersection_corner_lod_segments),
            ("intersection roadway", self.intersection_road_lod_arm_segments),
        ):
            if len(values) != 4 or any(
                not isinstance(value, int) or value < 1 for value in values
            ):
                raise ValueError(f"{label.title()} LODs need four positive counts.")
            if tuple(sorted(values, reverse=True)) != values:
                raise ValueError(f"{label.title()} LOD counts must not increase.")

    def measurements(self):
        return {
            "roadway_width_m": self.roadway_width_m,
            "lane_count": self.lane_count,
            "lane_width_m": self.lane_width_m,
            "roadway_height_m": self.roadway_height_m,
            "sidewalk_width_m": self.sidewalk_width_m,
            "sidewalk_height_m": self.sidewalk_height_m,
            "curb_height_m": self.curb_height_m,
            "curb_width_m": self.curb_width_m,
            "marking_width_m": self.marking_width_m,
            "marking_surface_offset_m": self.marking_surface_offset_m,
            "marking_thickness_m": self.marking_thickness_m,
            "curve_angle_degrees": self.curve_angle_degrees,
            "curve_centerline_radius_m": self.curve_centerline_radius_m,
        }

    @property
    def marking_period_m(self):
        return self.marking_dash_length_m + self.marking_gap_length_m

    @property
    def curve_angle_radians(self):
        return math.radians(self.curve_angle_degrees)

    @property
    def curve_arc_length_m(self):
        return self.curve_centerline_radius_m * self.curve_angle_radians

    @property
    def curve_center_m(self):
        return (self.curve_centerline_radius_m, 0.0, 0.0)

    @property
    def intersection_marking_path_length_m(self):
        return (
            self.intersection_connector_distance_m
            - self.intersection_marking_exclusion_half_extent_m
        )

    def tolerances(self):
        return {
            "position_m": self.position_tolerance_m,
            "dimension_m": self.dimension_tolerance_m,
            "normal": self.normal_tolerance,
            "degenerate_area_m2": self.degenerate_area_tolerance_m2,
        }


ROAD_CONTRACT = RoadContract()


@dataclass(frozen=True)
class RoadProfileOptions:
    """Canonical connector-affecting options for one road module."""

    sidewalks: bool = True
    curbs: bool = True

    def __post_init__(self):
        if not isinstance(self.sidewalks, bool) or not isinstance(self.curbs, bool):
            raise TypeError("Road profile options must be boolean.")
        if not self.sidewalks and self.curbs:
            object.__setattr__(self, "curbs", False)

    @property
    def identifier(self):
        return (
            f"{ROAD_PROFILE_FAMILY_ID}"
            f"__sw{int(self.sidewalks)}_cb{int(self.curbs)}"
        )

    @property
    def connection_width_m(self):
        if not self.sidewalks:
            return ROAD_CONTRACT.roadway_width_m
        curb_total = 2.0 * ROAD_CONTRACT.curb_width_m if self.curbs else 0.0
        return (
            ROAD_CONTRACT.roadway_width_m
            + 2.0 * ROAD_CONTRACT.sidewalk_width_m
            + curb_total
        )

    @property
    def sidewalk_top_z_m(self):
        return ROAD_CONTRACT.roadway_height_m + (
            ROAD_CONTRACT.sidewalk_height_m if self.curbs else 0.0
        )

    def as_dict(self):
        return {
            "sidewalks": self.sidewalks,
            "curbs": self.curbs,
            "connection_width_m": self.connection_width_m,
            "sidewalk_top_z_m": self.sidewalk_top_z_m,
        }


SUPPORTED_PROFILE_OPTIONS = (
    RoadProfileOptions(True, True),
    RoadProfileOptions(True, False),
    RoadProfileOptions(False, False),
)
SUPPORTED_PROFILE_IDS = tuple(value.identifier for value in SUPPORTED_PROFILE_OPTIONS)


@dataclass(frozen=True)
class RoadConnection:
    """One structured, testable module connection in root-local coordinates."""

    identifier: str
    position_m: tuple
    outward_direction: tuple
    profile_id: str
    width_m: float

    def as_dict(self):
        return {
            "id": self.identifier,
            "position_m": list(self.position_m),
            "outward_direction": list(self.outward_direction),
            "profile_id": self.profile_id,
            "width_m": self.width_m,
        }


@dataclass(frozen=True)
class RoadComponentSpec:
    """Axis-aligned closed prism required by the selected road profile."""

    role: str
    minimum: tuple
    maximum: tuple
    material_role: str


@dataclass(frozen=True)
class RoadProfileBand:
    """One closed lateral profile band reusable by linear and arc modules."""

    role: str
    lateral_min_m: float
    lateral_max_m: float
    z_min_m: float
    z_max_m: float
    material_role: str


@dataclass(frozen=True)
class RoadCollisionSpec:
    """One deliberately simple closed road collision prism."""

    label: str
    minimum: tuple
    maximum: tuple


def quantize_length(value):
    """Validate and round a requested length to the nearest module-grid step."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError("Road length must be numeric.")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError("Road length must be finite.")
    if not ROAD_CONTRACT.minimum_length_m <= numeric <= ROAD_CONTRACT.maximum_length_m:
        raise ValueError(
            "Road length must be between "
            f"{ROAD_CONTRACT.minimum_length_m:g} and "
            f"{ROAD_CONTRACT.maximum_length_m:g} meters."
        )
    steps = math.floor(numeric / ROAD_CONTRACT.module_grid_m + 0.5)
    result = steps * ROAD_CONTRACT.module_grid_m
    return float(
        min(ROAD_CONTRACT.maximum_length_m, max(ROAD_CONTRACT.minimum_length_m, result))
    )


def profile_identifier(sidewalks, curbs):
    return RoadProfileOptions(bool(sidewalks), bool(curbs)).identifier


def normalize_marking_phase(value):
    """Return a finite cumulative-distance phase inside the dash period."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError("Road marking phase must be numeric.")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError("Road marking phase must be finite.")
    period = ROAD_CONTRACT.marking_period_m
    result = numeric % period
    return 0.0 if abs(result - period) <= ROAD_CONTRACT.position_tolerance_m else result


def advance_marking_phase(start_phase_m, path_length_m):
    """Advance a network marking phase by traveled centerline distance."""
    if isinstance(path_length_m, bool) or not isinstance(path_length_m, Real):
        raise TypeError("Road path length must be numeric.")
    length = float(path_length_m)
    if not math.isfinite(length) or length < 0.0:
        raise ValueError("Road path length must be finite and non-negative.")
    return normalize_marking_phase(normalize_marking_phase(start_phase_m) + length)


def reverse_marking_phase(phase_m):
    """Map a marking phase across a connector with reversed path direction.

    ``marking_intervals`` advances phase along the local positive path axis. At
    a connector whose attached module advances in the opposite world-space
    direction, the phase must be reflected around the dash pattern rather than
    copied verbatim. The mapping preserves every dash/gap boundary and is an
    involution.
    """
    phase = normalize_marking_phase(phase_m)
    reflection_origin = (
        2.0 * ROAD_CONTRACT.marking_end_inset_m
        + ROAD_CONTRACT.marking_dash_length_m
    )
    return normalize_marking_phase(reflection_origin - phase)


def connection_records(length, options):
    """Return the deterministic start/end connector pair for a straight module."""
    resolved_length = quantize_length(length)
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    return (
        RoadConnection(
            "START",
            (0.0, 0.0, 0.0),
            (0.0, -1.0, 0.0),
            options.identifier,
            options.connection_width_m,
        ),
        RoadConnection(
            "END",
            (0.0, resolved_length, 0.0),
            (0.0, 1.0, 0.0),
            options.identifier,
            options.connection_width_m,
        ),
    )


def curve_connection_records(options):
    """Return exact start/end connectors for the canonical right-hand curve."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    radius = ROAD_CONTRACT.curve_centerline_radius_m
    return (
        RoadConnection(
            "START",
            (0.0, 0.0, 0.0),
            (0.0, -1.0, 0.0),
            options.identifier,
            options.connection_width_m,
        ),
        RoadConnection(
            "END",
            (radius, radius, 0.0),
            (1.0, 0.0, 0.0),
            options.identifier,
            options.connection_width_m,
        ),
    )


def intersection_connection_records(options):
    """Return the exact clockwise connector contract of the four-way crossing."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    records = (
        ("NORTH", (0.0, distance, 0.0), (0.0, 1.0, 0.0)),
        ("EAST", (distance, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ("SOUTH", (0.0, -distance, 0.0), (0.0, -1.0, 0.0)),
        ("WEST", (-distance, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    )
    return tuple(
        RoadConnection(
            identifier,
            position,
            direction,
            options.identifier,
            options.connection_width_m,
        )
        for identifier, position, direction in records
    )


def profile_bands(options):
    """Resolve the shared visible road cross-section as lateral bands."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    half_road = ROAD_CONTRACT.roadway_width_m * 0.5
    bands = [
        RoadProfileBand(
            ROAD_SURFACE_ROLE,
            -half_road,
            half_road,
            0.0,
            ROAD_CONTRACT.roadway_height_m,
            ASPHALT_MATERIAL_ROLE,
        )
    ]
    if not options.sidewalks:
        return tuple(bands)

    curb_width = ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
    left_inner = -half_road - curb_width
    right_inner = half_road + curb_width
    bands.extend(
        (
            RoadProfileBand(
                SIDEWALK_LEFT_ROLE,
                left_inner - ROAD_CONTRACT.sidewalk_width_m,
                left_inner,
                0.0,
                options.sidewalk_top_z_m,
                CONCRETE_MATERIAL_ROLE,
            ),
            RoadProfileBand(
                SIDEWALK_RIGHT_ROLE,
                right_inner,
                right_inner + ROAD_CONTRACT.sidewalk_width_m,
                0.0,
                options.sidewalk_top_z_m,
                CONCRETE_MATERIAL_ROLE,
            ),
        )
    )
    if options.curbs:
        curb_top = ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.curb_height_m
        bands.extend(
            (
                RoadProfileBand(
                    CURB_LEFT_ROLE,
                    -half_road - ROAD_CONTRACT.curb_width_m,
                    -half_road,
                    0.0,
                    curb_top,
                    CONCRETE_MATERIAL_ROLE,
                ),
                RoadProfileBand(
                    CURB_RIGHT_ROLE,
                    half_road,
                    half_road + ROAD_CONTRACT.curb_width_m,
                    0.0,
                    curb_top,
                    CONCRETE_MATERIAL_ROLE,
                ),
            )
        )
    return tuple(bands)


def collision_profile_bands(options):
    """Resolve the shared driveable slab and optional combined side profiles."""
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    half_road = ROAD_CONTRACT.roadway_width_m * 0.5
    bands = [
        RoadProfileBand(
            ROAD_SURFACE_ROLE,
            -half_road,
            half_road,
            0.0,
            ROAD_CONTRACT.roadway_height_m,
            ASPHALT_MATERIAL_ROLE,
        )
    ]
    if options.sidewalks:
        curb_width = ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
        outer = half_road + curb_width + ROAD_CONTRACT.sidewalk_width_m
        bands.extend(
            (
                RoadProfileBand(
                    SIDEWALK_LEFT_ROLE,
                    -outer,
                    -half_road,
                    0.0,
                    options.sidewalk_top_z_m,
                    CONCRETE_MATERIAL_ROLE,
                ),
                RoadProfileBand(
                    SIDEWALK_RIGHT_ROLE,
                    half_road,
                    outer,
                    0.0,
                    options.sidewalk_top_z_m,
                    CONCRETE_MATERIAL_ROLE,
                ),
            )
        )
    return tuple(bands)


def component_specs(length, options):
    """Resolve visible structural prisms exclusively from the central contract."""
    resolved_length = quantize_length(length)
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    return tuple(
        RoadComponentSpec(
            band.role,
            (band.lateral_min_m, 0.0, band.z_min_m),
            (band.lateral_max_m, resolved_length, band.z_max_m),
            band.material_role,
        )
        for band in profile_bands(options)
    )


def collision_specs(length, options):
    """Return a driveable slab plus optional simple side collision prisms."""
    resolved_length = quantize_length(length)
    return tuple(
        RoadCollisionSpec(
            band.role,
            (band.lateral_min_m, 0.0, band.z_min_m),
            (band.lateral_max_m, resolved_length, band.z_max_m),
        )
        for band in collision_profile_bands(options)
    )


def marking_intervals(path_length_m, lod_index=0, phase_m=0.0):
    """Return full distance-based dashes for a linear or curved road path."""
    if isinstance(path_length_m, bool) or not isinstance(path_length_m, Real):
        raise TypeError("Road marking path length must be numeric.")
    resolved_length = float(path_length_m)
    if not math.isfinite(resolved_length) or resolved_length <= 0.0:
        raise ValueError("Road marking path length must be finite and positive.")
    phase = normalize_marking_phase(phase_m)
    period = ROAD_CONTRACT.marking_period_m
    intervals = []
    first = ROAD_CONTRACT.marking_end_inset_m - phase
    index = math.floor((-first) / period) - 1
    while True:
        start = first + index * period
        end = start + ROAD_CONTRACT.marking_dash_length_m
        if start > resolved_length + ROAD_CONTRACT.position_tolerance_m:
            break
        if (
            start >= -ROAD_CONTRACT.position_tolerance_m
            and end <= resolved_length + ROAD_CONTRACT.position_tolerance_m
        ):
            intervals.append(
                (
                    float(max(0.0, start)),
                    float(min(resolved_length, end)),
                )
            )
        index += 1
    if int(lod_index) == 2:
        intervals = intervals[::2]
    elif int(lod_index) >= 3:
        if intervals:
            center = resolved_length * 0.5
            intervals = [
                min(intervals, key=lambda value: abs((value[0] + value[1]) * 0.5 - center))
            ]
    return tuple(intervals)


def bounded_marking_intervals(path_length_m, lod_index=0, phase_m=0.0):
    """Return dashes with only a sufficiently long final boundary fragment.

    The connector end follows the existing full-dash rule. Only the end at an
    explicit conflict boundary may clip a dash, and the fragment must retain at
    least the central intersection minimum length.
    """
    if isinstance(path_length_m, bool) or not isinstance(path_length_m, Real):
        raise TypeError("Road marking path length must be numeric.")
    length = float(path_length_m)
    if not math.isfinite(length) or length <= 0.0:
        raise ValueError("Road marking path length must be finite and positive.")
    phase = normalize_marking_phase(phase_m)
    period = ROAD_CONTRACT.marking_period_m
    first = ROAD_CONTRACT.marking_end_inset_m - phase
    intervals = list(marking_intervals(length, 0, phase))
    index = math.floor((length - first) / period)
    start = first + index * period
    end = start + ROAD_CONTRACT.marking_dash_length_m
    tolerance = ROAD_CONTRACT.position_tolerance_m
    if (
        start >= -tolerance
        and start < length - tolerance
        and end > length + tolerance
        and length - max(0.0, start)
        >= ROAD_CONTRACT.intersection_minimum_marking_fragment_m - tolerance
    ):
        candidate = (float(max(0.0, start)), length)
        if candidate not in intervals:
            intervals.append(candidate)
    intervals.sort()
    if int(lod_index) == 2:
        intervals = intervals[::2]
    elif int(lod_index) >= 3 and intervals:
        center = length * 0.5
        intervals = [
            min(intervals, key=lambda value: abs((value[0] + value[1]) * 0.5 - center))
        ]
    return tuple(intervals)


def curve_segments(lod_index=0):
    """Return the contract-owned full-arc segment count for one visual LOD."""
    index = min(3, max(0, int(lod_index)))
    return ROAD_CONTRACT.curve_lod_segments[index]


def intersection_corner_segments(lod_index=0):
    """Return the contract-owned segment count for every rotated corner."""
    index = min(3, max(0, int(lod_index)))
    return ROAD_CONTRACT.intersection_corner_lod_segments[index]


def intersection_road_arm_segments(lod_index=0):
    """Return symmetric non-critical roadway subdivisions for one arm."""
    index = min(3, max(0, int(lod_index)))
    return ROAD_CONTRACT.intersection_road_lod_arm_segments[index]


def longitudinal_segments(length, lod_index=0):
    """Reduce only collinear longitudinal support loops for native LODs."""
    source = max(4, int(round(quantize_length(length))))
    return {
        0: source,
        1: max(3, math.ceil(source * 0.50)),
        2: max(2, math.ceil(source * 0.25)),
        3: 1,
    }.get(int(lod_index), 1)


def connection_profile_bands(options):
    """Return JSON-compatible connector bands from the shared cross-section."""
    return [
        {
            "component_role": band.role,
            "x_min_m": band.lateral_min_m,
            "x_max_m": band.lateral_max_m,
            "z_min_m": band.z_min_m,
            "z_max_m": band.z_max_m,
            "material_role": band.material_role,
        }
        for band in profile_bands(options)
    ]


def road_manifest_data(parameters):
    """Build the additive structured manifest contract from canonical inputs."""
    values = dict(parameters or {})
    length = quantize_length(values.get("length", 12.0))
    options = RoadProfileOptions(
        bool(values.get("sidewalks", True)),
        bool(values.get("curbs", True)),
    )
    markings = bool(values.get("road_markings", True))
    phase = normalize_marking_phase(values.get("marking_phase_m", 0.0))
    return {
        "contract_version": ROAD_CONTRACT_VERSION,
        "road_profile_family_id": ROAD_PROFILE_FAMILY_ID,
        "profile_id": options.identifier,
        "length_m": length,
        "measurements": ROAD_CONTRACT.measurements(),
        "profile_options": {**options.as_dict(), "road_markings": markings},
        "module_grid_m": ROAD_CONTRACT.module_grid_m,
        "axes": {
            "forward": ROAD_CONTRACT.local_forward_axis,
            "up": ROAD_CONTRACT.local_up_axis,
        },
        "pivot": {
            "contract": ROAD_CONTRACT.pivot_contract,
            "local_position_m": [0.0, 0.0, 0.0],
        },
        "connections": [
            connection.as_dict() for connection in connection_records(length, options)
        ],
        "connection_profile_bands": connection_profile_bands(options),
        "material_slot_order": list(ROAD_CONTRACT.material_slot_order),
        "markings": {
            "enabled": markings,
            "strategy": "dashed_center_line",
            "dash_length_m": ROAD_CONTRACT.marking_dash_length_m,
            "gap_length_m": ROAD_CONTRACT.marking_gap_length_m,
            "period_m": ROAD_CONTRACT.marking_period_m,
            "phase_at_start_m": phase,
            "phase_at_end_m": advance_marking_phase(phase, length),
            "phase_semantics": "cumulative_centerline_distance_modulo_period",
            "surface_offset_m": ROAD_CONTRACT.marking_surface_offset_m,
        },
        "supported_profile_options": [
            {"profile_id": item.identifier, **item.as_dict()}
            for item in SUPPORTED_PROFILE_OPTIONS
        ],
        "numeric_tolerances": ROAD_CONTRACT.tolerances(),
        "lod": {
            "native_levels": [1, 2, 3],
            "connector_regions_protected": True,
            "marking_strategy": {
                "LOD0": "full_dashed_center_line",
                "LOD1": "full_dashed_center_line",
                "LOD2": "alternate_dashes",
                "LOD3": "single_center_dash",
            },
            "collision_independent": True,
        },
    }


ROAD_CONTRACT_MANIFEST = MappingProxyType(
    {
        "contract_version": ROAD_CONTRACT_VERSION,
        "profile_family_id": ROAD_PROFILE_FAMILY_ID,
        "measurements": MappingProxyType(ROAD_CONTRACT.measurements()),
        "supported_profile_ids": SUPPORTED_PROFILE_IDS,
    }
)
