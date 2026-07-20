"""Detached deterministic geometry for the orthogonal road intersection."""

from dataclasses import dataclass
import math
from numbers import Real

from .contract import ROAD_CONTRACT


@dataclass(frozen=True)
class PlanarMeshGeometry:
    """Closed mesh buffers that do not depend on Blender runtime types."""

    vertices: tuple
    faces: tuple


def _number(value, label):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{label} must be numeric.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite.")
    return result


def rotate_xy(point, quarter_turns):
    """Rotate an XY or XYZ point by exact integer quarter turns around +Z."""
    values = tuple(float(value) for value in point)
    if len(values) not in {2, 3}:
        raise ValueError("Quarter-turn rotation expects an XY or XYZ point.")
    turn = int(quarter_turns) % 4
    x_value, y_value = values[:2]
    if turn == 0:
        rotated = (x_value, y_value)
    elif turn == 1:
        rotated = (-y_value, x_value)
    elif turn == 2:
        rotated = (-x_value, -y_value)
    else:
        rotated = (y_value, -x_value)
    return rotated if len(values) == 2 else (*rotated, values[2])


def rotate_geometry(geometry, quarter_turns):
    """Return one detached geometry copy rotated without object transforms."""
    if not isinstance(geometry, PlanarMeshGeometry):
        raise TypeError("geometry must be PlanarMeshGeometry.")
    return PlanarMeshGeometry(
        tuple(rotate_xy(vertex, quarter_turns) for vertex in geometry.vertices),
        geometry.faces,
    )


def _signed_area(points):
    return 0.5 * sum(
        first[0] * second[1] - second[0] * first[1]
        for first, second in zip(points, points[1:] + points[:1])
    )


def _cross(first, second, third):
    return (
        (second[0] - first[0]) * (third[1] - first[1])
        - (second[1] - first[1]) * (third[0] - first[0])
    )


def _point_in_triangle(point, first, second, third, tolerance):
    values = (
        _cross(first, second, point),
        _cross(second, third, point),
        _cross(third, first, point),
    )
    return all(value >= -tolerance for value in values)


def _triangulate_simple_polygon(points):
    """Ear-clip one validated counter-clockwise simple polygon."""
    tolerance = ROAD_CONTRACT.degenerate_area_tolerance_m2
    remaining = list(range(len(points)))
    triangles = []
    while len(remaining) > 3:
        clipped = False
        for offset, current in enumerate(remaining):
            previous = remaining[offset - 1]
            following = remaining[(offset + 1) % len(remaining)]
            first, second, third = (
                points[previous],
                points[current],
                points[following],
            )
            if _cross(first, second, third) <= tolerance:
                continue
            if any(
                _point_in_triangle(points[candidate], first, second, third, tolerance)
                for candidate in remaining
                if candidate not in {previous, current, following}
            ):
                continue
            triangles.append((previous, current, following))
            del remaining[offset]
            clipped = True
            break
        if not clipped:
            raise ValueError("Polygon cannot be deterministically ear-clipped.")
    triangles.append(tuple(remaining))
    return tuple(triangles)


def extrude_polygon(points_xy, z_min_m, z_max_m):
    """Extrude a simple XY polygon into a triangulated closed prism."""
    z_min = _number(z_min_m, "Minimum Z")
    z_max = _number(z_max_m, "Maximum Z")
    if z_max - z_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Extruded polygon needs positive height.")
    points = tuple(
        (_number(point[0], "Polygon X"), _number(point[1], "Polygon Y"))
        for point in points_xy
    )
    if len(points) < 3 or len(set(points)) != len(points):
        raise ValueError("Extruded polygon needs at least three unique points.")
    area = _signed_area(points)
    if abs(area) <= ROAD_CONTRACT.degenerate_area_tolerance_m2:
        raise ValueError("Extruded polygon has no usable area.")
    if area < 0.0:
        points = tuple(reversed(points))
    triangles = _triangulate_simple_polygon(points)
    count = len(points)
    vertices = tuple((x_value, y_value, z_min) for x_value, y_value in points) + tuple(
        (x_value, y_value, z_max) for x_value, y_value in points
    )
    faces = []
    for triangle in triangles:
        faces.append(tuple(reversed(triangle)))
        faces.append(tuple(count + index for index in triangle))
    for index in range(count):
        following = (index + 1) % count
        faces.append((index, following, count + following, count + index))
    return PlanarMeshGeometry(vertices, tuple(faces))


