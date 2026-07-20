"""Deterministic geometric quality checks for persistent and exported LODs."""

from dataclasses import dataclass
import math

from mathutils import Vector

from ..assets.metadata import COMPONENT_ROLE_PROPERTY


SILHOUETTE_VIEW_DIRECTIONS = (
    (1.0, 0.0, 0.0),
    (0.0, 1.0, 0.0),
    (0.0, 0.0, 1.0),
    (1.0, 1.0, 0.0),
    (1.0, -1.0, 0.0),
    (1.0, 0.0, 1.0),
)
SILHOUETTE_SUPPORT_SAMPLES = 16


@dataclass(frozen=True)
class GeometrySnapshot:
    """Evaluated geometry, transforms and material semantics for one hierarchy."""

    triangle_count: int
    vertex_count: int
    polygon_count: int
    coordinates: tuple
    bounds_min: tuple
    bounds_max: tuple
    root_matrix: tuple
    component_matrices: dict
    material_slots: dict
    invalid_coordinate_count: int
    invalid_normal_count: int
    degenerate_face_count: int
    loose_vertex_count: int
    non_manifold_edge_count: int


def _matrix_values(matrix):
    return tuple(float(value) for row in matrix for value in row)


def _matrix_max_delta(first, second):
    return max((abs(a - b) for a, b in zip(first, second)), default=0.0)


def _bounds(coordinates):
    if not coordinates:
        return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    minimum = tuple(min(value[axis] for value in coordinates) for axis in range(3))
    maximum = tuple(max(value[axis] for value in coordinates) for axis in range(3))
    return minimum, maximum


def _mesh_statistics(mesh, degenerate_area):
    mesh.calc_loop_triangles()
    invalid_coordinates = sum(
        1
        for vertex in mesh.vertices
        if not all(math.isfinite(float(value)) for value in vertex.co)
    )
    invalid_normals = sum(
        1
        for polygon in mesh.polygons
        if not all(math.isfinite(float(value)) for value in polygon.normal)
        or polygon.normal.length < 0.5
    )
    degenerate = sum(
        1
        for triangle in mesh.loop_triangles
        if not math.isfinite(float(triangle.area))
        or triangle.area <= degenerate_area
    )
    used_vertices = {
        vertex_index
        for polygon in mesh.polygons
        for vertex_index in polygon.vertices
    }
    loose_vertices = len(mesh.vertices) - len(used_vertices)
    edge_face_counts = {}
    for polygon in mesh.polygons:
        indices = tuple(polygon.vertices)
        for position, first in enumerate(indices):
            second = indices[(position + 1) % len(indices)]
            edge = tuple(sorted((int(first), int(second))))
            edge_face_counts[edge] = edge_face_counts.get(edge, 0) + 1
    non_manifold = sum(count != 2 for count in edge_face_counts.values())
    return (
        len(mesh.loop_triangles),
        invalid_coordinates,
        invalid_normals,
        degenerate,
        loose_vertices,
        non_manifold,
    )


def capture_geometry(objects, root, depsgraph, *, degenerate_area=1e-12):
    """Capture evaluated meshes in asset-root local coordinates without mutation."""
    root_inverse = root.matrix_world.inverted_safe()
    coordinates = []
    triangle_count = 0
    vertex_count = 0
    polygon_count = 0
    invalid_coordinates = 0
    invalid_normals = 0
    degenerate_faces = 0
    loose_vertices = 0
    non_manifold_edges = 0
    component_matrices = {}
    material_slots = {}

    for obj in sorted(objects, key=lambda value: value.name):
        if obj.type != "MESH":
            continue
        role = str(obj.get(COMPONENT_ROLE_PROPERTY, obj.name))
        local_matrix = root_inverse @ obj.matrix_world
        component_matrices[role] = _matrix_values(local_matrix)
        material_slots[role] = tuple(
            material.name if material is not None else None
            for material in obj.data.materials
        )
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh(
            preserve_all_data_layers=True,
            depsgraph=depsgraph,
        )
        try:
            stats = _mesh_statistics(mesh, degenerate_area)
            triangle_count += stats[0]
            invalid_coordinates += stats[1]
            invalid_normals += stats[2]
            degenerate_faces += stats[3]
            loose_vertices += stats[4]
            non_manifold_edges += stats[5]
            vertex_count += len(mesh.vertices)
            polygon_count += len(mesh.polygons)
            coordinates.extend(
                tuple(float(value) for value in local_matrix @ vertex.co)
                for vertex in mesh.vertices
            )
        finally:
            evaluated.to_mesh_clear()

    minimum, maximum = _bounds(coordinates)
    return GeometrySnapshot(
        triangle_count=triangle_count,
        vertex_count=vertex_count,
        polygon_count=polygon_count,
        coordinates=tuple(coordinates),
        bounds_min=minimum,
        bounds_max=maximum,
        root_matrix=_matrix_values(root.matrix_world),
        component_matrices=component_matrices,
        material_slots=material_slots,
        invalid_coordinate_count=invalid_coordinates,
        invalid_normal_count=invalid_normals,
        degenerate_face_count=degenerate_faces,
        loose_vertex_count=loose_vertices,
        non_manifold_edge_count=non_manifold_edges,
    )


