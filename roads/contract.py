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
        }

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


def component_specs(length, options):
    """Resolve visible structural prisms exclusively from the central contract."""
    resolved_length = quantize_length(length)
    if not isinstance(options, RoadProfileOptions):
        raise TypeError("options must be RoadProfileOptions.")
    half_road = ROAD_CONTRACT.roadway_width_m * 0.5
    specs = [
        RoadComponentSpec(
            ROAD_SURFACE_ROLE,
            (-half_road, 0.0, 0.0),
            (half_road, resolved_length, ROAD_CONTRACT.roadway_height_m),
            ASPHALT_MATERIAL_ROLE,
        )
    ]
    if not options.sidewalks:
        return tuple(specs)

    curb_width = ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
    sidewalk_top = options.sidewalk_top_z_m
    left_inner = -half_road - curb_width
    right_inner = half_road + curb_width
    specs.extend(
        (
            RoadComponentSpec(
                SIDEWALK_LEFT_ROLE,
                (left_inner - ROAD_CONTRACT.sidewalk_width_m, 0.0, 0.0),
                (left_inner, resolved_length, sidewalk_top),
                CONCRETE_MATERIAL_ROLE,
            ),
            RoadComponentSpec(
                SIDEWALK_RIGHT_ROLE,
                (right_inner, 0.0, 0.0),
                (right_inner + ROAD_CONTRACT.sidewalk_width_m, resolved_length, sidewalk_top),
                CONCRETE_MATERIAL_ROLE,
            ),
        )
    )
    if options.curbs:
        curb_top = ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.curb_height_m
        specs.extend(
            (
                RoadComponentSpec(
                    CURB_LEFT_ROLE,
                    (-half_road - ROAD_CONTRACT.curb_width_m, 0.0, 0.0),
                    (-half_road, resolved_length, curb_top),
                    CONCRETE_MATERIAL_ROLE,
                ),
                RoadComponentSpec(
                    CURB_RIGHT_ROLE,
                    (half_road, 0.0, 0.0),
                    (half_road + ROAD_CONTRACT.curb_width_m, resolved_length, curb_top),
                    CONCRETE_MATERIAL_ROLE,
                ),
            )
        )
    return tuple(specs)


def collision_specs(length, options):
    """Return a driveable slab plus optional simple side collision prisms."""
    resolved_length = quantize_length(length)
    half_road = ROAD_CONTRACT.roadway_width_m * 0.5
    values = [
        RoadCollisionSpec(
            ROAD_SURFACE_ROLE,
            (-half_road, 0.0, 0.0),
            (half_road, resolved_length, ROAD_CONTRACT.roadway_height_m),
        )
    ]
    if options.sidewalks:
        curb_width = ROAD_CONTRACT.curb_width_m if options.curbs else 0.0
        outer = half_road + curb_width + ROAD_CONTRACT.sidewalk_width_m
        side_top = options.sidewalk_top_z_m
        values.extend(
            (
                RoadCollisionSpec(
                    SIDEWALK_LEFT_ROLE,
                    (-outer, 0.0, 0.0),
                    (-half_road, resolved_length, side_top),
                ),
                RoadCollisionSpec(
                    SIDEWALK_RIGHT_ROLE,
                    (half_road, 0.0, 0.0),
                    (outer, resolved_length, side_top),
                ),
            )
        )
    return tuple(values)


def marking_intervals(length, lod_index=0):
    """Return deterministic dashed-center-line intervals for one visual LOD."""
    resolved_length = quantize_length(length)
    period = ROAD_CONTRACT.marking_dash_length_m + ROAD_CONTRACT.marking_gap_length_m
    intervals = []
    start = ROAD_CONTRACT.marking_end_inset_m
    limit = resolved_length - ROAD_CONTRACT.marking_end_inset_m
    while start < limit - ROAD_CONTRACT.position_tolerance_m:
        end = min(start + ROAD_CONTRACT.marking_dash_length_m, limit)
        if end - start > ROAD_CONTRACT.dimension_tolerance_m:
            intervals.append((float(start), float(end)))
        start += period
    if not intervals:
        center = resolved_length * 0.5
        half = min(ROAD_CONTRACT.marking_dash_length_m, resolved_length - 1.0) * 0.5
        intervals = [(center - half, center + half)]
    if int(lod_index) == 2:
        intervals = intervals[::2]
    elif int(lod_index) >= 3:
        center = resolved_length * 0.5
        half = ROAD_CONTRACT.marking_dash_length_m * 0.5
        intervals = [(center - half, center + half)]
    return tuple(intervals)


def longitudinal_segments(length, lod_index=0):
    """Reduce only collinear longitudinal support loops for native LODs."""
    source = max(4, int(round(quantize_length(length))))
    return {
        0: source,
        1: max(3, math.ceil(source * 0.50)),
        2: max(2, math.ceil(source * 0.25)),
        3: 1,
    }.get(int(lod_index), 1)


def _connection_bands(length, options):
    return [
        {
            "component_role": spec.role,
            "x_min_m": spec.minimum[0],
            "x_max_m": spec.maximum[0],
            "z_min_m": spec.minimum[2],
            "z_max_m": spec.maximum[2],
            "material_role": spec.material_role,
        }
        for spec in component_specs(length, options)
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
        "connection_profile_bands": _connection_bands(length, options),
        "material_slot_order": list(ROAD_CONTRACT.material_slot_order),
        "markings": {
            "enabled": markings,
            "strategy": "dashed_center_line",
            "dash_length_m": ROAD_CONTRACT.marking_dash_length_m,
            "gap_length_m": ROAD_CONTRACT.marking_gap_length_m,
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