def rectangle_prism_geometry(x_min, x_max, y_min, y_max, z_min, z_max):
    """Build one axis-aligned closed rectangular prism through the polygon path."""
    return extrude_polygon(
        ((x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)),
        z_min,
        z_max,
    )


def centered_square_prism_geometry(half_extent_m, z_min_m, z_max_m):
    """Build a closed square prism with fourfold-symmetric cap topology."""
    half_extent = _number(half_extent_m, "Square half extent")
    z_min = _number(z_min_m, "Minimum Z")
    z_max = _number(z_max_m, "Maximum Z")
    if half_extent <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Centered square needs a positive half extent.")
    if z_max - z_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Centered square prism needs positive height.")
    corners = (
        (-half_extent, -half_extent),
        (half_extent, -half_extent),
        (half_extent, half_extent),
        (-half_extent, half_extent),
    )
    vertices = (
        *((x_value, y_value, z_min) for x_value, y_value in corners),
        *((x_value, y_value, z_max) for x_value, y_value in corners),
        (0.0, 0.0, z_min),
        (0.0, 0.0, z_max),
    )
    faces = []
    for index in range(4):
        following = (index + 1) % 4
        faces.extend(
            (
                (8, following, index),
                (9, 4 + index, 4 + following),
                (index, following, 4 + following, 4 + index),
            )
        )
    return PlanarMeshGeometry(tuple(vertices), tuple(faces))


def plus_prism_geometry(
    arm_segments,
    z_min_m=0.0,
    z_max_m=None,
    *,
    corner_segments=None,
):
    """Build one rounded manifold crossing without internal vertical walls."""
    if isinstance(arm_segments, bool) or not isinstance(arm_segments, int):
        raise TypeError("Intersection arm segment count must be an integer.")
    if arm_segments < 1:
        raise ValueError("Intersection arm segment count must be positive.")
    if corner_segments is None:
        corner_segments = ROAD_CONTRACT.intersection_corner_lod_segments[0]
    if isinstance(corner_segments, bool) or not isinstance(corner_segments, int):
        raise TypeError("Intersection corner segment count must be an integer.")
    if corner_segments < 1:
        raise ValueError("Intersection corner segment count must be positive.")
    z_min = _number(z_min_m, "Minimum Z")
    z_max = ROAD_CONTRACT.roadway_height_m if z_max_m is None else _number(
        z_max_m, "Maximum Z"
    )
    if z_max - z_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Intersection roadway needs positive height.")
    half_width = ROAD_CONTRACT.roadway_width_m * 0.5
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    center = half_width + ROAD_CONTRACT.intersection_corner_radius_m
    straight = tuple(
        center + (distance - center) * index / arm_segments
        for index in range(arm_segments + 1)
    )
    positive = (half_width, *straight)
    coordinates = tuple(sorted({*positive, *(-value for value in positive)}))
    cells = set()
    for x_index in range(len(coordinates) - 1):
        x_center = (coordinates[x_index] + coordinates[x_index + 1]) * 0.5
        for y_index in range(len(coordinates) - 1):
            y_center = (coordinates[y_index] + coordinates[y_index + 1]) * 0.5
            if abs(x_center) < half_width or abs(y_center) < half_width:
                cells.add((x_index, y_index))

    vertices = []
    vertex_indices = {}

    def vertex_xy(x_value, y_value, z_value):
        key = (
            round(float(x_value), 12),
            round(float(y_value), 12),
            round(float(z_value), 12),
        )
        if key not in vertex_indices:
            vertex_indices[key] = len(vertices)
            vertices.append((float(x_value), float(y_value), float(z_value)))
        return vertex_indices[key]

    def vertex(x_index, y_index, z_value):
        return vertex_xy(coordinates[x_index], coordinates[y_index], z_value)

    def is_corner_transition(edge_coordinate, span_center):
        tolerance = ROAD_CONTRACT.position_tolerance_m
        return (
            abs(abs(edge_coordinate) - half_width) <= tolerance
            and half_width - tolerance < abs(span_center) < center + tolerance
        )

    faces = []
    for x_index, y_index in sorted(cells):
        bottom = (
            vertex(x_index, y_index, z_min),
            vertex(x_index + 1, y_index, z_min),
            vertex(x_index + 1, y_index + 1, z_min),
            vertex(x_index, y_index + 1, z_min),
        )
        top = tuple(
            vertex(
                x_index + (1 if corner in {1, 2} else 0),
                y_index + (1 if corner in {2, 3} else 0),
                z_max,
            )
            for corner in range(4)
        )
        faces.extend((tuple(reversed(bottom)), top))
        x_center = (coordinates[x_index] + coordinates[x_index + 1]) * 0.5
        y_center = (coordinates[y_index] + coordinates[y_index + 1]) * 0.5
        boundary_edges = (
            (
                (x_index - 1, y_index),
                (bottom[3], bottom[0], top[0], top[3]),
                is_corner_transition(coordinates[x_index], y_center),
            ),
            (
                (x_index + 1, y_index),
                (bottom[1], bottom[2], top[2], top[1]),
                is_corner_transition(coordinates[x_index + 1], y_center),
            ),
            (
                (x_index, y_index - 1),
                (bottom[0], bottom[1], top[1], top[0]),
                is_corner_transition(coordinates[y_index], x_center),
            ),
            (
                (x_index, y_index + 1),
                (bottom[2], bottom[3], top[3], top[2]),
                is_corner_transition(coordinates[y_index + 1], x_center),
            ),
        )
        faces.extend(
            face
            for neighbor, face, replaced_by_corner in boundary_edges
            if neighbor not in cells and not replaced_by_corner
        )

    radius = ROAD_CONTRACT.intersection_corner_radius_m
    canonical = [(half_width, half_width), (half_width, center)]
    for index in range(1, corner_segments + 1):
        angle = math.pi + math.pi * 0.5 * index / corner_segments
        canonical.append(
            (
                center + radius * math.cos(angle),
                center + radius * math.sin(angle),
            )
        )
    for turn in range(4):
        corner = tuple(rotate_xy(point, turn) for point in canonical)
        polygon = corner if _signed_area(corner) > 0.0 else tuple(reversed(corner))
        triangles = _triangulate_simple_polygon(polygon)
        for triangle in triangles:
            bottom = tuple(vertex_xy(*polygon[index], z_min) for index in triangle)
            top = tuple(vertex_xy(*polygon[index], z_max) for index in triangle)
            faces.extend((tuple(reversed(bottom)), top))
        for index in range(1, len(corner) - 1):
            first = corner[index]
            second = corner[index + 1]
            faces.append(
                (
                    vertex_xy(*first, z_min),
                    vertex_xy(*second, z_min),
                    vertex_xy(*second, z_max),
                    vertex_xy(*first, z_max),
                )
            )
    return PlanarMeshGeometry(tuple(vertices), tuple(faces))