def _projection_basis(direction):
    view = Vector(direction).normalized()
    reference = Vector((0.0, 0.0, 1.0))
    if abs(view.dot(reference)) > 0.92:
        reference = Vector((0.0, 1.0, 0.0))
    horizontal = view.cross(reference).normalized()
    vertical = horizontal.cross(view).normalized()
    return horizontal, vertical


def _projected_support(coordinates, direction):
    horizontal, vertical = _projection_basis(direction)
    projected = tuple(
        (Vector(value).dot(horizontal), Vector(value).dot(vertical))
        for value in coordinates
    )
    supports = []
    for index in range(SILHOUETTE_SUPPORT_SAMPLES):
        angle = math.tau * index / SILHOUETTE_SUPPORT_SAMPLES
        axis = (math.cos(angle), math.sin(angle))
        values = tuple(x * axis[0] + y * axis[1] for x, y in projected)
        supports.append((min(values), max(values)))
    return tuple(supports)


def silhouette_deviation(source_coordinates, result_coordinates):
    """Approximate multi-view convex-outline deviation with support samples."""
    if not source_coordinates or not result_coordinates:
        return math.inf
    maximum_deviation = 0.0
    for direction in SILHOUETTE_VIEW_DIRECTIONS:
        source_support = _projected_support(source_coordinates, direction)
        result_support = _projected_support(result_coordinates, direction)
        for source, result in zip(source_support, result_support):
            span = max(source[1] - source[0], 1e-9)
            deviation = max(
                abs(result[0] - source[0]) / span,
                abs(result[1] - source[1]) / span,
            )
            maximum_deviation = max(maximum_deviation, deviation)
    return float(maximum_deviation)


def bounds_deviation(source, result):
    spans = tuple(
        max(source.bounds_max[axis] - source.bounds_min[axis], 1e-9)
        for axis in range(3)
    )
    return max(
        *(
            abs(result.bounds_min[axis] - source.bounds_min[axis]) / spans[axis]
            for axis in range(3)
        ),
        *(
            abs(result.bounds_max[axis] - source.bounds_max[axis]) / spans[axis]
            for axis in range(3)
        ),
    )


def _check(name, passed, *, critical, actual, limit=None, message=""):
    return {
        "name": name,
        "passed": bool(passed),
        "critical": bool(critical),
        "actual": actual,
        "limit": limit,
        "message": message,
    }


