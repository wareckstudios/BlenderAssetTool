"""Analytic, reusable circular-arc geometry for modular road assets."""

from dataclasses import dataclass
import math
from numbers import Real

from .contract import ROAD_CONTRACT


@dataclass(frozen=True)
class ArcFrame:
    """Centerline position and orthonormal XY frame at one traveled distance."""

    distance_m: float
    angle_radians: float
    position_m: tuple
    tangent: tuple
    right_normal: tuple


@dataclass(frozen=True)
class ArcMeshGeometry:
    """Detached closed mesh buffers consumable by Blender or tests."""

    vertices: tuple
    faces: tuple
    station_distances_m: tuple


def _distance(value, label):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{label} must be numeric.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite.")
    return result


def arc_frame(distance_m):
    """Return the exact V1 right-turn frame at centerline distance."""
    distance = _distance(distance_m, "Arc distance")
    length = ROAD_CONTRACT.curve_arc_length_m
    tolerance = ROAD_CONTRACT.position_tolerance_m
    if distance < -tolerance or distance > length + tolerance:
        raise ValueError("Arc distance lies outside the canonical curve.")
    distance = min(length, max(0.0, distance))
    angle = distance / ROAD_CONTRACT.curve_centerline_radius_m
    sine = math.sin(angle)
    cosine = math.cos(angle)
    radius = ROAD_CONTRACT.curve_centerline_radius_m
    return ArcFrame(
        distance,
        angle,
        (radius - radius * cosine, radius * sine, 0.0),
        (sine, cosine, 0.0),
        (cosine, -sine, 0.0),
    )


def offset_radius(lateral_offset_m):
    """Return the circle radius for an offset positive to the road's right."""
    offset = _distance(lateral_offset_m, "Lateral offset")
    result = ROAD_CONTRACT.curve_centerline_radius_m - offset
    if result <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Lateral offset collapses or inverts the curve radius.")
    return result


def offset_point(distance_m, lateral_offset_m, z_m=0.0):
    """Return one exact point on a constant lateral profile offset."""
    frame = arc_frame(distance_m)
    offset = _distance(lateral_offset_m, "Lateral offset")
    z_value = _distance(z_m, "Z coordinate")
    return (
        frame.position_m[0] + frame.right_normal[0] * offset,
        frame.position_m[1] + frame.right_normal[1] * offset,
        z_value,
    )


def arc_station_distances(segment_count, start_distance_m=0.0, end_distance_m=None):
    """Return exact endpoints plus matching global full-arc subdivisions."""
    if isinstance(segment_count, bool) or not isinstance(segment_count, int):
        raise TypeError("Arc segment count must be an integer.")
    if segment_count < 1:
        raise ValueError("Arc segment count must be positive.")
    length = ROAD_CONTRACT.curve_arc_length_m
    start = _distance(start_distance_m, "Arc station start")
    end = length if end_distance_m is None else _distance(
        end_distance_m,
        "Arc station end",
    )
    tolerance = ROAD_CONTRACT.position_tolerance_m
    if start < -tolerance or end > length + tolerance or end - start <= tolerance:
        raise ValueError("Arc station interval must be a positive subset of the curve.")
    start = max(0.0, start)
    end = min(length, end)
    step = length / segment_count
    values = [start]
    first_index = max(1, math.floor(start / step) + 1)
    last_index = min(segment_count - 1, math.ceil(end / step) - 1)
    for index in range(first_index, last_index + 1):
        value = index * step
        if start + tolerance < value < end - tolerance:
            values.append(float(value))
    values.append(end)
    return tuple(values)


def arc_strip_geometry(
    lateral_min_m,
    lateral_max_m,
    z_min_m,
    z_max_m,
    *,
    segment_count,
    start_distance_m=0.0,
    end_distance_m=None,
):
    """Build one closed extruded annular strip with exact connector caps."""
    lateral_min = _distance(lateral_min_m, "Minimum lateral offset")
    lateral_max = _distance(lateral_max_m, "Maximum lateral offset")
    z_min = _distance(z_min_m, "Minimum Z")
    z_max = _distance(z_max_m, "Maximum Z")
    if lateral_max - lateral_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Arc strip needs positive lateral width.")
    if z_max - z_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Arc strip needs positive height.")
    offset_radius(lateral_min)
    offset_radius(lateral_max)
    stations = arc_station_distances(
        segment_count,
        start_distance_m,
        end_distance_m,
    )
    vertices = []
    for distance in stations:
        vertices.extend(
            (
                offset_point(distance, lateral_min, z_min),
                offset_point(distance, lateral_max, z_min),
                offset_point(distance, lateral_max, z_max),
                offset_point(distance, lateral_min, z_max),
            )
        )
    segments = len(stations) - 1
    faces = [(0, 1, 2, 3)]
    final = segments * 4
    faces.append((final + 3, final + 2, final + 1, final))
    for index in range(segments):
        current = index * 4
        following = current + 4
        faces.extend(
            (
                (current, following, following + 1, current + 1),
                (current + 1, following + 1, following + 2, current + 2),
                (current + 2, following + 2, following + 3, current + 3),
                (current + 3, following + 3, following, current),
            )
        )
    return ArcMeshGeometry(tuple(vertices), tuple(faces), stations)