def canonical_corner_band_polygon(lateral_min_m, lateral_max_m, segment_count):
    """Return the canonical northeast rounded side-profile band polygon."""
    lateral_min = _number(lateral_min_m, "Minimum lateral profile offset")
    lateral_max = _number(lateral_max_m, "Maximum lateral profile offset")
    if lateral_min < 0.0 or lateral_max - lateral_min <= ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Corner profile offsets must define a positive outward band.")
    if isinstance(segment_count, bool) or not isinstance(segment_count, int):
        raise TypeError("Corner segment count must be an integer.")
    if segment_count < 1:
        raise ValueError("Corner segment count must be positive.")
    radius = ROAD_CONTRACT.intersection_corner_radius_m
    if lateral_max >= radius - ROAD_CONTRACT.dimension_tolerance_m:
        raise ValueError("Corner profile width collapses the outer radius.")
    half_width = ROAD_CONTRACT.roadway_width_m * 0.5
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    center = half_width + radius
    inner_radius = radius - lateral_min
    outer_radius = radius - lateral_max
    points = [(half_width + lateral_min, distance), (half_width + lateral_min, center)]
    for index in range(1, segment_count + 1):
        angle = math.pi + math.pi * 0.5 * index / segment_count
        points.append(
            (
                center + inner_radius * math.cos(angle),
                center + inner_radius * math.sin(angle),
            )
        )
    points.extend(((distance, half_width + lateral_min), (distance, half_width + lateral_max)))
    for index in range(segment_count + 1):
        angle = math.pi * 1.5 - math.pi * 0.5 * index / segment_count
        points.append(
            (
                center + outer_radius * math.cos(angle),
                center + outer_radius * math.sin(angle),
            )
        )
    points.append((half_width + lateral_max, distance))
    return tuple(points)


def corner_band_geometry(
    lateral_min_m,
    lateral_max_m,
    z_min_m,
    z_max_m,
    *,
    segment_count,
):
    """Build the canonical northeast closed rounded profile component."""
    return extrude_polygon(
        canonical_corner_band_polygon(
            lateral_min_m,
            lateral_max_m,
            segment_count,
        ),
        z_min_m,
        z_max_m,
    )