def evaluate_lod(source, result, level):
    """Evaluate triangle, silhouette, transform, material and topology contracts."""
    profile = level.quality_profile
    target_budget = level.triangle_budget(source.triangle_count)
    reduction_ratio = (
        result.triangle_count / source.triangle_count
        if source.triangle_count
        else 1.0
    )
    bounds_delta = bounds_deviation(source, result)
    silhouette_delta = silhouette_deviation(
        source.coordinates,
        result.coordinates,
    )
    pivot_delta = max(
        abs(result.root_matrix[index] - source.root_matrix[index])
        for index in (3, 7, 11)
    )
    root_transform_delta = _matrix_max_delta(source.root_matrix, result.root_matrix)
    shared_roles = sorted(
        set(source.component_matrices).intersection(result.component_matrices)
    )
    component_transform_delta = max(
        (
            _matrix_max_delta(
                source.component_matrices[role],
                result.component_matrices[role],
            )
            for role in shared_roles
        ),
        default=0.0,
    )
    transform_delta = max(root_transform_delta, component_transform_delta)
    slot_mismatches = {
        role: {
            "source": list(source.material_slots[role]),
            "result": list(result.material_slots[role]),
        }
        for role in sorted(set(source.material_slots).intersection(result.material_slots))
        if source.material_slots[role] != result.material_slots[role]
    }
    removed_roles = sorted(set(source.material_slots) - set(result.material_slots))
    added_roles = sorted(set(result.material_slots) - set(source.material_slots))

    budget_limit = int(math.ceil(target_budget * (1.0 + profile.budget_tolerance)))
    checks = [
        _check(
            "non_empty",
            result.triangle_count > 0 and result.vertex_count > 0,
            critical=True,
            actual={"triangles": result.triangle_count, "vertices": result.vertex_count},
            limit="> 0",
        ),
        _check(
            "triangle_reduction",
            result.triangle_count < source.triangle_count,
            critical=True,
            actual=reduction_ratio,
            limit="< 1.0",
        ),
        _check(
            "triangle_budget",
            result.triangle_count <= budget_limit,
            critical=False,
            actual=result.triangle_count,
            limit=budget_limit,
        ),
        _check(
            "silhouette",
            silhouette_delta <= profile.max_silhouette_deviation,
            critical=True,
            actual=silhouette_delta,
            limit=profile.max_silhouette_deviation,
        ),
        _check(
            "bounds",
            bounds_delta <= profile.max_bounds_deviation,
            critical=True,
            actual=bounds_delta,
            limit=profile.max_bounds_deviation,
        ),
        _check(
            "pivot",
            pivot_delta <= profile.max_pivot_deviation_m,
            critical=True,
            actual=pivot_delta,
            limit=profile.max_pivot_deviation_m,
        ),
        _check(
            "transforms",
            transform_delta <= profile.max_transform_deviation,
            critical=True,
            actual=transform_delta,
            limit=profile.max_transform_deviation,
        ),
        _check(
            "material_slots",
            not slot_mismatches,
            critical=True,
            actual=slot_mismatches,
            limit="stable slots for retained roles",
        ),
        _check(
            "finite_coordinates",
            result.invalid_coordinate_count == 0,
            critical=True,
            actual=result.invalid_coordinate_count,
            limit=0,
        ),
        _check(
            "valid_normals",
            result.invalid_normal_count == 0,
            critical=True,
            actual=result.invalid_normal_count,
            limit=0,
        ),
        _check(
            "degenerate_faces",
            result.degenerate_face_count <= profile.maximum_degenerate_faces,
            critical=True,
            actual=result.degenerate_face_count,
            limit=profile.maximum_degenerate_faces,
        ),
        _check(
            "loose_geometry",
            result.loose_vertex_count == 0,
            critical=False,
            actual=result.loose_vertex_count,
            limit=0,
        ),
        _check(
            "non_manifold_edges",
            not profile.require_manifold or result.non_manifold_edge_count == 0,
            critical=profile.require_manifold,
            actual=result.non_manifold_edge_count,
            limit=0 if profile.require_manifold else "advisory",
        ),
    ]
    failed = [check for check in checks if not check["passed"]]
    critical_failed = [check for check in failed if check["critical"]]
    status = "ERROR" if critical_failed else "WARNING" if failed else "PASS"
    warnings = []
    if removed_roles:
        warnings.append(
            "Native or protected-role policy removed component roles: "
            + ", ".join(removed_roles)
        )
    if added_roles:
        warnings.append("LOD introduced component roles: " + ", ".join(added_roles))
    return {
        "status": status,
        "source_triangles": source.triangle_count,
        "result_triangles": result.triangle_count,
        "reduction_ratio": reduction_ratio,
        "reduction_percent": (1.0 - reduction_ratio) * 100.0,
        "target_budget": target_budget,
        "budget_limit_with_tolerance": budget_limit,
        "silhouette_deviation": silhouette_delta,
        "bounds_deviation": bounds_delta,
        "pivot_deviation_m": pivot_delta,
        "transform_deviation": transform_delta,
        "source_bounds": {
            "min": list(source.bounds_min),
            "max": list(source.bounds_max),
        },
        "result_bounds": {
            "min": list(result.bounds_min),
            "max": list(result.bounds_max),
        },
        "source_material_slots": {
            role: list(slots) for role, slots in sorted(source.material_slots.items())
        },
        "result_material_slots": {
            role: list(slots) for role, slots in sorted(result.material_slots.items())
        },
        "removed_component_roles": removed_roles,
        "added_component_roles": added_roles,
        "checks": checks,
        "failed_checks": [check["name"] for check in failed],
        "critical_failed_checks": [check["name"] for check in critical_failed],
        "warnings": warnings,
    }
